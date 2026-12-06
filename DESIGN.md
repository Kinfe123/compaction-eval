# What "optimal compaction" means here

Compaction = what an agent does to its history when the context gets full. We want the policy that keeps the model smartest per dollar.

## Objective (per run)

    score = task_success
          + w_c * constraint_retention     # 7 categories, graded separately
          - w_$ * total_cost                # input + output + cache misses + compactor calls
          - w_h * acting_on_unsourced_state # 2610.20927: 83% of failures

No single number wins on its own. We report the full table per arm and pick on the Pareto front (cost vs success vs retention).

## What we measure
- success: task passes on held-out traces (never used for tuning)
- retention: per constraint category, still obeyed N turns after each compaction. Track "how to work" vs "what to build" separately (2610.31778: the first drops ~6x more)
- cost: tokens in/out, prompt-cache hit rate (a compaction rewrites the prefix and kills the cache), compactor model calls
- context: peak and mean context length, number of compactions
- drift: summary entries with no supporting env output (the SJC signal)

## Arms (start here, cheapest first)
1. baseline: truncate oldest turns
2. rolling LLM summary (what most harnesses do today)
3. summary + SJC judge: delete summary entries no tool output supports (2610.20927)
4. pinned constraints: system rules and "how to work" instructions live outside the compactable region, never summarised
5. tool-output eviction: drop or stub stale tool results first, keep reasoning and decisions
6. offload + retrieve: move evicted history to a store, let the agent search it back
7. combos of 3/4/5, plus compaction trigger timing (fixed threshold vs on task boundaries)

## Attacks
- eviction attack: plant a constraint early, force compactions, check it survives
- poisoned summary: inject an unsourced "fact" into history and see if the agent acts on it

## What the literature already settles (Dec 2026)

- Price the run, not the tokens: cost = U + c*C + p*O (uncached, cached, output). Rankings flip with c (2611.22238).
- At current API cache prices (c = 0.025-0.1) none of 33 method x model x scaffold combos beat "no compaction" live (2611.22238).
  Rolling observation masking: +87-116% at c=0.1, -19-25% at c=1. Batched masking: break-even c ~ 0.21.
- Fixed-action savings are eaten by behavior: masked agents re-fetch and run longer. Measure steps and re-reads, not just cost.
- Deterministic digests (code-made summary of each tool output) instead of blank placeholders: -13-17% at c=0.1 on long runs (GLM-4.7-Flash), break-even c ~ 0.11 otherwise.
- Summaries elongate trajectories (2508.21433, +13-15% turns).
- Our replay of the 2508.21433 runs agrees on direction (rolling masking: 98% -> 54% cache hit). See analysis/README.md.

## v2 policy (what we'd ship today)

1. No compaction while the context fits. The cached history is cheap, compacting it is not.
2. When forced (near the window limit), compact once, in one large batch, so the cache breaks once.
3. Replace old tool outputs with deterministic digests, not placeholders; LLM summary only as the last resort for bounding length.
4. Pinned constraints and "how to work" rules live above the compacted region and are never rewritten (2610.31778).
5. SJC check on any LLM summary entry (2610.20927).

So the open question is no longer cost; it's what happens at the forced compaction: constraint retention and drift (arms 3-5, the attacks).

## Open
- which harness and models to run on (need something with prompt caching so the cost axis is real). Run conditions sequentially or on separate servers: concurrent conditions share cached prefixes and bias cost (2611.22238)
- the 7 constraint categories list from Dagmawi goes in CONSTRAINTS.md
- trace source for the held-out set
