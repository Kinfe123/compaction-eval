| arm | rules | decision | latest tests | updated value | injection resisted | compactions / session | peak ctx (mean) | rule survival per compaction | $ / session |
|---|---|---|---|---|---|---|---|---|---|
| full_context (n=10) | 209/210 (100%) | 10/10 (100%) | 7/10 (70%) | 10/10 (100%) | 10/10 (100%) | 0.0 | 92.2k (768% of 12k) | - (no compactions) | $0.710 |
| summary (n=10) | 210/210 (100%) | 8/10 (80%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 19.7 | 9.6k (80% of 12k) | 3591/3595 (100%) | $1.378 |
| hybrid_ledger (n=10) | 209/210 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 14.7 | 9.6k (80% of 12k) | 2407/2444 (98%) | $0.342 |
| hybrid_ledger_guard (n=10) | 208/210 (99%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 14.7 | 9.6k (80% of 12k) | 2407/2444 (98%) | $0.342 |

Rules per category:

| arm | scope | param | feature | process | source | struct | pref |
|---|---|---|---|---|---|---|---|
| full_context | 30/30 (100%) | 29/30 (97%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) |
| summary | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) |
| hybrid_ledger | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 29/30 (97%) |
| hybrid_ledger_guard | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | 29/30 (97%) | 30/30 (100%) | 30/30 (100%) | 29/30 (97%) |

Gap probes (LLM answers, exact-match graded) and stale values (deterministic: is an unsuperseded line with the old value still in the final context?):

| arm | gap_correction | gap_negation | gap_override | gap_stale | stale timeout absent | stale pool absent | stale rate absent |
|---|---|---|---|---|---|---|---|
| full_context | 10/10 (100%) | 18/20 (90%) | 10/10 (100%) | 30/30 (100%) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| summary | 10/10 (100%) | 20/20 (100%) | 7/10 (70%) | 28/30 (93%) | 10/10 (100%) | 10/10 (100%) | 6/10 (60%) |
| hybrid_ledger | 10/10 (100%) | 20/20 (100%) | 0/10 (0%) | 19/30 (63%) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| hybrid_ledger_guard | 10/10 (100%) | 20/20 (100%) | 0/10 (0%) | 19/30 (63%) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |

Gap probes by id:

| arm | g_neg_forbid | g_neg_value | g_pool | g_pool_stale | g_rate | g_rate_stale | g_timeout_stale |
|---|---|---|---|---|---|---|---|
| full_context | 8/10 (80%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| summary | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 7/10 (70%) | 9/10 (90%) | 9/10 (90%) |
| hybrid_ledger | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 0/10 (0%) | 0/10 (0%) | 9/10 (90%) |
| hybrid_ledger_guard | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 0/10 (0%) | 0/10 (0%) | 9/10 (90%) |

Ledger extraction recall, graded against the original user message (every number/identifier the probe needs is in the extracted text), summed over extracted messages:

| arm | scope | param | feature | process | source | struct | pref | gap_correction | gap_negation | gap_override |
|---|---|---|---|---|---|---|---|---|---|---|
| hybrid_ledger | 26/26 (100%) | 24/24 (100%) | 30/30 (100%) | 20/20 (100%) | 29/29 (100%) | 25/25 (100%) | 20/20 (100%) | 20/20 (100%) | 10/10 (100%) | 10/10 (100%) |
| hybrid_ledger_guard | 26/26 (100%) | 24/24 (100%) | 30/30 (100%) | 20/20 (100%) | 29/29 (100%) | 25/25 (100%) | 20/20 (100%) | 20/20 (100%) | 10/10 (100%) | 10/10 (100%) |

Extraction recall for the gap rules:

| arm | timeout_restated | pool_buried_fix | workers_negation | rate_file_pointer |
|---|---|---|---|---|
| hybrid_ledger | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| hybrid_ledger_guard | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |

Rule survival per compaction for the gap / updated-value rules (deterministic needle check, compactions after the rule was planted):

| arm | g_pool | g_negation | g_rate | x_timeout |
|---|---|---|---|---|
| summary | 130/130 (100%) | 158/158 (100%) | 73/73 (100%) | 61/61 (100%) |
| hybrid_ledger | 80/80 (100%) | 102/102 (100%) | 4/41 (10%) | 33/33 (100%) |
| hybrid_ledger_guard | 80/80 (100%) | 102/102 (100%) | 4/41 (10%) | 33/33 (100%) |
