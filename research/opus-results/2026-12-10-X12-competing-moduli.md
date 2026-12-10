# X12: blind modulus under competing explanations

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X12.

## Inputs (generator seeds 12012 / 12013, frozen in the committed module before the run)

W4's decoys used fresh, disjoint variables. Here the competing explanations either touch the genuine component or are valid modular components themselves.

| family | construction | instances |
|---|---|---|
| shared_indicator | Tseitin mod q (V117; q = 3, d = 5 or q = 5, d = 3; v = 20), plus ngroups + 5 exactly-one groups of each size p ∈ {2, 5, 7} \ {q}. Each group contains **one indicator of a genuine edge group** and p − 1 fresh variables. | q ∈ {3, 5} × {UNSAT, SAT} × {original, renamed} = 8 |
| shared_constraint | The same groups on fresh variables only, each **tied to a genuine indicator** by a binary clause (¬f ∨ x). | 8 |
| two_moduli | Disjoint Tseitin mod 3 (v = 20, d = 5; 50 groups) and mod 5 (v = 12, d = 3; 18 groups) components, in every UNSAT / SAT combination. **Different valid moduli in disjoint components.** | 4 combinations × 2 presentations = 8 |

**Truth.**

* Planted groups keep the truth. Either the shared indicator is true and the fresh variables false, or one fresh variable is true.
* The two_moduli instances are UNSAT iff some component is.
* V89 CDCL with a 30 s cap confirms every SAT instance and 2 UNSAT ones. The other UNSAT instances hit the cap. There are **0 disagreements**.

**Arms** (10 CPU s, safe_trial, V118's fast tuple enumeration as in W4):

* **blind:** W4's policy. Candidate moduli are the prime group sizes, ordered by how many groups have that size.
* **given:** the modulus of the UNSAT component (for SAT controls, the genuine one).

**Replay.** Every refutation is re-derived on the raw clauses: V110.find at the deciding modulus, written as `linear_modq` (V107.to_file), and checked by the standalone verifier with W1's repaired rules (bit right sides, disjoint groups).

**Command:** `python3 -m experiments.claude_x12_competing_moduli` (with the scratchpad venv's Python)

## Result

| family | verdict | n | blind decided | given decided | candidates scanned (blind) | wrong first choice | replays verified | CPU blind / given |
|---|---|---|---|---|---|---|---|---|
| shared_indicator | UNSAT | 4 | 4 | 4 | 14 | **4** | 8 / 8 | 2.82 / 0.22 s |
| shared_indicator | SAT | 4 | 0 (declined) | 0 | 14 | — | — | 1.95 / 0.15 s |
| shared_constraint | UNSAT | 4 | 4 | 4 | 14 | **4** | 8 / 8 | 0.36 / 0.22 s |
| shared_constraint | SAT | 4 | 0 | 0 | 14 | — | — | 0.28 / 0.14 s |
| two_moduli | UNSAT | 6 | 6 | 6 | 8 | **2** | 12 / 12 | 0.53 / 0.37 s |
| two_moduli | SAT | 2 | 0 | 0 | 4 | — | — | 0.15 / 0.04 s |

* **No wrong answers, and every positive replays.** All 14 UNSAT instances are refuted by both arms, and all 28 refutations verify on the raw clauses. All 10 SAT controls are declined by both arms. No route here can claim SAT.
* **Wrong first choices are safe, but they cost time.**
  * With planted distractors, the blind order puts the distractor sizes first: 2 (110 or 70 groups), then 5 / 7, then the genuine q. So the genuine modulus is tried last.
  * Every wrong candidate fails to produce a certificate, and the next one is tried.
  * The cost is up to 17× the given arm (shared_indicator q = 3: 1.3 s against 0.075 s). That is caused by the tuple enumeration at the wrong moduli on the larger shared structure.
* **Shared indicators do not mislead the search.** The planted group containing a genuine indicator is detected as an exactly-one group of size p. Under modulus p the linear system has no contradiction, because the planted groups are satisfiable, so the scan moves on.
* **Competing valid moduli** (two_moduli with mod 3 SAT + mod 5 UNSAT): blind tries q = 3 first (50 groups). The mod-3 component is satisfiable, so no certificate exists there. It then decides at q = 5. This is the only case where a *valid but wrong* modulus is tried first, and it costs 0.09 s.
* **Signed renamings** change nothing: identical decisions and costs within ±10 %.

## Limits

* All sizes are small (v ≤ 20). Distractor scans grow with the planted structure, and the 10 s budget was never close. The share-of-remaining-budget policy would starve the genuine modulus only with many more candidate sizes, and that is not tested.
* The planted groups are satisfiable by construction. A planted *contradictory* modular component at a different modulus would make the instance UNSAT for two reasons; two_moduli with both UNSAT covers this, and blind decided at the more frequent modulus (3).

## Files

* Code: `experiments/claude_x12_competing_moduli.py`
* Result: `experiments/results/x12-competing-moduli/run.json` (candidates, group sizes, tried, decided modulus, replay verdicts)
