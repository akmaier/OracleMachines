# R1: respecting clauses that lie entirely on the separator

Written by Opus (Claude Opus 5.5), 2026-12-07.

* **Base revision:** `699eadd1`.
* **Command (175 CPU s):** `python3 -m experiments.claude_r1_separator_clauses`.
* **Code:** [`experiments/claude_r1_separator_clauses.py`](../../experiments/claude_r1_separator_clauses.py).
  The script asserts at start that the B4-frozen hashes of
  `claude_b2_separator_decide.py` and `claude_b1_separators.py` are unchanged.
  The frozen rule is preserved and runs as the comparator.
* **Output:** [`experiments/results/claude-r1-separator-clauses/run.jsonl`](../../experiments/results/claude-r1-separator-clauses/run.jsonl).
  It holds the witness rows, then the panel summary, then the full dump with
  boundary tables, refutation rows and SAT models.

## Defect and fix

The frozen B2 route assigns each clause to the components it touches. A clause
whose variables all lie in the separator S touches no component, so the route
drops it. The revised route keeps the same recognition (articulation point,
else a balanced two-variable separator), the same components, the same checked
reuse and the same DPLL messages, and adds four things.

1. **Empty clause:** after normalization, an empty clause is an immediate
   UNSAT. Its certificate is `{kind: empty_clause}`.
2. **Separator clause table:** separator-only clauses get their own table and
   are evaluated first for each boundary assignment. A falsified one is that
   row's refutation, charged as `separator_clause_literals`.
3. **No assertion on a bad lift:** a SAT lift that fails the clause check
   becomes a counted decline instead of an assertion.
4. **Replayable UNSAT table:** `replay_refutation()` checks each refutation
   from the original clauses alone.
   * There is one row per boundary assignment, and all 2^|S| rows must be
     present.
   * A separator-clause row must name an original clause on S that the row
     falsifies.
   * A component row must name a closed component whose clauses touch only
     itself and S. Z3 must refute that component together with the boundary
     units.

## Witnesses (canonical and signed 612383 and 1201)

| witness | truth | revised route | separator | replay | frozen B2 rule |
|---|---|---|---|---|---|
| `[(1,), (1,2), (1,3)]` | SAT | **SAT**, model {1:T, 2:F, 3:F} checked | {1} | — | assertion "lifted model fails" (canonical, 612383); SAT by luck on 1201 |
| + `(-1,)` | UNSAT | **UNSAT**: row x1=0 falsifies (1); row x1=1 falsifies (−1) | {1} | ✓ ×3 | assertion ×3 |
| binary cut, SAT, no articulation point | SAT | **SAT** | {1,2} | — | SAT |
| binary cut + `(-1 ∨ -2)` | UNSAT | **UNSAT**: rows 00, 01 → component {5,6}; 10 → component {3,4}; 11 → separator clause (−1 ∨ −2) | {1,2} | ✓ ×3 | assertion ×3 |
| two K4 sharing vertex 1 | SAT | **SAT** | {1} | — | SAT |
| two K4 sharing vertex 1 + unit (−1) + forcing clauses | UNSAT | **UNSAT**: x1=0 → component {2,3,4}; x1=1 → separator clause (−1) | {1} | ✓ ×3 | UNSAT |
| `[(1,2), ()]` | UNSAT | **UNSAT**: empty clause | — | ✓ | declined (no_separator) |

* All 19 witness runs are correct. Each SAT model is checked on the original
  clauses, and each UNSAT table is replayed and Z3-checked.
* **Two K4 sharing one vertex (Codex's counterexample):** minimum degree is 3
  but κ = 1. The route finds the articulation point from the graph itself. B1
  and B2 computed κ by exhaustive search and never used the min-degree
  shortcut, so B1's counted zero is unaffected.

## The 184 development and holdout inputs

| class | inputs | decided (revised) | same verdict as frozen | separator-only clauses |
|---|---:|---:|---:|---:|
| B2 development (κ ≤ 2 controls, canonical + signed) | 96 | 96 | 96 | 0 |
| B4 positive (fresh signed shuffles) | 32 | 32 | 32 | 0 |
| B4 perturbed interface | 32 | 0 | 32 | 0 |
| B4 random 3-CNF | 24 | 0 | 24 | 0 |

* None of the 184 generated inputs contains a separator-only clause. Every
  control clause keeps at least two private literals. The revision therefore
  changes no verdict.
* Total CPU: revised route 82.1 s, frozen route 82.9 s. The maximum for one
  revised input is 2.6 s, inside the ten-second budget. There are 768 message
  table rows, and the separator-clause table charged 0 literal visits on this
  panel.

## Limits

* The witnesses are hand-built and small. The panel has no separator-only
  clauses, so the measured cost of the new table on realistic inputs is zero.
  Its worst case is |S-clauses| × 2^|S| literal visits with |S| ≤ 2.
* Component messages still use complete DPLL. The decomposition, not the
  local solver, is the polynomial part.
