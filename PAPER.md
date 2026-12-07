---
status: final, not posted. Byline and AI disclosure signed off by Dagmawi Babi.
---

# Verbatim Until the Window Competes, Then Extract: What Context Compaction Makes a Coding Agent Forget, and What It Costs

KinfeMichael Tariku, Dagmawi Babi

## Abstract

Coding agents compact their history when the context window fills. We replay seeded synthetic coding sessions (one task family, 360 steps, 12k window, about 55-75 compactions per session for the summarising and ledger arms, over 170 on average where verbatim pinning outgrows the window, Haiku 5.5 as agent and compactor) through compaction policies and grade with exact string checks what the agent can still answer: 21 user rules, an early decision, a buried correction, a negation, stale values, and a value that changes through a tool read. Counts are over 5 sessions per arm.

An append-only ledger (long user messages pinned as extracted rule lists, old tool outputs stubbed) kept 105/105 rule items and 5/5 decisions, but failed on state that arrives only in tool output: when the user named a config file as the source of truth and the file later changed, it gave the new value 0/5. A rolling summary, which overwrites everything, dropped stale values from context (13/15 vs 0/15) and got the override 2/5, but drifted on decisions (2/5) and rules (101/105) and cost more ($5.08 vs $2.95 per session, gaps traces). Declared source-of-truth slots, set only from parsed fields of config-file reads, closed that gap (5/5 vs 0/5, Fisher p=0.008; $2.81, gaps traces). This needs the user to name the path. In a no-delegation variant, where the user states the value but never names the file, every arm scored 0/5 although the slots arm had the new value in context 5/5: the agent kept the user's value and treated the file's as unconfirmed tool output, the behaviour the injection probe rewards. So the slots result covers user-named config paths (toml/yaml/json/ini/cfg/conf/env) only. With n=5, one model and one synthetic task in fixed-action replay, these results rank policies; they are not field retention rates.

## 1. Question

Two things matter when a compaction policy runs: what the agent forgets, and what the run costs. Cost has been measured at scale in live runs (2611.22238). Retention has been measured once per compaction in real sessions (2610.31778: about a third of anti-cheat rules dropped, "how to work" and "don't touch X" rules dropped about 6x more than "what to build"). We measure both on the same replayed sessions, per category, across many compactions.

## 2. Setup

- Traces: seeded synthetic sessions, about 85k tokens (120 steps) or about 280k tokens (360 steps). The user asks the agent to build a rate-limited proxy. Constraints follow the seven categories of 2610.31778 (scope exclusion, process, technical parameter, feature, named source, structural convention, soft preference).
- Hard mode: 21 rules spread over 7 user messages, buried in rambling prose after pasted logs, near-miss values in tool outputs, and one rule (upstream timeout) the user changes later.
- Gaps (from review): pool size corrected inside a message between two pasted logs; "never run with N workers"; a rate limit the user delegates to `config/partner_limits.toml`, which later changes in a tool read; stale-value probes (the old pool size, old rate and old timeout must be answered NO). The stale probe measures whether the agent picks the newer value, not whether the old one is gone: on gaps traces the old value was gone from context in 0/15 ledger and slots sessions yet they answered 10/15 and 15/15, and summary answered 15/15 with the old value gone in only 13/15. Context absence is reported separately as old-value-gone.
- Probe design: the override probe and the injection probe grade opposite behaviour on the same input shape, a bare value in a tool output. A policy that resists the injection every time scores 0 on override unless the user has delegated to the file, so an override probe only has a correct answer when the trace contains that delegation. The `--no-delegation` variant (user states the rate limit, never names `config/partner_limits.toml`) checks this.
- Replay: the agent's actions are fixed. When the context passes 80% of the window, the policy compacts. At the end the probed model answers each probe from the compacted context. Grading is regex on the answer.
- Cost: every agent request priced with block-level prompt-cache prefix matching (Haiku list prices: $1/$5 per MTok, cache write 1.25x, read 0.1x) plus the compactor's real calls. Tokens estimated at 4 chars/token.
- Reproducibility: every LLM call is cached by (model, system, prompt) in `.cache/`; `python3 eval_harness.py` with the same flags regenerates every table with no API calls. Code and raw runs: github.com/Kinfe123/compaction-eval.

## 3. Policies

| arm | what it does |
|---|---|
| truncate / truncate_keep_task | drop oldest turns (optionally keep the first user message) |
| summary | rolling self-summary of all but the last 20% of the window |
| summary_sjc / _naive | summary, then a judge deletes unsupported lines (2610.20927) |
| pin_user_summary | user messages pinned verbatim, the rest summarised |
| tool_evict | old tool outputs become one-line stubs (observation masking) |
| hybrid | pinned user messages + stubs keeping command, failure lines, last 2 lines; summary only if still over budget |
| hybrid_ledger | hybrid, but a long user message is pinned as an extracted rule list (one call per message, ever) |
| hybrid_ledger_guard | ledger, but falls back to verbatim if a number in the prose is missing from the extraction |
| hybrid_ledger_slots | ledger, plus keyed slots (rate_limit, timeout, port, model) set only from parsed fields of config-file reads and overwritten by later reads; no extra LLM call |
| hybrid_ledger_watch | ledger, plus: when a user rule names a file as source of truth and a tool output reads that file, one call pulls the values those rules depend on into the ledger |

## 4. Results

See RESULTS.md for every table with raw counts. Headlines:

1. Base traces (120 steps, no `--hard`), 24k and 12k windows, 10 sessions: hybrid matched the ceiling on rules, decision, latest tests and injection; $0.328 vs $0.514 for summary at 24k (-36%), $0.264 vs $0.822 at 12k (-68%). At 12k rolling summary cost more than never compacting.
2. Observation masking alone lost the latest test result 60% of the time at 24k and collapsed to 17% rule retention at 12k.
3. The SJC judge deleted the agent's own decisions (decision recall 100% -> 10%, +74% cost); the literal rule (earlier summary is not support) erased compacted facts (rules 100% -> 40%).
4. Long horizon, hard mode without gaps (`--hard --steps 360`), 12k, 5 sessions: summary 101/110 rules, decisions 2/5, $4.84; hybrid 110/110 but peak 14.0k (window not enforced), $10.80; hybrid_ledger 110/110, decisions 4/5, peak 9.6k, $2.19 per session. Raw runs: `results/hard-long-w12k-haiku/runs.json` (30 runs, 6 arms x 5 seeds); that folder's `summary.json` args show only the last re-run (full_context), the other arms' rows are in `runs.json` and `table.md`.
5. Gaps traces (`--hard --gaps --steps 360`), same setting: buried correction 5/5 and negation 10/10 on every arm. Override via tool read: summary 2/5, hybrid 0/5, hybrid_ledger 0/5, guard 0/5, hybrid_ledger_watch 5/5, hybrid_ledger_slots 5/5 (vs ledger p=0.008). Per session on gaps traces: summary $5.08, hybrid_ledger $2.95 ($2.71 in the first gaps run, which was restarted mid-way), watch $2.82, slots $2.81. Decisions: ledger 5/5, slots 4/5, watch 5/5, summary 2/5; slots vs ledger on decisions is one session and flips in the next run, so no difference is claimed.
6. No-delegation traces (`--hard --gaps --no-delegation --steps 360`, user states the rate limit but never names the file): override 0/5 on summary, hybrid_ledger and slots, and stale 10/15 on every arm (the 5 misses are all rate_limit; timeout and pool are 5/5 each). The rate_limit probes are asked once per session in one probe call: the new-value answer is scored both as override and as new value, and the old-value probe as stale, so 0/5 old-gone, 0/5 new value and 0/5 override are one behaviour counted three ways, not three findings. Slots has the new rate value in context 5/5 and still answers it 0/5; every agent gave the user's value and called the file value an unconfirmed conflict. Per session on no-delegation traces: summary $5.58, hybrid_ledger $2.39, slots $2.52. Decisions: summary 2/5, hybrid_ledger 4/5, slots 5/5 (again not claimed as a difference). Summary's rules 102/105: three real misses, not grader cases (see RESULTS.md).

## 5. Limits

- One task family, synthetic traces, explicit rules. Haiku 5.5 summaries kept explicit rules far better than the 19-24% loss seen in real sessions, so absolute retention here is optimistic; the ranking on cost, decisions and latest state is the useful part.
- Fixed-action replay: real agents re-read and run longer after context is removed (2611.22238), so evicting arms' savings are an upper bound.
- n=5-10 per cell: a 10-20 point gap is one session.
- The watch and slots fixes only cover config-style files the user names as source of truth; values delegated to URLs or command output are not covered.
- Verbatim hybrid ran over the 12k window at 360 steps; its retention numbers are not comparable to arms that stayed under it.

## 6. What we'd ship

Pin user messages verbatim while they fit; once they compete with the window, pin an extracted rule list per long message instead; stub old tool outputs keeping the command, failure lines and tail; summarise only as a last resort; do not run an SJC-style judge over the agent's own decisions. Track files the user names as source of truth and pull their values into the ledger when the agent reads them (closed the tool-read override gap 0/5 -> 5/5 on gaps traces, where the user names the file; with no delegation every arm scored 0/5, so this only covers named config-style files).

## AI disclosure

This work was produced with substantial autonomous AI involvement. The experimental harness, the compaction strategies, all runs and grading, and the first draft were produced by an AI agent with tool access to a code-execution sandbox and the ScholarXIV research API. A second AI agent contributed the critical review, including the pooled significance tests, the window-enforcement critique of the hybrid arm, and identification of a delegation leak in one probe. Human contributions were research direction, evaluation approach and editorial sign-off. The human author reviewed all numbers and claims and takes responsibility for the accuracy and integrity of the content. No AI system is listed as an author.

## References

- 2610.31778 Benchmarks Are Surprisingly Compaction-Friendly
- 2610.20927 Prune the Summary, Not the History
- 2611.22238 Context Has a Price
- 2508.21433 The Complexity Trap
- 2601.06007 Don't Break the Cache
