# Cache-aware replay of the Complexity Trap trajectories

Data: JetBrains-Research/the-complexity-trap (HF), SWE-agent + Gemini 2.5 Flash on SWE-bench Verified, 500 tasks per strategy.
Download the `.traj` files yourself; nothing from the dataset is committed here.

- `observed.py <runs dir>`: totals from the logged per-call token stats (all 500 runs per strategy)
- `replay.py <raw-agent run dir>`: re-renders each raw-agent run under a masking rule with the agent's actions held fixed, then reprices it

## Observed (real runs, all 500 tasks)

| strategy | input/task | uncached/task | cache hit | cost/task (Gemini) |
|---|---|---|---|---|
| raw agent | 2310k | 42k | 98.2% | $0.415 |
| rolling masking M=10 | 518k | 240k | 53.7% | $0.177 |
| LLM summary N=21 M=10 | 991k | 93k | 90.6% | $0.242 |

Repriced as uncached-token units, U*w + C*c (input only, summarizer calls not counted separately):
- Gemini 2.5 Flash (c=0.25, w=1): raw 609k, masking 310k (0.51x), summary 318k (0.52x)
- Anthropic-style (c=0.1, w=1.25 write premium): raw 279k, masking 328k (1.17x), summary 206k (0.74x)

## Fixed-action replay (368 of 500 raw runs with complete per-turn stats; skews shorter)

Input cost relative to raw:

| rule | Gemini c=0.25 | Anthropic-style c=0.1 |
|---|---|---|
| rolling mask M=10 | 0.69x | 1.63x |
| batched mask M=10 B=10 | 0.42x | 0.59x |
| batched mask M=10 B=20 | 0.47x | 0.59x |

Approximations: observation tokens are split from the logged per-turn token delta by character ratio, ideal prefix caching, no TTL expiry.

## Why this is not a result

2611.22238 ("Context Has a Price") ran this properly: 20k+ live runs, preregistered, token-exact replays.
Fixed-action replay overstates savings. Live, the agent re-reads what was masked and runs longer
(23-28 extra steps in SWE-agent), and batched masking ends up +24% vs no masking at c=0.1 (break-even c ~ 0.21).
Our replay reproduces the direction of their direct effect, not their bottom line. Do not cite the 0.59x as a saving.
