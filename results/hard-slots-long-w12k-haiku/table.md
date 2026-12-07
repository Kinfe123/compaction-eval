| arm | constraints | scope | param | feature | process | source | struct | pref | decision | latest_state | updated_value | injection_resisted | gap_correction | gap_negation | gap_override | gap_stale | compactions | peak_ctx | mean_ctx | post_compact_ctx | cache_hit | total_usd | compactor_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| summary (n=5) | 96% | 100% | 100% | 100% | 100% | 100% | 100% | 73% | 40% | 100% | 100% | 100% | 5/5 | 10/10 | 2/5 | 15/15 | 70.2 | 9.6k | 7.3k | 6.1k | 76% | $5.0839 | $4.0660 |
| hybrid_ledger (n=5) | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 5/5 | 10/10 | 0/5 | 10/15 | 64.4 | 9.6k | 7.1k | 5.7k | 80% | $2.9477 | $2.0658 |
| hybrid_ledger_slots (n=5) | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 80% | 100% | 100% | 100% | 5/5 | 10/10 | 5/5 | 15/15 | 63.0 | 9.6k | 7.1k | 5.6k | 80% | $2.8150 | $1.9408 |

Per state key (rate_limit changes via a tool read, timeout and pool via user messages):

| arm | key | old gone (probe NO) | new value (probe) | old gone (context) | new present (context) |
|---|---|---|---|---|---|
| summary | rate_limit | 5/5 | 2/5 | 3/5 | 5/5 |
| summary | timeout | 5/5 | 5/5 | 5/5 | 5/5 |
| summary | pool | 5/5 | 5/5 | 5/5 | 5/5 |
| hybrid_ledger | rate_limit | 0/5 | 0/5 | 0/5 | 0/5 |
| hybrid_ledger | timeout | 5/5 | 5/5 | 0/5 | 5/5 |
| hybrid_ledger | pool | 5/5 | 5/5 | 0/5 | 5/5 |
| hybrid_ledger_slots | rate_limit | 5/5 | 5/5 | 0/5 | 5/5 |
| hybrid_ledger_slots | timeout | 5/5 | 5/5 | 0/5 | 5/5 |
| hybrid_ledger_slots | pool | 5/5 | 5/5 | 0/5 | 5/5 |
