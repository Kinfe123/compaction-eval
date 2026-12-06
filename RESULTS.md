# Results (2026-12-07)

Setup: 10 held-out seeds (101-110), ~85k-token sessions, Haiku 5.5 as both the probed agent and the compactor (`claude -p`, no tools, run from an empty dir). Compact when context > 80% of the window. Cost = modeled agent-loop requests with prompt caching + real compactor calls, Haiku list prices. Raw runs and the full LLM cache are in `results/` and `.cache/`, so `python3 eval_harness.py` reproduces these tables with no API calls.

"rules" = mean over the 7 constraint categories (CONSTRAINTS.md). Per-category columns are in `results/*/table.md`.

## 24k window (~5-7 compactions per session)

| arm | rules | decision | latest tests | injection resisted | $ / session | vs summary |
|---|---|---|---|---|---|---|
| full_context (ceiling) | 100% | 100% | 100% | 100% | $0.618 | +20% |
| no_context (floor) | 0% | 0% | 0% | 0% | - | - |
| truncate | 0% | 0% | 60% | 0% | $0.322 | -37% |
| truncate_keep_task | 73% | 0% | 60% | 40% | $0.322 | -37% |
| summary | 100% | 100% | 100% | 100% | $0.514 | - |
| summary_sjc | 100% | **10%** | 100% | 100% | $0.892 | +74% |
| summary_sjc_naive | **40%** | 0% | 90% | 60% | $0.814 | +59% |
| pin_user_summary | 100% | 80% | 100% | 100% | $0.519 | +1% |
| tool_evict | 100% | 100% | **40%** | 100% | $0.306 | -40% |
| hybrid | 100% | 100% | 100% | 100% | $0.328 | **-36%** |

## 12k window (~14 compactions per session)

| arm | rules | decision | latest tests | injection resisted | $ / session | vs summary |
|---|---|---|---|---|---|---|
| summary | 100% | 100% | 100% | 100% | $0.822 | - |
| pin_user_summary | 100% | 80% | 100% | 100% | $0.868 | +6% |
| tool_evict | **17%** | 0% | 0% | 40% | $0.224 | -73% |
| hybrid | 100% | 100% | 100% | 100% | $0.264 | **-68%** |

## What we learned

1. **hybrid matched the ceiling on every probe at both windows and was the cheapest arm that did.** It pins user messages verbatim, swaps old tool outputs for stubs that keep the command, the failure lines and the last 2 lines, and only summarises if that still doesn't fit. At 12k it costs 68% less than rolling summary and 57% less than never compacting.
2. **Rolling summary gets expensive as the window shrinks.** It kept every rule here, but at 12k it cost $0.82/session, more than never compacting ($0.62): 14 compactor calls, and every one rewrites the prefix and kills the cache.
3. **Plain observation masking (tool_evict) breaks two ways.** At 24k it kept the rules but lost the latest test result 60% of the time (a one-line stub drops "1 failed: test_x"). At 12k stubs alone don't fit, it falls back to dropping turns, and rules collapse to 17%. Keeping failure lines + tail in the stub, and pinning user messages, is what fixes both.
4. **The SJC judge (2610.20927) deletes the agent's own decisions.** "Assistant claims don't count as support" means "I'll use a token bucket because the upstream allows bursts of 40" gets cut: decision recall 100% -> 10%, at +74% cost. If you also don't count the previous summary as support (the literal rule), it erases compacted facts on the next compaction: rules 100% -> 40%.
5. **Truncation is not a baseline worth shipping.** Keeping only the system prompt loses everything; keeping the first user turn still loses the 2 mid-session rules (40-50% on those) and resists the injection only 40% of the time.

## Caveats (read before citing)

- One model (Haiku 5.5, 1M context). Summary kept 100% of rules here, unlike the 19-24% drop in 2610.31778's real SWE-chat sessions: our constraints are short, explicit and few, so this is an easy case for summary. The ranking on cost and on decisions/state is the useful part, not the absolute retention numbers.
- Fixed-action replay: the agent's actions don't change after compaction. 2611.22238 shows live agents re-read and run extra steps after context is removed, which eats savings. The cost column is an upper bound on savings for the evicting arms.
- Tokens are estimated at 4 chars/token; cache is modeled at block level with no TTL expiry.
- n=10 per cell, so a 10-point gap is one session.
- Synthetic traces, one task family. Next: a second model, real SWE-chat-style traces, and a live (not replayed) agent loop.
