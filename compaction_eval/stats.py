"""Pool override / stale-value probes across result dirs and compare arms with a two-sided Fisher exact test.

    python3 -m compaction_eval.stats [--arms a,b,c] results/gaps-short-w12k-haiku results/hard-slots-long-w12k-haiku

Every rate is k/n. A pair of arms is compared, per family, only over the dirs where both have data for it, so the two
sides cover the same sessions. The same session must not appear in two dirs (rerunning cached sessions would double count): that fails.
Stale probes are three per session (rate, timeout, pool), so pooled stale n counts probes, not independent sessions.
"""
from __future__ import annotations

import json
import sys
from itertools import combinations
from math import comb
from pathlib import Path

FAMILIES = {  # family -> probe ids (one point per probe per session)
    "override": ["g_rate"],
    "stale": ["g_rate_stale", "g_timeout_stale", "g_pool_stale"],
}
CTX_FAMILIES = {"old_gone (context)": "old_gone", "new_present (context)": "new_present"}


def fisher_exact(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p for the 2x2 table [[a, b], [c, d]]: the sum of the probabilities of every table with
    the same margins that is no more likely than the observed one."""
    r1, r2, c1 = a + b, c + d, a + c
    n = r1 + r2
    if n == 0:
        return 1.0
    denom = comb(n, c1)

    def p(x: int) -> float:
        return comb(r1, x) * comb(r2, c1 - x) / denom

    obs = p(a)
    lo, hi = max(0, c1 - r2), min(r1, c1)
    return min(1.0, sum(q for q in (p(x) for x in range(lo, hi + 1)) if q <= obs * (1 + 1e-9)))


def load(dirs: list[str]) -> list[tuple[str, dict]]:
    """(dir name, run) pairs; fails if one session (steps, window, seed, arm) appears in two dirs."""
    out, seen = [], {}
    for d in dirs:
        args = json.loads((Path(d) / "summary.json").read_text())["args"]
        for r in json.loads((Path(d) / "runs.json").read_text()):
            key = (args["steps"], args["window"], r["trace"], r["arm"])
            if key in seen:
                raise SystemExit(f"session {key} is in both {seen[key]} and {d}; pool distinct sessions only")
            seen[key] = d
            out.append((Path(d).name, r))
    return out


def counts(runs: list[tuple[str, dict]], arm: str, d: str) -> dict[str, list[int]]:
    """family -> [k, n] for one arm in one dir; a family the dir has no data for is left out."""
    rs = [r for name, r in runs if r["arm"] == arm and name == d]
    out = {}
    for fam, ids in FAMILIES.items():
        pts = [r["scores"][i] for r in rs for i in ids if i in r["scores"]]
        if pts:
            out[fam] = [sum(pts), len(pts)]
    for fam, field in CTX_FAMILIES.items():
        pts = [v[field] for r in rs for v in r.get("state", {}).values()]
        if pts:
            out[fam] = [sum(pts), len(pts)]
    return out


def pooled(per_dir: dict[str, dict], fam: str, dirs: list[str]) -> list[int]:
    return [sum(per_dir[d][fam][0] for d in dirs), sum(per_dir[d][fam][1] for d in dirs)]


def report(dirs: list[str], only: list[str] | None = None) -> str:
    runs = [(d, r) for d, r in load(dirs) if not only or r["arm"] in only]
    arms = list(dict.fromkeys(r["arm"] for _, r in runs))
    names = [Path(d).name for d in dirs]
    by = {a: {d: counts(runs, a, d) for d in names} for a in arms}  # arm -> dir -> family -> [k, n]
    fams = list(FAMILIES) + list(CTX_FAMILIES)
    lines = [f"Pooled over: {', '.join(names)}. Cells: k/n [dirs with data].", "",
             "| arm | " + " | ".join(fams) + " |", "|---|" + "---|" * len(fams)]
    for a in arms:
        cells = []
        for f in fams:
            ds = [d for d in names if f in by[a][d]]
            k, n = pooled(by[a], f, ds)
            cells.append(f"{k}/{n} [{len(ds)}]" if ds else "-")
        lines.append(f"| {a} | " + " | ".join(cells) + " |")
    lines += ["", "Pairwise, two-sided Fisher exact, over the dirs where both arms have data for that family:", "",
              "| arm A | arm B | family | dirs | A k/n | B k/n | p |", "|---|---|---|---|---|---|---|"]
    for a, b in combinations(arms, 2):
        for f in fams:
            ds = [d for d in names if f in by[a][d] and f in by[b][d]]
            if not ds:
                continue
            (ka, na), (kb, nb) = pooled(by[a], f, ds), pooled(by[b], f, ds)
            p = fisher_exact(ka, na - ka, kb, nb - kb)
            lines.append(f"| {a} | {b} | {f} | {', '.join(ds)} | {ka}/{na} | {kb}/{nb} | {p:.3g} |")
    return "\n".join(lines)


if __name__ == "__main__":
    argv = sys.argv[1:]
    only = None
    if argv[:1] == ["--arms"]:
        only, argv = argv[1].split(","), argv[2:]
    if not argv:
        sys.exit(__doc__)
    print(report(argv, only))
