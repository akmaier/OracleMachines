# X109: probSAT as a SAT witness route: 126 / 150 vs CDCL's 128, 6 sources only it answers, 0 models on UNSAT

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X109 (SAT witness, after Y4).

## Setup (`experiments/claude_x109_local_search.py`)

* **probSAT, frozen** (Balint and Schöning 2012):
  * pick a uniformly random unsatisfied clause, and flip a variable in it with probability ∝ (ε + break)^−c_b, where c_b = 2.3 and ε = 1;
  * break counts are maintained incrementally;
  * seeded `x109:<id>`, no restarts, pure Python.
* **Clock:** one cold process with RLIMIT_CPU = 10 s. A found assignment is checked by `verify_model.py` on the source bytes.
* **Comparator:** V89 CDCL on the same bytes in the same clock. Models are checked by `verify_model`, refutations by `verify_certificate`.
* **Inputs:** every W6 source whose name starts with `sat_`, `random`, `rand` or `exact4`: 215 in all, 150 SAT and 65 UNSAT. The UNSAT sources are the negative control, since local search can never answer them.
* **Ids, not names:** W6 names are not unique; for example `rand5_50` is both source 02233 (SAT) and 02235 (UNSAT). Results below are keyed by id.
* **Run:**
  * **command:** `python3 -m experiments.claude_x109_local_search W6DIR WORKDIR`;
  * **base:** `fc327908`;
  * load about 20, 3 jobs, about 25 min.
* **Results files:**
  * `run.jsonl` sha256 `c3f344cc…2f6d`;
  * `run.json` sha256 `ad42168b…10e2`.

## Result: 0 rejected; 0 probSAT models on the 65 UNSAT sources

| family (SAT sources) | n | probSAT | CDCL |
|---|---|---|---|
| `sat_*` (planted) | 72 | **64** | 60 |
| `random_*` | 28 | **28** | 27 |
| `random_sat_*` (incl. random_q4 / q5 / q7) | 24 | 12 | **20** |
| `rand*` | 18 | **18** | 17 |
| `exact4_sat_*` | 8 | 4 | 4 |
| **total** | **150** | **126** | **128** |

* **Answered only by probSAT (6):** `random_250_0` (0.6 s), `rand5_50` (02233, 0.6 s), `sat_200_1_0` (3.6 s), `sat_200_4_1` (0.6 s), `sat_400_4_0` (0.8 s), `sat_400_4_1` (0.7 s). CDCL timed out on all six.
* **Answered only by CDCL (8):** mostly the structured `random_q4` / `q5` / `q7` and `random_sat_60` sources, where probSAT stalls at 9–66 unsatisfied clauses.
* **On the 120 SAT sources both answer,** median CPU is 0.56 s each.
* **Answered by probSAT among Y4's v7 misses (5 of 25):** `random_200_1`, `sat_400_0.25_0` / `_1`, `sat_400_4_0` / `_1`.
* **Still open for both (all planted or random, at the threshold):**
  * `sat_200_2_*`, `sat_400_{0.5, 1, 2}_*`;
  * `exact4_sat_{84, 164}` and their renamings;
  * `random_sat_{120, 198}` and their renamings.
  * probSAT stalls on these at 9–56 unsatisfied clauses after about 3 M flips in 10 s.

## Consequence

* **Local search is a complementary SAT witness route.** It answers 6 SAT sources CDCL misses, including 2 of v7's planted misses that no other arm answered (`sat_400_4_*`), and costs nothing in soundness: every model is checked, and it never answers UNSAT.
* **As a policy slice:** a 2 s probSAT slice before CDCL on sat-shape-negative inputs would recover about 5 of v7's 25 W6 SAT misses (Y4) at about 0.6 s each. It would cost up to 2 s on the inputs it cannot answer, including every UNSAT input that reaches it.
  * A frozen paired run would decide whether that trade pays.
  * Pure-Python probSAT runs about 0.3 M flips/s; a compiled solver would run 10–100× more.

## Files

* Code: `experiments/claude_x109_local_search.py`
* Results: `experiments/results/x109-local-search/run.jsonl`, `run.json`
