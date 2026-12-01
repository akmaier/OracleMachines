# Narrow separators close the nine historical sparse gaps

The previous portfolio exhausted its work budget on nine sparse signed formulas.
Replacing a piece of a formula by its table of feasible boundary assignments
closes all nine under the same two million logical operations and 200,000
storage words, including verification against the source. Six answers are SAT
and three are UNSAT. The nine decisions together take 615,529 operations.
[Previous diagnostic](triangular-exclusions.md) · [Per-input measurements](../experiments/results/cnf-metered-separators/build.json).

| Archived signed input | Representation | Answer | Discovery | Verification | Peak words |
| --- | --- | --- | ---: | ---: | ---: |
| 32 blocked path | Choice | UNSAT | 18,147 | 40,996 | 8,911 |
| 32 cycle | Choice | SAT | 31,545 | 1,246 | 10,317 |
| 32 two triangles | Choice | SAT | 24,289 | 1,268 | 10,128 |
| 32 complete four-vertex graph with tail | Choice | UNSAT | 25,719 | 51,608 | 10,286 |
| 32 complete five-vertex graph with tail | Choice | UNSAT | 39,593 | 67,072 | 12,415 |
| 32 ternary edit | Boolean | SAT | 69,509 | 1,264 | 17,155 |
| 32 mixed domains | Choice | SAT | 72,159 | 1,973 | 17,725 |
| 72 Boolean window | Boolean | SAT | 82,609 | 1,435 | 23,624 |
| 72 Boolean positive edit | Boolean | SAT | 83,659 | 1,438 | 23,862 |

## Where reuse is possible

On a choice input, each wide clause has its own variables and demands at least
one true literal. The remaining clauses exclude pairs of those literals.
Choosing one representative per demand is exact. Given a model, retain one
true representative in each demand and set all others false in demand-literal
coordinates. This preserves the demands and can only remove pair conflicts.
For other sources the procedure can eliminate Boolean variables directly.
The source determines which representations are available.

Eliminate a minimum-degree vertex, adding edges between its remaining
neighbors. Its table tells the next vertex which assignments on those neighbors
can extend to a solution of the eliminated subproblem. The table stores one
witness per feasible assignment for reconstructing a model. Local constraints
use positions in the bag and digits in the corresponding domains. Two bags
can reuse a transition if their domain sizes, forbidden tuples, child boundary
positions and complete child feasibility tables agree. A child message with a
different feasible tuple can affect its parent even when its size is identical.
The cache lives for one formula. On the nine archived gaps it builds 261 tables
and reuses 141, saving 20,634 operations in aggregate relative to rebuilding
every table. The mixed-domain formula has zero hits. With the same narrow-bag limit,
forcing the Boolean representation leaves three of the six choice cases
open. Across all 130 inputs that construct separator tables, reusing 1,334
tables saves 150,744 operations. Reuse costs more on 62 of those inputs
and saves work on 68.

The sparse route screens at most 512 raw clauses of arity at most eight and
requires at most four normalized clauses per active variable. It declines an
order once a bag exceeds 256 full assignments. When the Boolean order is too
wide, a subset consisting of the disjoint demands and their recognized
exclusions can still establish a result. An empty table refutes that subset
and therefore the full source. A model of the subset must also cover the
omitted clauses. The implementation tries unowned pure literals and checks
the resulting assignment against the original input. The preceding portfolio
handles declined attempts with their work already charged. These bounds make
the experiment finite. Bag size can grow exponentially with separator width.
[Solver and checker](../experiments/cnf_metered_separators.py).

## Transfer to signed relabelings and edits

| New signed controls | Previous portfolio | With sparse separators |
| --- | ---: | ---: |
| Nine renamed inputs, development seed | 1/9 | 9/9 |
| The same nine, one clause edited | 1/9 | 9/9 |
| Nine renamed inputs, held-out seed | 1/9 | 9/9 |
| Held-out inputs, one clause edited | 1/9 | 9/9 |
| Three-color conflicts and edits | 2/9 | 9/9 |
| Implication chains and edits | 9/9 | 9/9 |
| **Total** | **15/54** | **54/54** |

The relabelings permute variable identities, signs, literals and clauses.
Deleting one clause preserves a known SAT answer. Adding one unit preserves a
known refutation. Two development edits exposed a limitation of the exact
choice layout. Deleting a demand left orphan literals, while adding a unit
blocked recognition of a five-vertex conflict. The subset route closes both.
The second transformation seed was tested after fixing the solver. Across the
18 transformed edits and 12 graph edits, 29 change the normalized clause set.
One held-out Boolean window edit removes a duplicate occurrence, leaving the
same normalized formula.

The other controls exercise actual answer changes at 20, 32 and 48 vertices.
A four-vertex clique needs four colors. Removing just one color exclusion on a
clique edge permits equal colors at its endpoints, and the path tail can still
be colored. Removing an exclusion on the tail leaves the clique impossible.
A chain of equal Boolean variables has conflicting endpoint pins. Removing a
forward implication permits the transition required by the pins. Removing
the converse leaves the contradiction in place.

SAT evidence is a signed assignment checked against raw clauses. UNSAT evidence
records the variable order, representation and index of the first empty table.
A cold checker reconstructs the constraints and recomputes every feasibility
table up to that index using the archived scalar evaluator. It receives no
cached transitions or witness tables. Z3 independently checks the nine newly
closed archive cases and all 54 fresh inputs from their signed clauses.
[Cold replay](../experiments/results/cnf-metered-separators/replay.json) ·
[Regression tests](../solver/test_cnf_metered_separators.py) ·
[Reproduction protocol](../experiments/results/cnf-metered-separators/protocol.json).

To reproduce from the repository root with Python and the Z3 Python bindings,
run `python3 -m experiments.measure_cnf_metered_separators /tmp/separator-check`
with a new output directory. The command generates the signed controls and
runs construction and cold verification in separate processes. The saved
replay records the Z3 version used for the independent checks.

## Remaining coverage

The expanded panel has **1,312 checked answers on 1,317 inputs**, comprising
750 models and 562 refutations. The nine old misses previously consumed
17,996,778 operations. Screening and rerouting the 1,249 previously decided
inputs adds 571,249 operations in aggregate, with a median change of zero.
Across the full original panel the new route saves 16,810,000 operations.
Two builds reproduced the generated controls, the 130 new or replaced proof
payloads, and both logical ledgers. The other 1,182 certificates come from
the preceding checkpoint.

All five
remaining stops are dense shortages whose existing certificates exceed the
shared work limit during verification. The nearest targets are the two
34-pair Hall deficits. Their previous discovery-plus-check totals were
2,053,966 and 2,078,777 operations. Their certificates require 39,869 clauses
out of more than 86,000. The existing checker streams every raw clause against
the proof's outstanding obligations. The next experiment can retain the
source positions of required clauses during discovery and check those positions
directly. Charge acquiring and storing the positions, validating the input and
checking the signed clauses. Test stale positions by deleting a required
exclusion. The largest pure four-cycle shortage uses 81,857 of 82,539 clauses
and offers less scope for that saving. [Dense cost profiles](triangular-exclusions.md) ·
[Checkpoint](../experiments/results/cnf-metered-separators/checkpoint.json).
