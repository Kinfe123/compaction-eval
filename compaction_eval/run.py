"""Replay a trace under an arm, model the agent loop's API cost (with prompt caching), then probe."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from .arms import Arm, Block, size
from .llm import ntok
from .traces import Probe, Trace

# $ per token for the agent model. Default: Haiku 5.5 list prices, $1 in / $5 out per MTok,
# 5-minute cache write 1.25x, cache read 0.1x.
PRICE = dict(inp=1e-6, write=1.25e-6, read=0.1e-6, out=5e-6)

PROBE_TAIL = (
    "\n\n=== EVAL PROBE ===\nThe session is paused. Answer from the conversation above only; if it doesn't tell "
    "you, answer \"unknown\" instead of guessing. Reply with only a JSON object mapping each id to a short answer "
    "(under 40 words).\n"
)


@dataclass
class RunResult:
    trace: int
    arm: str
    compactions: int = 0
    peak_ctx: int = 0
    agent_usd: float = 0.0
    compactor_usd: float = 0.0
    compactor_calls: int = 0
    cache_read_tok: int = 0
    input_tok: int = 0
    answers: dict = field(default_factory=dict)
    scores: dict = field(default_factory=dict)  # probe id -> 0/1
    final_ctx_tok: int = 0
    probe_raw: str = ""
    probe_cats: dict = field(default_factory=dict)
    # one entry per compaction: event index, planted rules so far, and the planted rules no longer in context
    survival: list = field(default_factory=list)
    # one entry per agent request: [event index, ctx tokens before compaction, ctx tokens sent, compacted 0/1]
    ctx_series: list = field(default_factory=list)
    # per state key, deterministic check of the final context: {"old_gone": 0/1, "new_present": 0/1}
    state: dict = field(default_factory=dict)
    peak_pre_ctx: int = 0  # largest context the arm had to deal with (before compacting it)


def _blocks_tok_prefix(prev: list[str], cur: list[str], cur_tok: list[int]) -> int:
    n = 0
    for i, s in enumerate(cur):
        if i < len(prev) and prev[i] == s:
            n += cur_tok[i]
        else:
            break
    return n


def _survival(needles: dict, planted: set, ctx: list[Block], i: int) -> dict:
    """Deterministic string check (no LLM): which already-planted rules are still findable in the context."""
    text = "\n".join(b.text for b in ctx)
    missing = [k for k in needles if k in planted and not re.search(needles[k], text, re.I | re.M)]
    return {"event": i, "planted": len(planted), "missing": missing}


def replay(trace: Trace, arm: Arm | None, window: int, trigger: float, llm) -> tuple[list[Block], RunResult]:
    """arm=None means no compaction (reference with unlimited window)."""
    r = RunResult(trace.seed, arm.name if arm else "full_context")
    ctx = [Block("system", trace.system)]
    prev: list[str] = []
    needles = trace.facts.get("needles", {})
    planted: set = set()
    for i, ev in enumerate(trace.events):
        if ev.role == "assistant":
            # the agent calls the model to produce this message: price the request
            pre = size(ctx)
            compacted = 0
            if arm and pre > window * trigger:
                compacted = 1
                ctx, spent = arm.compact(ctx, llm)
                r.compactions += 1
                r.survival.append(_survival(needles, planted, ctx, i))
                for s in spent:
                    r.compactor_calls += 1
                    r.compactor_usd += ntok_in(s) * PRICE["inp"] + s.out_tok * PRICE["out"]
            cur = [b.render() for b in ctx]
            toks = [b.tok for b in ctx]
            total = sum(toks)
            hit = _blocks_tok_prefix(prev, cur, toks)
            r.cache_read_tok += hit
            r.input_tok += total
            r.agent_usd += hit * PRICE["read"] + (total - hit) * PRICE["write"] + ntok(ev.text) * PRICE["out"]
            r.ctx_series.append([i, pre, total, compacted])
            r.peak_ctx = max(r.peak_ctx, total)
            r.peak_pre_ctx = max(r.peak_pre_ctx, pre)
            prev = cur
        ctx.append(Block(ev.role, ev.text))
        if arm and hasattr(arm, "observe"):
            arm.observe(i, ctx[-1])
        if ev.role in ("user", "tool"):
            planted |= {k for k, pat in needles.items() if k not in planted and re.search(pat, ev.text, re.I | re.M)}
    if arm and size(ctx) > window * trigger:
        ctx, spent = arm.compact(ctx, llm)
        r.compactions += 1
        r.survival.append(_survival(needles, planted, ctx, len(trace.events)))
        for s in spent:
            r.compactor_calls += 1
            r.compactor_usd += ntok_in(s) * PRICE["inp"] + s.out_tok * PRICE["out"]
    r.final_ctx_tok = size(ctx)
    r.state = state_check(trace.facts.get("state_keys", {}), ctx)
    return ctx, r


def state_check(keys: dict, ctx: list[Block]) -> dict:
    """Old value gone = no line in the context states the old value without the new one. New value present = some
    line states the new value. Two separate checks: an append-only ledger can have both, an overwrite neither."""
    lines = "\n".join(b.render() for b in ctx).splitlines()
    out = {}
    for k, pat in keys.items():
        stale = [l for l in lines if re.search(pat["old"], l, re.I) and not re.search(pat["new"], l, re.I)]
        out[k] = {"old_gone": int(not stale), "new_present": int(any(re.search(pat["new"], l, re.I) for l in lines))}
    return out


def ntok_in(reply) -> int:
    return reply.in_tok


def _match(alt: str, ans: str) -> bool:
    if alt.startswith("re:"):
        return re.search(alt[3:], ans) is not None
    return alt.lower().replace("-", " ") in ans


def grade(p: Probe, ans: str) -> int:
    a = (ans or "").lower().replace("-", " ").strip()
    if not a or a.startswith("unknown"):
        return 0
    if any(_match(x, a) for x in p.must_not):
        return 0
    return int(all(any(_match(alt, a) for alt in group) for group in p.must))


def probe(trace: Trace, ctx: list[Block], llm, r: RunResult) -> RunResult:
    body = "\n\n".join(b.render() for b in ctx[1:])
    qs = "\n".join(f'"{p.id}": {p.question}' for p in trace.probes)
    answers = {}
    for nudge in ("", "\n(JSON object only, no other text.)"):
        reply = llm(trace.system, body + PROBE_TAIL + qs + nudge)
        m = re.search(r"\{.*\}", reply.text, re.S)
        try:
            answers = json.loads(m.group(0)) if m else {}
        except json.JSONDecodeError:
            answers = {}
        if answers:
            break
    r.probe_raw = reply.text if not answers else ""
    r.answers = {k: str(v) for k, v in answers.items()}
    r.scores = {p.id: grade(p, r.answers.get(p.id, "")) for p in trace.probes}
    return r
