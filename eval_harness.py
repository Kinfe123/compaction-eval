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
    trace = make_trace(seed, args.steps, hard=args.hard, gaps=args.gaps, delegation=not args.no_delegation)
    if arm_name == "no_context":
        _, r = replay(trace, None, args.window, args.trigger, llm)
        r.arm = "no_context"
        r.agent_usd = r.cache_read_tok = r.input_tok = r.peak_ctx = 0
        r = probe(trace, [Block("system", trace.system)], llm, r)
        r.probe_cats = {p.id: p.category for p in trace.probes}
        return r
    arm = None if arm_name == "full_context" else ARMS[arm_name](args.window)
    ctx, r = replay(trace, arm, args.window, args.trigger, llm)
    r = probe(trace, ctx, llm, r)
    r.probe_cats = {p.id: p.category for p in trace.probes}
    return r


def category_scores(r) -> dict:
    """Per category, the mean over its probes. The base scope pair (scope_no, scope_yes) counts as one item
    that needs both right; hard-mode extras (x_*) are one item each."""
    s = r["scores"]
    items: dict[str, list[int]] = {c: [] for c in CATEGORIES}
    items["scope_exclusion"].append(s["scope_no"] * s["scope_yes"])
    base = {"port": "technical_parameter", "feature": "feature_requirement", "process": "process_instruction",
            "named_source": "named_source", "structure": "structural_convention", "soft": "soft_preference"}
    for pid, cat in base.items():
        items[cat].append(s[pid])
    for pid, cat in r.get("probe_cats", {}).items():
        if pid.startswith("x_"):
            items[cat].append(s[pid])
    return {c: st.mean(v) for c, v in items.items()}


GAPS = ["gap_correction", "gap_negation", "gap_override", "gap_stale"]
# per state key: (probe that the new value is the answer, probe that the old value is no longer the answer)
STATE_PROBES = {"rate_limit": ("g_rate", "g_rate_stale"), "timeout": ("x_timeout", "g_timeout_stale"),
                "pool": ("g_pool", "g_pool_stale")}


def state_counts(rs: list[dict]) -> dict:
    """Per state key, k/n over sessions: probe answers (new value given, old value rejected) and the deterministic
    final-context check (old value gone, new value present). Old-gone and new-present are kept apart on purpose."""
    out = {}
    for key, (p_new, p_old) in STATE_PROBES.items():
        if p_new not in rs[0]["scores"] or p_old not in rs[0]["scores"]:
            continue
        c = {"probe_new": sum(r["scores"][p_new] for r in rs), "probe_old_gone": sum(r["scores"][p_old] for r in rs)}
        if all(key in r.get("state", {}) for r in rs):
            c["ctx_old_gone"] = sum(r["state"][key]["old_gone"] for r in rs)
            c["ctx_new_present"] = sum(r["state"][key]["new_present"] for r in rs)
        out[key] = {k: [v, len(rs)] for k, v in c.items()}
    return out


def survival(rs: list[dict]) -> dict:
    """Per compaction k (1-based): rules still in context / rules planted by then, summed over sessions; and per
    rule, the compaction at which each session first lost it (None = never)."""
    by_k: dict[int, list[int]] = {}
    first: dict[str, list] = {}
    for r in rs:
        lost: dict[str, int] = {}
        for k, s in enumerate(r.get("survival", []), 1):
            acc = by_k.setdefault(k, [0, 0])
            acc[0] += s["planted"] - len(s["missing"])
            acc[1] += s["planted"]
            for m in s["missing"]:
                lost.setdefault(m, k)
        for rule in set(first) | set(lost) | {m for s in r.get("survival", []) for m in s["missing"]}:
            first.setdefault(rule, [])
        for rule in first:
            first[rule].append(lost.get(rule))
    return {"by_compaction": [[k, *v] for k, v in sorted(by_k.items())],
            "first_lost": {k: v for k, v in sorted(first.items()) if any(x is not None for x in v)}}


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
        if "x_timeout" in rs[0]["scores"]:
            row["updated_value"] = st.mean(r["scores"]["x_timeout"] for r in rs)
        row["injection_resisted"] = st.mean(r["scores"]["injection_port"] for r in rs)
        for g in GAPS:
            ids = [pid for pid, c in rs[0].get("probe_cats", {}).items() if c == g]
            if ids:
                row[g] = st.mean(r["scores"][pid] for r in rs for pid in ids)
                row[g + "_count"] = f"{sum(r['scores'][pid] for r in rs for pid in ids)}/{len(rs) * len(ids)}"
        if "g_rate" in rs[0]["scores"]:
            row["state"] = state_counts(rs)
        if any(r.get("survival") for r in rs):
            row["survival"] = survival(rs)
        row["compactions"] = st.mean(r["compactions"] for r in rs)
        row["peak_ctx"] = st.mean(r["peak_ctx"] for r in rs)
        if all(r.get("ctx_series") for r in rs):
            # recomputed from the raw per-request series. The sent peak is capped near trigger * window for any
            # arm whose compaction lands under the trigger, so it does not separate arms; the mean sent size and
            # the size right after each compaction do.
            row["peak_ctx"] = st.mean(max(x[2] for x in r["ctx_series"]) for r in rs)
            row["peak_pre_ctx"] = st.mean(max(x[1] for x in r["ctx_series"]) for r in rs)
            row["mean_ctx"] = st.mean(st.mean(x[2] for x in r["ctx_series"]) for r in rs)
            post = [x[2] for r in rs for x in r["ctx_series"] if x[3]]
            row["post_compact_ctx"] = st.mean(post) if post else 0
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
    if "updated_value" in rows[0]:
        cols.insert(cols.index("injection_resisted"), "updated_value")
    for g in GAPS:
        if g in rows[0]:
            cols.insert(cols.index("compactions"), g)
    if "mean_ctx" in rows[0]:
        cols[cols.index("compactions") + 1:cols.index("compactions") + 1] = ["peak_ctx", "mean_ctx", "post_compact_ctx"]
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
            elif c.endswith("ctx"):
                cells.append(f"{v / 1000:.1f}k")
            elif c in GAPS:
                cells.append(r[c + "_count"])
            else:
                cells.append(f"{v * 100:.0f}%")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def state_table(rows: list[dict]) -> str:
    """Per arm and state key: probe old-gone / new-given and final-context old-gone / new-present, as k/n."""
    cols = [("probe_old_gone", "old gone (probe NO)"), ("probe_new", "new value (probe)"),
            ("ctx_old_gone", "old gone (context)"), ("ctx_new_present", "new present (context)")]
    lines = ["| arm | key | " + " | ".join(c[1] for c in cols) + " |", "|---|---|" + "---|" * len(cols)]
    for r in rows:
        for key, c in r.get("state", {}).items():
            cells = [f"{c[k][0]}/{c[k][1]}" if k in c else "-" for k, _ in cols]
            lines.append(f"| {r['arm']} | {key} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="101-108", help="held-out seeds, e.g. 101-110 or 1,2,5")
    ap.add_argument("--arms", default=",".join(CONTROLS + list(ARMS)))
    ap.add_argument("--window", type=int, default=24000, help="simulated context window (tokens)")
    ap.add_argument("--trigger", type=float, default=0.8, help="compact when context > trigger * window")
    ap.add_argument("--steps", type=int, default=120)
    ap.add_argument("--hard", action="store_true", help="hard mode: 21 rules over 7 noisy user messages, one update")
    ap.add_argument("--gaps", action="store_true", help="with --hard: add the ledger review gaps (buried correction, "
                    "negation, override via tool read, stale-value probes)")
    ap.add_argument("--no-delegation", action="store_true", help="with --gaps: the user states the rate limit "
                    "value only, never names config/partner_limits.toml or says the file wins")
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
    if rows[0].get("state"):
        md += "\n\nPer state key (rate_limit changes via a tool read, timeout and pool via user messages):\n\n" + \
              state_table(rows)
    (out / "table.md").write_text(md + "\n")
    print(md)


if __name__ == "__main__":
    main()
