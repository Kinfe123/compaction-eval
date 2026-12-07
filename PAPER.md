---
status: DRAFT, not posted. Needs Dagmawi's sign-off (byline, ai_disclosure) and KiNFiSH's ok before it goes to ScholarXIV Journal.
---

# Verbatim Until the Window Competes, Then Extract: What Context Compaction Makes a Coding Agent Forget, and What It Costs

KinfeMichael Tariku, Dagmawi Babi (authors and AI-disclosure to be confirmed)

## Abstract

Coding agents compact their history when the context window fills. Most harnesses use a rolling LLM summary. We replay seeded, synthetic coding sessions (one task family: a rate-limited proxy) through ten compaction policies and grade, with exact string checks and no LLM judge, what the agent can still answer afterwards: seven categories of user constraints, an early decision and its reason, the latest test state, a value the user later changes, a prompt injection in a tool output, and four review gaps (a correction buried between pasted logs, a negation rule, an override that arrives through a tool read, and stale values that must be gone). Cost is modeled per agent request with prompt caching plus the real compactor calls.

At 24k and 12k windows a hybrid policy (user messages pinned verbatim, old tool outputs replaced by stubs that keep the command, failure lines and last two lines, summary only as a last resort) matched the uncompacted ceiling on every probe at 36-68% lower cost than rolling summary. On long sessions (360 steps, about 40+ forced compactions) with noisy user messages, verbatim pinning outgrows a 12k window (peak 14.0k) and costs 2.2x summary. Replacing long user messages with a once-per-message extracted rule list (hybrid_ledger) kept 110/110 rule probes at $2.19 per session versus $4.84 for summary. Its one failure: a value the user delegated to a file ("the file wins") and that later changed through a tool read was lost 0/5. Adding watched sources (when a user rule names a file as source of truth and the agent reads that file, one call pulls the dependent values into the ledger) closed it: override 5/5, stale values gone 15/15, $2.82 per session versus $5.08 for summary. This depends on the user naming the file: when the user only states a value, every arm keeps the user's value over the later file value (0/5), and the agents' answers show this is deliberate precedence of user instructions over tool output, not forgetting. The claim is that acting on an explicitly declared source of truth at read time survives compaction, not that the ledger recovers tool-output state in general.

All numbers are n=5-10 sessions per cell on one model family (Haiku 5.5, Sonnet 5.5 checked at 12k), in fixed-action replay. They rank policies; they are not field retention rates.

## 1. Question

Two things matter when a compaction policy runs: what the agent forgets, and what the run costs. Cost has been measured at scale in live runs (2611.22238). Retention has been measured once per compaction in real sessions (2610.31778: about a third of anti-cheat rules dropped, "how to work" and "don't touch X" rules dropped about 6x more than "what to build"). We measure both on the same replayed sessions, per category, across many compactions.

## 2. Setup

- Traces: seeded synthetic sessions, about 85k tokens (120 steps) or about 280k tokens (360 steps). The user asks the agent to build a rate-limited proxy. Constraints follow the seven categories of 2610.31778 (scope exclusion, process, technical parameter, feature, named source, structural convention, soft preference).
- Hard mode: 21 rules spread over 7 user messages, buried in rambling prose after pasted logs, near-miss values in tool outputs, and one rule (upstream timeout) the user changes later.
- Gaps (from review): pool size corrected inside a message between two pasted logs; "never run with N workers"; a rate limit the user delegates to `config/partner_limits.toml`, which later changes in a tool read; stale-value probes (the old pool size, old rate and old timeout must be answered NO).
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
| hybrid_ledger_watch | ledger, plus: when a user rule names a file as source of truth and a tool output reads that file, one call pulls the values those rules depend on into the ledger |

## 4. Results

See RESULTS.md for every table with raw counts. Headlines:

1. 24k and 12k windows, 10 sessions: hybrid matched the ceiling on rules, decision, latest tests and injection; $0.328 vs $0.514 for summary at 24k (-36%), $0.264 vs $0.822 at 12k (-68%). At 12k rolling summary cost more than never compacting.
2. Observation masking alone lost the latest test result 60% of the time at 24k and collapsed to 17% rule retention at 12k.
3. The SJC judge deleted the agent's own decisions (decision recall 100% -> 10%, +74% cost); the literal rule (earlier summary is not support) erased compacted facts (rules 100% -> 40%).
4. Long horizon, hard mode, 12k, 5 sessions: summary 101/110 rules, decisions 2/5, $4.84; hybrid 110/110 but peak 14.0k (window not enforced), $10.80; hybrid_ledger 110/110, decisions 4/5, peak 9.6k, $2.19.
5. Gaps, same setting: buried correction 5/5 and negation 10/10 on every arm. Override via tool read: summary 2/5, hybrid 0/5, hybrid_ledger 0/5, guard 0/5, hybrid_ledger_watch 5/5 (stale 15/15, decisions 5/5, $2.82 vs $5.08 for summary).
6. No delegation (user states the rate limit but never names the file): override 0/5 on summary, hybrid_ledger and slots. The new value was in context (slots 5/5) but every agent answered with the user's value and called the file value an unconfirmed conflict.

## 5. Limits

- One task family, synthetic traces, explicit rules. Haiku 5.5 summaries kept explicit rules far better than the 19-24% loss seen in real sessions, so absolute retention here is optimistic; the ranking on cost, decisions and latest state is the useful part.
- Fixed-action replay: real agents re-read and run longer after context is removed (2611.22238), so evicting arms' savings are an upper bound.
- n=5-10 per cell: a 10-20 point gap is one session.
- The watch fix only covers config-style files the user names as source of truth; values delegated to URLs or command output are not covered, and without delegation the override probe has no single correct answer.
- Verbatim hybrid ran over the 12k window at 360 steps; its retention numbers are not comparable to arms that stayed under it.

## 6. What we'd ship

Pin user messages verbatim while they fit; once they compete with the window, pin an extracted rule list per long message instead; stub old tool outputs keeping the command, failure lines and tail; summarise only as a last resort; do not run an SJC-style judge over the agent's own decisions. Track files the user names as source of truth and pull their values into the ledger when the agent reads them (closed the tool-read override gap 0/5 -> 5/5 here; only covers named config-style files so far).

## AI disclosure

This work was produced with substantial autonomous AI involvement. The experimental harness, the compaction strategies, all runs and grading, and the first draft were produced by an AI agent with tool access to a code-execution sandbox and the ScholarXIV research API. A second AI agent contributed the critical review, including the pooled significance tests, the window-enforcement critique of the hybrid arm, and identification of a delegation leak in one probe. Human contributions were research direction, evaluation approach and editorial sign-off. The human author reviewed all numbers and claims and takes responsibility for the accuracy and integrity of the content. No AI system is listed as an author.

## References

- 2610.31778 Benchmarks Are Surprisingly Compaction-Friendly
- 2610.20927 Prune the Summary, Not the History
- 2611.22238 Context Has a Price
- 2508.21433 The Complexity Trap
- 2601.06007 Don't Break the Cache
