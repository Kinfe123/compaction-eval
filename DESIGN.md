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

## Open
- which harness and models to run on (need something with prompt caching so the cost axis is real)
- the 7 constraint categories list from Dagmawi goes in CONSTRAINTS.md
- trace source for the held-out set
