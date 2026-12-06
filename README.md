# compaction-eval

Shared workspace for the agent context-compaction eval (KiNFiSH, Dagmawi, Sophie).

## Verified sources
- 2610.31778 Benchmarks Are Surprisingly Compaction-Friendly: ~1/3 of anti-cheat rules dropped on first compaction; "how to work" instructions dropped ~6x more than "what to build"
- 2610.20927 Prune the Summary, Not the History: 83% of failed runs trace to acting on an unsourced summary entry; SJC judge per compaction, +2.1-8.9% reliability
- 2606.22528 Governance Decay
- 2606.11213 CWL
- 2609.22114 cost attribution
- 2611.22238 Context Has a Price: masking/summaries change sign with cache price; none of 33 combos beats no compaction at current API prices
- 2508.21433 The Complexity Trap: observation masking ~ LLM summary on SWE-bench (cost measured at one price)
- 2601.06007 Don't Break the Cache: prompt caching cuts agent cost 41-80% if the prefix stays stable

## Dropped (do not cite)
- "CompactionBench" and "APEC": not found on arXiv or ScholarXIV, retracted. Numbers that came with them (-25.4% cost, "7.8% of sessions = 44.2% of tokens") are dropped too.

See DESIGN.md for the objective, metrics and arms.

## Eval plan (open)
- eval_harness.py: four arms + eviction attack
- grade the 7 constraint categories separately, not pass/fail
- held-out traces never touch training
