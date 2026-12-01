# Binding repeated columns under the SAT work limit

The solver now checks both archived formulas with fifteen disjoint four-cycles.
They have 67 demands and capacities of 67 and 66. The same index also closes
all four archived Hall cases with 32 candidate pairs. Each result includes
discovery and verification against the signed source within two million
logical operations and 200,000 storage words. [Previous four-cycle profiles](bridge-messages.md).

| Archived input | Discovery | Source check | Total work | Peak words |
| --- | ---: | ---: | ---: | ---: |
| Fifteen four-cycles, at threshold | 1,184,460 | 373,059 | 1,557,519 | 81,002 |
| Fifteen four-cycles, one column short | 1,152,529 | 767,358 | 1,919,887 | 62,286 |
| 32 pairs, zero slack, at threshold | 1,194,312 | 379,893 | 1,574,205 | 81,947 |
| 32 pairs, zero slack, deficit | 1,182,979 | 553,877 | 1,736,856 | 59,695 |
| 32 pairs, two slack columns, at threshold | 1,265,413 | 402,119 | 1,667,532 | 86,573 |
| 32 pairs, two slack columns, deficit | 1,253,139 | 596,177 | 1,849,316 | 62,989 |

The previous four-cycle model and refutation took 2,851,195 and 2,479,939
operations when allowed to finish. The new method saves work on both sides
of the decision. For the refutation, the independent shortage check still
costs exactly 767,358 operations. [Per-source ledger](../experiments/results/cnf-triangular-exclusions/build.json).

## Recovering the columns from signed clauses

Wide demand clauses name the candidate literals of each row. Each demand
variable occurs in just one cell. A binary exclusion connects two cells that
must belong to the same recovered column. Store the identity of each cell's
current component directly. When an exclusion joins two different components,
move the smaller membership list into the larger one. Every moved cell at
least doubles its component size. Repeated edges in the same component
need no walk to find a representative. Accept a column only when it contains
one cell per demand. If all but one columns span the rows, the remaining cells
can identify the last column even when its exclusions are disconnected.

For each exclusion store a single bit in the cell with the later row number.
That bit identifies the earlier row. The validated column membership identifies
the earlier cell uniquely. Duplicate clauses, including clauses that become
binary after removing repeated literals, set the same bit. The triangular
masks therefore reconstruct the complete exclusion graph of a column. For a
dense row the transpose needs to visit only missing edges, and for a sparse
row it visits only present edges. In a separate check on 1,200 seeded small
signed rectangles with varied exclusion densities and duplicate literals,
the index accepted 555 layouts. All 555 reconstructed every source exclusion
exactly. It declined the other 645.

Two columns with identical ordered triangles have exactly the same exclusion
graph **in the same demand coordinates**. They share its reconstruction and
list of rows that can share a place. They remain distinct resources with
their original signed literals and their full multiplicity. On the two
four-cycle cases only four distinct graphs are needed for 33 and 32 columns.
Only three are needed for the 34 or 36 columns in each 32-pair case.
Across all 168 inputs that used the index, 5,280 columns needed 1,206
distinct graphs, counting reuse only within each input. Disabling reuse
produced the same decisions. On the 163 completed indexed cases reuse
saved 1,634,447 operations in total, with 148 cases cheaper and 15 costlier.
The portfolio selects this representation when 64 logical operations per raw
clause would exhaust its work budget. [Implementation](../experiments/cnf_triangular_exclusions.py).

## When the permitted resource sets are nested

If a row can share only with the same partner wherever sharing is possible,
one matched pair saves one column. Let the resource domain of each pair be
the set of columns where its two rows may share. At most one pair can use
any column. Suppose the distinct domains form an inclusion chain. Visit them
from smallest to largest, counting repeated pairs of the same domain together.
For a prefix ending at domain $D$, let $p_D$ count all its pairs. At least
$p_D-|D|$ of those pairs must go unmatched. The largest positive prefix
shortage is attained by greedy matching. On each new domain the unused earlier
resources and the newly available resources are all interchangeable for that
class. The unmatched count after processing a class is the maximum of the
previous shortage, zero, and this prefix shortage.

For a deficit the solver submits a cover consisting of the columns in a
maximally short prefix and the pairs outside it. Every admissible pair-column
edge meets the cover. For a model the solver expands the matching into actual
columns and assigns the singleton demands. Incomparable domains go to the
existing matching routine. The tests compare the matching and the minimum
cover with exhaustive assignments on every three-pair, three-resource
domain system. [Regression tests](../solver/test_cnf_triangular_exclusions.py).

## Checking a signed assignment

The dense SAT route returns a consistent list of true signed literals. A
non-tautological clause needs one member of that list. Any completion of the
remaining variables satisfies the formula. This permits checking the first
satisfying literal without tracking every occurrence of an assigned variable.
The checker validates the raw literal syntax, rejects contradictory assignments
and verifies any clause relying on a tautology. Refutations use the existing
independent capacity checkers. As a separate audit, each of the 29 new-format
assignments was completed and passed through the previous full-model checker.
The signed checks take 10,284,827 operations in total, versus 18,094,416 for
the full-model checks. [Cold replay](../experiments/results/cnf-triangular-exclusions/replay.json).

## Coverage and remaining work

| Fresh signed controls | Previous portfolio | Current portfolio |
| --- | ---: | ---: |
| Repeated four-cycles | 2/9 | 7/9 |
| Four-cycles and one excluded pair | 3/9 | 8/9 |
| Nested pair domains | 1/9 | 8/9 |
| Incomparable pair domains | 1/9 | 8/9 |
| **Total** | **7/36** | **31/36** |

Each topology has three scales and a threshold, a shortage and a single
exclusion deletion. Deleting an edge from a four-cycle preserves its
two-place optimum. Deleting the exclusion from a two-vertex component
adds a place. The independent label checks enumerate placements in private
components or find a matching from the actual signed clauses. The full panel
has **1,249 checked answers among 1,263 inputs**, comprising 714 models and 535
refutations. Of the 1,212 previously decided inputs, 1,207 reuse the same
payload. The checkpoint stores 42 additional or replaced payloads in 1,931,429
bytes. On the 1,212 earlier decisions the portfolio saves 27,849,165
operations in aggregate. The median change is zero and none costs more.
Two builds reproduce the signed controls, proofs and logical ledgers.
[Benchmark](../experiments/measure_cnf_triangular_exclusions.py) ·
[Checkpoint](../experiments/results/cnf-triangular-exclusions/checkpoint.json).

The five fresh stops are all shortages at the largest scale. At a separate
four-million-operation limit, the nested and incomparable pair shortages
take 2,053,966 and 2,078,777 operations. Their proofs require 39,869 demand
and exclusion clauses out of more than 86,000. The largest pure four-cycle
shortage costs 2,285,892 operations and its proof uses 81,857 of 82,539 clauses.
Selecting a small source subset offers much less scope for that case.

The nine historical sparse stops present a different opportunity. Running
the repository's earlier choice-variable separator solver directly on the
signed inputs checks six of the nine answers. Its largest separator on those
six has four variables. Boolean separator tables check all nine. On the three
that choice-variable selection declines, the Boolean separators have widths
four, three and three. These are separate runs under the older state limits.
The next coverage experiment should select between the two representations
from the clauses and charge ordering, table construction, storage and
independent verification against the current shared limits.
[Separate diagnostic on the nine inputs](../experiments/results/cnf-triangular-exclusions/separators.json).
