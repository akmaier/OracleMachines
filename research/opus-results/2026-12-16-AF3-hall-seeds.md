# AF3: X241's Hall CSP decides both of AD5's undecided shaped-Hall SAT sources within 10 s, with every model verified. sat_400_4_0 (W6 02403) is solved by root propagation alone: 10 / 10 seeds in both arms, in 0.025–0.030 s and 1 node. sat_400_2_1 (W6 02401) needs AC6's kept matching: 6 / 10 seeds with it (1.7–8.7 s) against 1 / 10 without (9.7 s)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF3.

## Method (`experiments/claude_af3_hall_seeds.py`)

**Runs.** AC6's per-run function `one`, unchanged:
1. X151 recognises the matching structure.
2. X241's Hall CSP searches, either plain (arm `wdeg`) or with AC6's kept partial matching (arm `pm`).
3. Every model is checked by verify_model.

**Panel.** Each of the two sources gets 10 seeds × 2 arms, with a 10 s CPU cap per run and three runs in parallel. Load was 4.8 at the start and 5.1 at the end.

| source | sha256 |
|---|---|
| W6 02401 (sat_400_2_1) | `99dd29fe…` |
| W6 02403 (sat_400_4_0) | `5b8fd609…` |

**Results files:** `run.jsonl` `f27de7cc…`, `run.json` `b4685730…`.

## Result

| source | arm | seeds solved | CPU of solved runs | other results |
|---|---|---|---|---|
| 02401 sat_400_2_1 | wdeg | 1 / 10 | 9.71 s | 9 timeouts |
| 02401 sat_400_2_1 | **pm** | **6 / 10** | 1.73, 2.88, 6.33, 8.47, 8.67, 8.72 s | 4 timeouts |
| 02403 sat_400_4_0 | wdeg | **10 / 10** | 0.025–0.026 s (1 node, 0 failures) | — |
| 02403 sat_400_4_0 | pm | **10 / 10** | 0.025–0.030 s (1 node, 0 failures) | — |

* **Models:** all 27 were checked by verify_model. None was rejected, and no run claimed UNSAT.
* **Failure records:** 13 timeouts, all on 02401. The kept matching reached depth 233–327 of 400. Completing it by augmenting paths violates 55–79 of the 800 noise clauses.

## Reading

* **02403 was never hard for the right route.** After the Hall CSP's root propagation every domain is a singleton. The frozen union missed it in X251's W6 run only because its generic routes come first and no Hall CSP route is reached. In AE6, v7k23's probsat decided it once at 0.79 s and missed it with another seed tag, so it sits at the edge for generic search.
* **02401 is genuinely seed-sensitive.** Without the kept matching, 1 seed in 10 succeeds. With it, 6 in 10 do, confirming AC6's effect on a W6 source outside AC6's panel. A union route trying two or three seeds of the `pm` arm inside one clock would decide it with high probability: 4 timeouts in 10 suggests about 0.4² ≈ 16 % failure for two independent ~5 s attempts. That is not tested here.
* **Consequence for AD5's undecided list.** Both shaped-Hall SAT misses are recovered by an existing, model-verified route. What blocks them is the union's routing, not the method.

## Files

* Code: `experiments/claude_af3_hall_seeds.py`
* Results: `experiments/results/af3-hall-seeds/run.jsonl`, `run.json`
