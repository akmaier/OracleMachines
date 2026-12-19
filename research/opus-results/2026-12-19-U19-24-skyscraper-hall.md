# U19-24 — T19-08's Skyscraper decoding plus the Hall rule and root probing decides 22 / 24 Skyscraper sources within 10 s (T19-08: 10) and all 24 within 600 s; every UNSAT member is refuted at the root

Task (todo.md U19-24): does T19-08's Skyscraper decoding, with a propagation-based solver (visibility bounds, AT1-style search), decide AS8's n = 6–8 members within 10 s? Deliverables: verdicts and CPU per member, checked SAT models, and UNSAT verdicts against truth.

**Answer: yes for n = 6–8, except the n = 8, k = 1 SAT member** (75.6 s). That holds for AQ4's n = 6 members too, and for R19-08's n = 9 members except n = 9, k = 0 SAT (13.4 s).

## Method (`experiments/claude_u19_24_skyscraper_hall.py`)

T19-08's exact decoding of the Latin groups and its DPLL run over v16's watched-literal State, which propagates on all clauses and so carries the visibility auxiliaries. Two additions, as in U19-14:

- **Hall rule.** T19-10's family recovery on the decoded groups (3 families, 3n blocks of n × n), then Régin's all-different filtering per block. Pruned literals are added as negative units, alternating with unit propagation to a fixpoint.
- **Root probing.** Every open group literal is tried with unit propagation and the Hall rule; a failing literal is added negated. This repeats until no literal fails.

Both remove only literals that are in no solution, so verdicts stay exact. Visibility "bounds" are not decoded explicitly; unit propagation over the encoding's auxiliary clauses supplies them. Each source ran with a 10 s slice, and with a 600 s slice where 10 s missed. SAT models are written and checked by `verify_model`.

## Results (load about 11)

| n | k | SAT member: T19-08 → **U19-24** | UNSAT member: T19-08 → **U19-24** |
|---|---|---|---|
| 4, 5 | 0, 1 | SAT → SAT, ≤ 0.25 s | UNSAT → UNSAT, ≤ 0.12 s |
| 6 | 0 | SAT 8.1 s → **SAT 0.79 s** | UNSAT → UNSAT 0.11 s |
| 6 | 1 | timeout → **SAT 0.75 s** | timeout → **UNSAT 0.33 s** |
| 7 | 0 | timeout → **SAT 2.23 s** | timeout → **UNSAT 0.21 s** |
| 7 | 1 | timeout → **SAT 1.20 s** | timeout → **UNSAT 0.36 s** |
| 8 | 0 | timeout → **SAT 6.65 s** (1,441 nodes) | timeout → **UNSAT 0.63 s** |
| 8 | 1 | timeout → timeout at 10 s; **SAT 75.6 s** at 600 s (33,533 nodes) | timeout → **UNSAT 0.32 s** |
| 9 | 0 | timeout → timeout at 10 s; **SAT 13.4 s** at 600 s | timeout → **UNSAT 1.69 s** |
| 9 | 1 | timeout → **SAT 8.26 s** | timeout → **UNSAT 0.41 s** |

| | T19-08 | U19-24 |
|---|---|---|
| decided within 10 s | 10 / 24 | **22 / 24** |
| decided within 600 s | — | **24 / 24** |
| wrong | 0 | 0 |
| SAT models | checked | all 12 accepted by `verify_model` |

**Every UNSAT member is refuted at the root, with 0 search nodes,** in at most 1.7 s. The changed clue is detected by probing under the Hall fixpoint. The remaining cost is on the SAT side: search with a smallest-group rule takes 1,441–33,533 nodes at n = 8 and 9. A better branching rule (for example, branching on visibility-critical cells) is the obvious next step for those two members.

Results are in `experiments/results/u19-24-skyscraper-hall/run.json`.
