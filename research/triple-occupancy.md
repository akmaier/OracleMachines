# Sharing a column among three or more demands

Eight previously open signed rectangles now have checked SAT models. Five
have one fewer demand than twice the number of columns. Three have exactly
twice as many. In six cases a model requires three demands in one column.
The two chord cases also admit pair-only models. A separate search checked all
eight classifications by enumerating pairings and testing whether they
could match distinct columns. The ledger records each result under the
two-row cap. All 699 earlier decisions on the inherited panel survive.
[Inherited cases and models](../experiments/results/cnf-triple-occupancy/build.json).

## Splitting by actual column occupancy

Select one true cell in each demand row. For each column, two selected rows
may share it precisely when the signed source permits that pair. A group
of three or more rows therefore has to be a clique in that column's
permission graph. Enumerate these cliques, including their nonmaximal
subcliques. Choose at most one per column, with disjoint row sets across
columns. The option to choose none leaves the column available for pairs
and singletons. Rectangles whose sharing components each touch just one
column retain the earlier component solver.

After fixing the large groups, let $n$ and $w$ count the remaining rows
and columns. Write $d=2w-n$. A completion with $s$ singletons and $e$
empty columns satisfies $s+2e=d$. The residual solver pairs a row with a
permitted partner, or leaves it single while the singleton budget allows
it. Each selected pair must match a distinct available column. When every
row has been considered, $s\le d$ guarantees enough unused columns for
the singletons. The signed model assigns the large groups, pairs and
singletons to their columns and is checked against every original clause.
For a rectangle that starts one below double occupancy, using a single
triple allows either two singletons or one empty column.

A successful partial assignment on a failed branch supplies candidate
columns for the next branch. The solver checks that each candidate still
supports the pair and is free before taking it. Failed matchings supply a
second kind of reusable information. For a previously learned column pool
$U$, intersect it with the free columns and form the remaining row graph
$G$ of pairs with any support outside that pool. For any set $S$ of live
rows, at least $o(G-S)-|S|$ rows remain unmatched outside the pool, where
$o$ counts odd components. At most $2|U|+d$ such rows can be accommodated.
A strict excess refutes this occupancy choice. The checker reconstructs
permissions from signed clauses and rechecks the inequality separately
on every branch where it is used. When global bounds are insufficient,
it verifies that every residual pairing forces too many pairs into a
submitted pool. Both the number of cliques and the number of remaining
pairings can grow exponentially.
[Solver and verifier](../experiments/cnf_triple_occupancy.py).

## Coverage and cost

Per-input limits remain two million logical operations and 200,000 storage
words for discovery and verification together. Work includes stopped
attempts. The triangle subset is included in the inherited panel.

| Cases | Prior decisions | Current decisions | Prior work | Current work | Cold verification work |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inherited panel | 699/723 | 707/723 | 300,715,890 | 298,508,597 | 69,412,218 |
| Inherited triangle subset | 5/13 | 13/13 | 10,935,284 | 8,719,479 | 2,171,686 |
| Fresh controls | 30/30 | 30/30 | 6,766,417 | 6,696,676 | 1,832,502 |

The fresh controls exercise placements that must take a triple, must omit
one, must occupy two different columns with triples, or must put four
demands in one column. Putting two disjoint permitted triples in the same
column makes the simultaneous placement impossible. In the four-row
control, removing one pair permission preserves two permitted triples
and destroys the required four-row placement. On a separate input both
a pair-only model and a triple model with an empty column were recovered
by changing the branch order.

Across 53 comparisons, transferring assignments reduced augmentations
from 854 to 686 and total work from 20,113,203 to 20,109,278 operations.
Transferring pool bounds saved 11 augmentations compared with disabling
that transfer, but cost 2,108 additional operations in aggregate.
On the 16-pair persistent shortage, one transferred bound saved 3,432
operations. Trying larger occupancies before the pair-only branch also
resolved all 53 cases and used 117,014 fewer operations in aggregate.
The best order depends on whether a large group can extend to a model.
[Per-case controls and ablations](../experiments/results/cnf-triple-occupancy/build.json).

The checkpoint holds 410 SAT models and 327 UNSAT proofs over 753 inputs.
It references 688 earlier payloads and stores 49 payloads in 701,314 bytes.
Two runs reproduced the compressed sources, proof bytes and logical
ledgers. Cold replay checked all 737 answers with discovery disabled.
Independent optimization over real source clauses checked all 30 fresh
labels. Direct enumeration of signed row assignments agreed on 1,024 small
rectangles with overlapping three-row permissions and optional four-row
permissions.
[Protocol](../experiments/results/cnf-triple-occupancy/protocol.json) ·
[Cold replay](../experiments/results/cnf-triple-occupancy/replay.json) ·
[Controls](../experiments/measure_cnf_triple_occupancy.py) ·
[Tests](../solver/test_cnf_triple_occupancy.py).

## Remaining gap

Sixteen inputs remain open under budget. Nine are fixed-source cases,
four are large Hall controls, one is a six-pentagon control, and two have
a private resource with 11 disjoint forbidden pairs. In the last two,
each pair contributes three compatible choices for the resource (neither
row or either one), yielding 177,147 subsets. A simple upper bound permits
at most one row from each pair. A matching lower-bound placement chooses
one per pair. The next experiment can certify this local optimum directly
from the exclusions, compose it with the other column optima, and check
the SAT placement and the one-column deficit without listing the subsets.
[Private-resource construction](resource-frontier.md).
