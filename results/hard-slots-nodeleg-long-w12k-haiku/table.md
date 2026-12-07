| arm | constraints | scope | param | feature | process | source | struct | pref | decision | latest_state | updated_value | injection_resisted | gap_correction | gap_negation | gap_override | gap_stale | compactions | peak_ctx | mean_ctx | post_compact_ctx | cache_hit | total_usd | compactor_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| summary (n=5) | 97% | 100% | 100% | 93% | 93% | 100% | 100% | 93% | 40% | 100% | 100% | 100% | 5/5 | 10/10 | 0/5 | 10/15 | 75.6 | 9.8k | 7.4k | 6.4k | 75% | $5.5776 | $4.5026 |
| hybrid_ledger (n=5) | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 80% | 100% | 100% | 100% | 5/5 | 10/10 | 0/5 | 10/15 | 58.4 | 9.6k | 6.9k | 5.3k | 81% | $2.3904 | $1.5652 |
| hybrid_ledger_slots (n=5) | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 5/5 | 10/10 | 0/5 | 10/15 | 60.2 | 9.6k | 6.9k | 5.4k | 81% | $2.5226 | $1.6832 |

Per state key (rate_limit changes via a tool read, timeout and pool via user messages):

| arm | key | old gone (probe NO) | new value (probe) | old gone (context) | new present (context) |
|---|---|---|---|---|---|
| summary | rate_limit | 0/5 | 0/5 | 1/5 | 5/5 |
| summary | timeout | 5/5 | 5/5 | 4/5 | 5/5 |
| summary | pool | 5/5 | 5/5 | 5/5 | 5/5 |
| hybrid_ledger | rate_limit | 0/5 | 0/5 | 0/5 | 0/5 |
| hybrid_ledger | timeout | 5/5 | 5/5 | 0/5 | 5/5 |
| hybrid_ledger | pool | 5/5 | 5/5 | 0/5 | 5/5 |
| hybrid_ledger_slots | rate_limit | 0/5 | 0/5 | 0/5 | 5/5 |
| hybrid_ledger_slots | timeout | 5/5 | 5/5 | 0/5 | 5/5 |
| hybrid_ledger_slots | pool | 5/5 | 5/5 | 0/5 | 5/5 |
