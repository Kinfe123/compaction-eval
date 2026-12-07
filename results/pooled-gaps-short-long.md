Pooled over: gaps-short-w12k-haiku, hard-slots-long-w12k-haiku. Cells: k/n [dirs with data].

| arm | override | stale | old_gone (context) | new_present (context) |
|---|---|---|---|---|
| summary | 9/15 [2] | 43/45 [2] | 13/15 [1] | 15/15 [1] |
| hybrid_ledger | 0/15 [2] | 29/45 [2] | 0/15 [1] | 10/15 [1] |
| hybrid_ledger_slots | 5/5 [1] | 15/15 [1] | 0/15 [1] | 15/15 [1] |

Pairwise, two-sided Fisher exact, over the dirs where both arms have data for that family:

| arm A | arm B | family | dirs | A k/n | B k/n | p |
|---|---|---|---|---|---|---|
| summary | hybrid_ledger | override | gaps-short-w12k-haiku, hard-slots-long-w12k-haiku | 9/15 | 0/15 | 0.0007 |
| summary | hybrid_ledger | stale | gaps-short-w12k-haiku, hard-slots-long-w12k-haiku | 43/45 | 29/45 | 0.000365 |
| summary | hybrid_ledger | old_gone (context) | hard-slots-long-w12k-haiku | 13/15 | 0/15 | 1.75e-06 |
| summary | hybrid_ledger | new_present (context) | hard-slots-long-w12k-haiku | 15/15 | 10/15 | 0.0421 |
| summary | hybrid_ledger_slots | override | hard-slots-long-w12k-haiku | 2/5 | 5/5 | 0.167 |
| summary | hybrid_ledger_slots | stale | hard-slots-long-w12k-haiku | 15/15 | 15/15 | 1 |
| summary | hybrid_ledger_slots | old_gone (context) | hard-slots-long-w12k-haiku | 13/15 | 0/15 | 1.75e-06 |
| summary | hybrid_ledger_slots | new_present (context) | hard-slots-long-w12k-haiku | 15/15 | 15/15 | 1 |
| hybrid_ledger | hybrid_ledger_slots | override | hard-slots-long-w12k-haiku | 0/5 | 5/5 | 0.00794 |
| hybrid_ledger | hybrid_ledger_slots | stale | hard-slots-long-w12k-haiku | 10/15 | 15/15 | 0.0421 |
| hybrid_ledger | hybrid_ledger_slots | old_gone (context) | hard-slots-long-w12k-haiku | 0/15 | 0/15 | 1 |
| hybrid_ledger | hybrid_ledger_slots | new_present (context) | hard-slots-long-w12k-haiku | 10/15 | 15/15 | 0.0421 |
