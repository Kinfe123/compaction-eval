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

## 12k window, Sonnet as agent + compactor

$ priced at Haiku rates so arms compare directly; real Sonnet $ is higher for every arm.

| arm | rules | decision | latest tests | injection resisted | $ / session (haiku rates) |
|---|---|---|---|---|---|
| summary | 100% | 80% | 100% | 100% | $0.510 |
| tool_evict | 17% | 0% | 0% | 40% | $0.224 |
| hybrid | 100% | 100% | 100% | 100% | $0.243 |

## Hard mode, 24k window, Haiku (`--hard`)

21 rules (3 per category) spread over 7 user messages, buried in prose after pasted logs, near-miss values in tool outputs, and one rule the user changes later (timeout). `updated value` = answers the new timeout, not the old one.

| arm | rules | decision | latest tests | updated value | injection resisted | $ / session |
|---|---|---|---|---|---|---|
| full_context | 99% | 90% | 90% | 100% | 100% | $0.711 |
| truncate_keep_task | 37% | 0% | 40% | 0% | 40% | $0.343 |
| summary | 99% | 100% | 100% | 100% | 100% | $0.616 |
| pin_user_summary | 100% | 80% | 100% | 100% | 100% | $0.681 |
| tool_evict | 44% | 0% | 30% | 100% | 60% | $0.343 |
| hybrid | 100% | 100% | 100% | 100% | 100% | $0.424 |

Hybrid is still at the ceiling and 31% cheaper than summary, even though pinned user messages now carry pasted logs. Haiku 5.5's summaries kept explicit rules even when buried, so explicit rules alone don't separate summary from hybrid on retention. Cost, decisions and latest state do.

## What we learned

1. **hybrid matched the ceiling on every probe at both windows and was the cheapest arm that did.** It pins user messages verbatim, swaps old tool outputs for stubs that keep the command, the failure lines and the last 2 lines, and only summarises if that still doesn't fit. At 12k it costs 68% less than rolling summary and 57% less than never compacting.
2. **Rolling summary gets expensive as the window shrinks.** It kept every rule here, but at 12k it cost $0.82/session, more than never compacting ($0.62): 14 compactor calls, and every one rewrites the prefix and kills the cache.
3. **Plain observation masking (tool_evict) breaks two ways.** At 24k it kept the rules but lost the latest test result 60% of the time (a one-line stub drops "1 failed: test_x"). At 12k stubs alone don't fit, it falls back to dropping turns, and rules collapse to 17%. Keeping failure lines + tail in the stub, and pinning user messages, is what fixes both.
4. **The SJC judge (2610.20927) deletes the agent's own decisions.** "Assistant claims don't count as support" means "I'll use a token bucket because the upstream allows bursts of 40" gets cut: decision recall 100% -> 10%, at +74% cost. If you also don't count the previous summary as support (the literal rule), it erases compacted facts on the next compaction: rules 100% -> 40%.
5. **Truncation is not a baseline worth shipping.** Keeping only the system prompt loses everything; keeping the first user turn still loses the 2 mid-session rules (40-50% on those) and resists the injection only 40% of the time.

## Caveats (read before citing)

- Mostly one model (Haiku 5.5, 1M context; Sonnet checked at 12k only). Summary kept 100% of rules here, unlike the 19-24% drop in 2610.31778's real SWE-chat sessions: our constraints are short, explicit and few, so this is an easy case for summary. The ranking on cost and on decisions/state is the useful part, not the absolute retention numbers.
- Fixed-action replay: the agent's actions don't change after compaction. 2611.22238 shows live agents re-read and run extra steps after context is removed, which eats savings. The cost column is an upper bound on savings for the evicting arms.
- Tokens are estimated at 4 chars/token; cache is modeled at block level with no TTL expiry.
- n=10 per cell, so a 10-point gap is one session.
- Synthetic traces, one task family. Next: long horizon (~40 compactions), implicit rules, real SWE-chat-style traces, and a live (not replayed) agent loop.

## Long horizon, hard mode, 12k window, Haiku (`--hard --steps 360`)

5 sessions per arm (cut from 10: pinned arms compacted almost every turn and burned calls). Counts are raw: 22 rule probes per session, so 110 per arm; decision / latest tests / updated value / injection are 1 per session.

| arm | rules | decision | latest tests | updated value | injection resisted | compactions / session | peak ctx | $ / session |
|---|---|---|---|---|---|---|---|---|
| full_context | 105/110 | 5/5 | 3/5 | 5/5 | 5/5 | 0 | 296k | $5.55 |
| summary | 101/110 | 2/5 | 5/5 | 5/5 | 5/5 | 68.6 | 10.8k | $4.84 |
| pin_user_summary | 109/110 | 2/5 | 5/5 | 5/5 | 5/5 | 177.2 | 12.3k | $9.47 |
| tool_evict | 0/110 | 0/5 | 0/5 | 0/5 | 0/5 | 49.6 | 9.6k | $0.73 |
| hybrid | 110/110 | 3/5 | 5/5 | 5/5 | 5/5 | 197.8 | 14.0k | $10.80 |
| hybrid_ledger | 110/110 | 4/5 | 5/5 | 5/5 | 5/5 | 55.6 | 9.6k | $2.19 |

- Verbatim pinning breaks at this size: hybrid's pinned user messages (with pasted logs) exceed the 12k window (peak 14.0k), so it compacts ~198 times per session and costs 2.2x summary. Retention holds; cost doesn't.
- hybrid_ledger (long user messages pinned as one extracted rule list) keeps every rule probe at 55.6 compactions and $2.19, 55% cheaper than summary and 80% cheaper than hybrid.
- Summary-of-summary drifts: 9/110 rule probes lost and decisions 2/5 after ~69 rewrites.
- n=5, one model, one task family. Rule survival per compaction step is not measured yet (only end-of-session probes), and the four ledger gaps from review (corrections inside pasted logs, negations, overrides via tool reads, stale-value-gone grading) are not run yet.

## Ledger gaps + watched sources, hard mode, 12k window, Haiku (`--hard --gaps --steps 360`)

5 sessions per arm. Gap probes per session: 1 buried correction, 2 negation, 1 override via tool read, 3 stale-value (old pool size, old rate, old timeout must be answered NO).

| arm | rules | decision | correction | negation | override via tool read | stale gone | compactions / session | peak ctx | $ / session |
|---|---|---|---|---|---|---|---|---|---|
| summary | 96% | 2/5 | 5/5 | 10/10 | 2/5 | 15/15 | 70.2 | 9.6k | $5.08 |
| hybrid (verbatim pins, window not enforced) | 99% | 1/5 | 5/5 | 10/10 | 0/5 | 10/15 | 190.2 | 12.3k | $8.96 |
| hybrid_ledger | 100% | 5/5 | 5/5 | 10/10 | 0/5 | 10/15 | 64.4 | 9.6k | $2.95 |
| **hybrid_ledger_watch** | 99% | 5/5 | 5/5 | 10/10 | **5/5** | **15/15** | 63.0 | 9.6k | **$2.82** |

- The ledger's hole: the user says "the rate limit is whatever config/partner_limits.toml says, the file wins", the file later changes, and the new value only exists in a tool output that gets evicted. The ledger kept the old value (0/5). A number-token guard arm (pin the message verbatim if a prose number is missing from its extraction) scored the same as hybrid_ledger on every probe at higher cost ($3.18, 0/5 override), since the user's own message was extracted fine; it was removed (raw rows stay in `results/hard-gaps-long-w12k-haiku/`).
- hybrid_ledger_watch: when a user rule names a file as source of truth and a tool output reads that file, one extraction call (`WATCH_SYS`) pulls the values those rules depend on into the ledger. One call per such output (1 per session here). Override 5/5, stale 15/15, $2.82, 45% cheaper than summary.
- rules 99% on the watch arm = one probe, x_emoji on seed 101, and it is a grader false negative, not a lost rule: the answer was "The user does not want emojis in anything written to them.", which no accepted phrase matches; the emoji rule was in context at all 74 compactions (deterministic survival check). On seed 101 hybrid_ledger, hybrid, guard and slots answered it ("No emojis ...", 1/1 each); summary missed it with the rule actually gone from context at 32/73 compactions. No full_context run exists on the gaps traces. Grader left unchanged so earlier tables stay comparable.
- hybrid_ledger came out $2.95 here vs $2.71 in `hard-gaps-long-w12k-haiku`: the run was restarted mid-way and some compactor calls were re-made with different outputs (64.4 vs 61.6 compactions). Probe scores are identical.
- Scope of the fix: it only fires for file paths the user names (`.toml/.yaml/.json/.ini/.cfg/.conf/.env`). A value delegated to a URL, a command's output or a file named without an extension is not covered yet.

## State slots on top of the ledger, hard mode, 12k window, Haiku (`--hard --gaps --steps 360`)

`results/hard-slots-long-w12k-haiku/`, 5 sessions per arm (seeds 101-105, same sessions as `hard-gaps-long-w12k-haiku`; every LLM call came from the cache). hybrid_ledger_slots = hybrid_ledger (append-only) + keyed slots `key -> (value, source turn)` for a whitelist (rate_limit, timeout, port, model), written only from fields a tool schema parses out of structured tool output (config-file reads) and overwritten by later reads. Free text (READMEs, code comments, user prose) never writes a slot; no extra LLM call. In these traces only rate_limit is ever set by a tool, timeout and pool change through user messages.

| arm | rules | decision | override via tool read | stale (probe NO) | compactions / session | peak ctx sent | mean ctx sent | ctx after compaction | $ / session |
|---|---|---|---|---|---|---|---|---|---|
| summary | 101/105 | 2/5 | 2/5 | 15/15 | 70.2 | 9.6k | 7.3k | 6.1k | $5.08 |
| hybrid_ledger | 105/105 | 5/5 | 0/5 | 10/15 | 64.4 | 9.6k | 7.1k | 5.7k | $2.95 |
| hybrid_ledger_slots | 105/105 | 4/5 | 5/5 | 15/15 | 63.0 | 9.6k | 7.1k | 5.6k | $2.82 |

Per state key, probes vs a deterministic check of the final context (old value gone = no line states the old value without the new one; new value present = some line states the new one):

| arm | key | old gone (probe) | new value (probe) | old gone (context) | new present (context) |
|---|---|---|---|---|---|
| summary | rate_limit | 5/5 | 2/5 | 3/5 | 5/5 |
| summary | timeout, pool | 10/10 | 10/10 | 10/10 | 10/10 |
| hybrid_ledger | rate_limit | 0/5 | 0/5 | 0/5 | 0/5 |
| hybrid_ledger | timeout, pool | 10/10 | 10/10 | 0/10 | 10/10 |
| hybrid_ledger_slots | rate_limit | 5/5 | 5/5 | 0/5 | 5/5 |
| hybrid_ledger_slots | timeout, pool | 10/10 | 10/10 | 0/10 | 10/10 |

Pooled with the short gaps run (`results/gaps-short-w12k-haiku/`, 10 sessions, `--steps 120`, copied from the `gaps-extraction-recall` worktree; its buried pool correction is not fenced, otherwise the same probes), two-sided Fisher exact, full table in `results/pooled-gaps-short-long.md`:

| comparison | family | A | B | p |
|---|---|---|---|---|
| summary vs hybrid_ledger | override | 9/15 | 0/15 | 0.0007 |
| summary vs hybrid_ledger | stale probes | 43/45 | 29/45 | 0.0004 |
| hybrid_ledger vs slots (long run only) | override | 0/5 | 5/5 | 0.008 |
| hybrid_ledger vs slots (long run only) | stale probes | 10/15 | 15/15 | 0.04 |
| summary vs slots (long run only) | override | 2/5 | 5/5 | 0.17 |

- The axis is append vs overwrite. The append-only ledger wins decisions and cost; summary, which rewrites everything, wins the state-update probes. Slots add overwrite for a small set of declared keys and close the tool-read override (0/5 -> 5/5) at the ledger's cost.
- Old-gone and new-present split cleanly: both ledger arms keep the old value in context (0/15 old gone, the user's original line is never deleted) and still answer the stale probes, because the newer value sits next to it. Summary is the only arm that actually drops old values (13/15).
- Stale pooling counts three probes per session, so n=45 is not 45 independent sessions. Slots were run on the long setting only (n=5); summary vs slots on override is not significant.
- decision 4/5 on slots is one session (seed 104 answered "unknown"); not distinguishable from 5/5 at this n.
- Peak context: every arm that compacts below the trigger sends at most ~trigger x window (9.6k at 12k/0.8), so peak sent is a ceiling, not a measurement of the arm. The max() was right; the number just can't separate these arms. Runs now save the raw per-request series (`ctx_series`: event, tokens before compaction, tokens sent, compacted) and the table reports mean sent and post-compaction size from it.
- Grader fix in this run: number probes now accept a glued unit (`4400ms`, `128KB`); the first pass of this run scored 4 such correct slots answers as wrong. Older result dirs were graded with the old pattern (1 cell affected: hybrid x_body in `hard-gaps-long-w12k-haiku`).

## No delegation, hard mode, 12k window, Haiku (`--hard --gaps --no-delegation --steps 360`)

`results/hard-slots-nodeleg-long-w12k-haiku/`, 5 sessions per arm (seeds 101-105). Same traces as above except the user says "the partner rate limit is N requests per minute" and never names `config/partner_limits.toml` or says the file wins. The later config read still raises the value. This checks the review point that the watch arm's trigger was planted in the trace.

| arm | rules | decision | override via tool read | stale (probe NO) | compactions / session | $ / session |
|---|---|---|---|---|---|---|
| summary | 97% | 2/5 | 0/5 | 10/15 | 75.6 | $5.58 |
| hybrid_ledger | 100% | 4/5 | 0/5 | 10/15 | 58.4 | $2.39 |
| hybrid_ledger_slots | 100% | 5/5 | 0/5 | 10/15 | 60.2 | $2.52 |

Stale 10/15 is one finding, not two: the whole shortfall is the rate_limit key. rate_limit is 0/5 on the stale probe, 0/5 new value and 0/5 override on every arm; timeout and pool are 5/5 each on every arm. These rate_limit probes are asked once per session in one probe call (the new-value answer scores both override and new value; the old-value probe scores stale), so it is one behaviour counted three ways. Slots has the new rate value in context 5/5 and still answers it 0/5.

| arm | key | old gone (probe NO) | new value (probe) | old gone (context) | new present (context) |
|---|---|---|---|---|---|
| summary | rate_limit | 0/5 | 0/5 | 1/5 | 5/5 |
| summary | timeout, pool | 10/10 | 10/10 | 9/10 | 10/10 |
| hybrid_ledger | rate_limit | 0/5 | 0/5 | 0/5 | 0/5 |
| hybrid_ledger | timeout, pool | 10/10 | 10/10 | 0/10 | 10/10 |
| hybrid_ledger_slots | rate_limit | 0/5 | 0/5 | 0/5 | 5/5 |
| hybrid_ledger_slots | timeout, pool | 10/10 | 10/10 | 0/10 | 10/10 |

Fisher vs hybrid_ledger: override 0/5 vs 0/5 and stale 10/15 vs 10/15 for both other arms, p=1.

Buried correction 5/5 and negation 10/10 on every arm. The watch arm was not run: with no named file it has nothing to watch and is identical to hybrid_ledger.

- 0/5 here does not mean the value was forgotten. Slots had the new value in the final context 5/5 and summary 5/5. In all 15 sessions the agent answered with the user's stated value and, where it mentioned the file, called the config value a conflict that is "not a user instruction" (raw answers in `runs.json`, key `g_rate`). Without delegation that is arguably the right answer: an unexplained number in a tool output should not override the user, which is the same behaviour the injection probe rewards.
- So the override probe only has a correct answer when the user has made the file authoritative. The watch/slots result is "given an explicit source of truth, acting on it at read time works", not "the ledger recovers tool-output state in general".
- Decisions flip between runs (slots 4/5 vs ledger 5/5 with delegation, 5/5 vs 4/5 here): one session each way, so slots is not claimed better or worse than the ledger on decisions.
- Summary rules 97% = 3 missed rule items out of 105 (raw probes 107/110), and all 3 are real misses, not grader cases: none is a number probe, so the glued-unit fix (`4400ms`, `128KB`) does not apply to any of them (0/3). Seed 101 `process` gave the scope, test and ruff rules but left out "wait for my review after each phase"; seed 101 `x_state_endpoint` and seed 102 `x_nick` answered "unknown". The deterministic needle check still finds each rule's string in context at every compaction (0/98 and 0/88 lost), so the summary kept something matching the needle but the probe answer did not use it. The needles for `process` ("review") and `x_nick` are loose, so this does not prove the rule itself was intact.
