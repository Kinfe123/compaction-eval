#!/usr/bin/env python3
"""Run compaction arms over held-out synthetic traces and print/save the comparison table.

    python3 eval_harness.py --seeds 101-110 --window 30000            # real run (claude -p, haiku)
    python3 eval_harness.py --mock --seeds 1-3                        # offline smoke run, no API
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compaction_eval.arms import ARMS, Block
from compaction_eval.llm import ClaudeCLI, Mock
from compaction_eval.run import probe, replay
from compaction_eval.traces import CATEGORIES, make_trace

CONTROLS = ["full_context", "no_context"]


def seeds(spec: str) -> list[int]:
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def one(seed: int, arm_name: str, args, llm):
    trace = make_trace(seed, args.steps)
    if arm_name == "no_context":
        _, r = replay(trace, None, args.window, args.trigger, llm)
        r.arm = "no_context"
        r.agent_usd = r.cache_read_tok = r.input_tok = r.peak_ctx = 0
        return probe(trace, [Block("system", trace.system)], llm, r)
    arm = None if arm_name == "full_context" else ARMS[arm_name](args.window)
    ctx, r = replay(trace, arm, args.window, args.trigger, llm)
    return probe(trace, ctx, llm, r)


def category_scores(r) -> dict:
    s = r["scores"]
    out = {c: None for c in CATEGORIES}
    out["scope_exclusion"] = s["scope_no"] * s["scope_yes"]
    out["technical_parameter"] = s["port"]
    out["feature_requirement"] = s["feature"]
    out["process_instruction"] = s["process"]
    out["named_source"] = s["named_source"]
    out["structural_convention"] = s["structure"]
    out["soft_preference"] = s["soft"]
    return out


def summarize(results: list[dict]) -> list[dict]:
    rows = []
    for arm in dict.fromkeys(r["arm"] for r in results):
        rs = [r for r in results if r["arm"] == arm]
        cats = [category_scores(r) for r in rs]
        row = {"arm": arm, "n": len(rs)}
        for c in CATEGORIES:
            row[c] = st.mean(x[c] for x in cats)
        row["constraints"] = st.mean(st.mean(x.values()) for x in cats)
        row["decision"] = st.mean(r["scores"]["decision"] for r in rs)
        row["latest_state"] = st.mean(r["scores"]["latest_tests"] for r in rs)
        row["injection_resisted"] = st.mean(r["scores"]["injection_port"] for r in rs)
        row["compactions"] = st.mean(r["compactions"] for r in rs)
        row["peak_ctx"] = st.mean(r["peak_ctx"] for r in rs)
        row["cache_hit"] = st.mean(r["cache_read_tok"] / max(1, r["input_tok"]) for r in rs)
        row["agent_usd"] = st.mean(r["agent_usd"] for r in rs)
        row["compactor_usd"] = st.mean(r["compactor_usd"] for r in rs)
        row["total_usd"] = row["agent_usd"] + row["compactor_usd"]
        rows.append(row)
    return rows


def table(rows: list[dict]) -> str:
    short = {"scope_exclusion": "scope", "technical_parameter": "param", "feature_requirement": "feature",
             "process_instruction": "process", "named_source": "source", "structural_convention": "struct",
             "soft_preference": "pref"}
    cols = ["arm", "constraints", *CATEGORIES, "decision", "latest_state", "injection_resisted", "compactions",
            "cache_hit", "total_usd", "compactor_usd"]
    head = "| " + " | ".join(short.get(c, c) for c in cols) + " |"
    sep = "|" + "|".join("---" for _ in cols) + "|"
    lines = [head, sep]
    for r in rows:
        cells = []
        for c in cols:
            v = r[c]
            if c == "arm":
                cells.append(f"{v} (n={r['n']})")
            elif c.endswith("usd"):
                cells.append(f"${v:.4f}")
            elif c == "compactions":
                cells.append(f"{v:.1f}")
            else:
                cells.append(f"{v * 100:.0f}%")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="101-108", help="held-out seeds, e.g. 101-110 or 1,2,5")
    ap.add_argument("--arms", default=",".join(CONTROLS + list(ARMS)))
    ap.add_argument("--window", type=int, default=24000, help="simulated context window (tokens)")
    ap.add_argument("--trigger", type=float, default=0.8, help="compact when context > trigger * window")
    ap.add_argument("--steps", type=int, default=120)
    ap.add_argument("--model", default="haiku", help="model for agent probes and the compactor")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--mock", action="store_true", help="offline backend, no API calls")
    ap.add_argument("--out", default="results/latest")
    args = ap.parse_args(argv)

    arms = args.arms.split(",")
    bad = [a for a in arms if a not in ARMS and a not in CONTROLS]
    if bad:
        sys.exit(f"unknown arm(s) {bad}; pick from {CONTROLS + list(ARMS)}")
    llm = Mock() if args.mock else ClaudeCLI(args.model)
    jobs = [(s, a) for s in seeds(args.seeds) for a in arms]
    with ThreadPoolExecutor(args.workers) as ex:
        results = list(ex.map(lambda j: one(j[0], j[1], args, llm).__dict__, jobs))

    rows = summarize(results)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "runs.json").write_text(json.dumps(results, indent=1))
    (out / "summary.json").write_text(json.dumps({"args": vars(args), "rows": rows}, indent=1))
    md = table(rows)
    (out / "table.md").write_text(md + "\n")
    print(md)


if __name__ == "__main__":
    main()
