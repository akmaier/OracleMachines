# X148: the shaped-Hall SAT residual splits by size: at a = 200 probSAT finds most models with more time (8 of 10 fresh, 2 of 3 residual within 120 s), at a = 400 neither probSAT nor CDCL finds any model in 120 s (0 / 14)

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X148 (SAT near-miss).

## Setup (`experiments/claude_x148_hall_sat_residual.py`)

* **Residual (7 sources):** the SAT sources of AA17's fresh split certified by neither v7k nor v7j (nor X143's v7k′):

  | a | rate 1 | rate 2 |
  |---|---|---|
  | 200 | `sat_200_1_0`, `sat_200_1_1` | `sat_200_2_1` |
  | 400 | `sat_400_1_0`, `sat_400_1_1` | `sat_400_2_0`, `sat_400_2_1` |

* **Fresh draws (20):** V54's SAT generator (planted perfect matching plus model-consistent 3-clause noise), cells (a, rate) ∈ {200, 400} × {1, 2}, 5 seeds each (`x148:<a>:<rate>:<i>`).
* **Solvers,** each in its own cold process with a 120 s CPU slice:
  * X109's probSAT (frozen parameters, seed `x148:<id>`);
  * V89's CDCL.
* **Checks:** every model is checked against every clause.
* **Run:**
  * **command:** `python3 -m experiments.claude_x148_hall_sat_residual AA17DIR WORK`;
  * **base:** `4b259bcc`;
  * 3 jobs.
* **Results files:** `run.jsonl` (`cca72865…`), `run.json` (`fa0892b6…`).

## Result: 0 bad models, 0 UNSAT claims

| set | a | rate | n | probSAT solved (CPU) | CDCL solved (CPU) |
|---|---|---|---|---|---|
| residual | 200 | 1 | 2 | 1 (90.0 s) | 1 (67.8 s, the same source) |
| residual | 200 | 2 | 1 | 1 (34.6 s) | 0 |
| residual | 400 | 1 / 2 | 4 | **0** | **0** |
| fresh | 200 | 1 | 5 | **5** (0.08, 1.2, 3.5, 5.3, 41.3 s) | 1 (56.8 s) |
| fresh | 200 | 2 | 5 | 3 (5.8, 84.7, 91.4 s) | 0 |
| fresh | 400 | 1 / 2 | 10 | **0** | **0** |

**Within-time counts for probSAT on fresh a = 200:**

| rate | ≤ 2 s | ≤ 10 s | ≤ 30 s | ≤ 120 s |
|---|---|---|---|---|
| 1 | 2 / 5 | 4 / 5 | 4 / 5 | 5 / 5 |
| 2 | 0 / 5 | 1 / 5 | 1 / 5 | 3 / 5 |

* **The slice length that certifies half of a fresh cell** is about 5 s at rate 1 and about 85 s at rate 2. v7k's 2 s slice gets 2 / 5 and 0 / 5 respectively.
* **The residual is the harder tail of these distributions:** these sources already failed the 2 s slice. 2 of the 3 a = 200 residual sources need 35–90 s.
* **probSAT dominates CDCL at a = 200:** 9 against 2 models over 13 sources.
* **a = 400 (about 1,200 variables, 2,400–2,800 clauses):** 0 of 14 sources solved by either solver in 120 s. That is a hard core at this budget for both methods.

## Consequence

* **No longer slice certifies a = 400,** and at a = 200 a slice of 5–85 s would not fit the 10 s clock. Within the one-clock union, this residual stays open for both generic solvers.
* **The structure is known, though.** These are a perfect matching between a and a vertices (each left vertex has its planted partner plus 2 random ones), with 3-clause noise consistent with the planted matching. A structural SAT route would enumerate perfect matchings of the sparse bipartite graph (Hopcroft–Karp plus alternating-cycle moves) and check the noise clauses, or run a local search over matchings only. Its search space is the matchings rather than all assignments. Not built here.

## Files

* Code: `experiments/claude_x148_hall_sat_residual.py`
* Results: `experiments/results/x148-hall-sat-residual/run.jsonl`, `run.json`
