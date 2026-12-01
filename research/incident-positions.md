# Source positions for dense SAT certificates

All **1,317 inputs in the preceding panel** now have source-checked answers
within two million logical operations and 200,000 storage words per input.
The five newly closed cases are UNSAT. Two have 34 demand pairs competing for
columns. The other three contain large collections of four-cycles.
[Previous gaps](metered-separators.md) · [Per-input results](../experiments/results/cnf-incident-positions/build.json).

| Previously open input | Discovery and proof construction | Independent source check | Total work | Peak words |
| --- | ---: | ---: | ---: | ---: |
| 34 pairs, nested resource sets | 1,254,453 | 655,310 | 1,909,763 | 171,055 |
| 34 pairs, incomparable resource sets | 1,252,225 | 656,398 | 1,908,623 | 171,395 |
| Sixteen four-cycles, shortage | 1,131,616 | 840,078 | 1,971,694 | 164,584 |
| Sixteen four-cycles, one edge deleted | 1,131,582 | 840,074 | 1,971,656 | 164,583 |
| Mixed four-cycles and an excluded pair, shortage | 1,040,546 | 765,628 | 1,806,174 | 152,526 |

## Which source positions to read

The dense route builds a list of raw binary-clause positions for each signed
demand literal. A cell with one exclusion in every other demand can identify a
column. Reading its occurrences gives one candidate cell per demand. When
only one column remains, each demand supplies its last unassigned cell.
The method charges building both incidence lists for every binary exclusion,
resolving the selected positions, recovering the columns, constructing the
proof and checking it. Packed position arrays account for most of the extra
storage. The portfolio tries this route on inputs with at least 71,429 clauses.

For each candidate column, read the exclusion counts in demand order. The
first occurrence of a degree vector supplies a proposed graph. Fully occupied
degrees suggest that a cell excludes every other cell in the column. For the
remaining cells, read the actual signed neighbors at the indexed positions.
A later column with the same vector can reuse that proposed graph. On each
34-pair case, three reconstructed graphs supply 36 columns.

Across the 49 inputs used to measure reuse, the constructor read 171
representative graphs and reused them for 1,616 further columns. With
reuse it produced 38 checked decisions. Rereading each column independently
under the same limits produced 15. All 15 decisions agreed.

Equal degree vectors can describe different graphs. For example, four rows
may permit the pairs (1,2) and (3,4) in one column and (1,3) and (2,4) in
another. Every row has one permitted partner in each column, but no permitted
pair in the first column is disjoint from a permitted pair in the second.
Two identical copies of the first matching would allow four rows to fit.
Every proposed assignment and refutation therefore goes through the existing
signed-source checker. A failed check spends its work and passes the remaining
budget to the earlier solver. [Discovery and decision procedure](../experiments/cnf_incident_positions.py).

## Deleting demands from a capacity proof

A disjoint-demand refutation partitions the named literals into groups.
The signed source must contain each demand and imply that at most one literal
in each group is true. More demands than groups gives a contradiction.
If one group consists of a single literal, deleting its demand drops that
entire group. Delete the remaining literals of that demand from their groups
as well. The strict shortage survives, and every remaining exclusion is still
an obligation on the original source.

For the private four-cycle inputs, the constructor pairs adjacent rows in
each exceptional column, consuming path endpoints first. Each pair forms a
clique of size two. Full rows can join one of the cliques. Unmatched rows
in the other singleton groups can be omitted from every column. Disjoint
exceptional supports allow the constructor to omit these rows together.
The sixteen-cycle certificate drops five demands and has **66 demands in 65
groups**. This reduces the required demand and exclusion clauses from 81,857
to 70,888. The independent checker still validates the complete raw source.
Deleting an exclusion preserves the sixteen-cycle deficit, while a single
exclusion deletion repairs the mixed-edge case and invalidates its old proof.
[Regression tests](../solver/test_cnf_incident_positions.py).

## Checking explicit clause positions

The alternative verifier receives one raw position for every required demand
and every nontrivial pair exclusion, in proof order. It checks the partition,
the signed contents at each position and the syntax of the full input.
On the nested Hall deficit, even with the occurrence index already available,
selecting and retaining 39,869 positions costs 1,228,315 additional operations.
The direct check costs 766,360, compared with 655,310 for streaming the raw
source through the existing checker. The experiment keeps the position index
on the discovery side. The diagnostic records the costs and a digest of each
tested position sequence. [Locator experiment](../experiments/cnf_located_capacity.py) ·
[Cold replay and locator measurements](../experiments/results/cnf-incident-positions/replay.json).

## Fresh controls and the remaining gaps

| Fresh signed family | Earlier portfolio | Position index and reduced proofs |
| --- | ---: | ---: |
| Nested pair domains | 2/6 | 3/6 |
| Incomparable pair domains | 2/6 | 3/6 |
| Four-cycle shortages and edits | 1/6 | 4/6 |
| Four-cycles with one excluded pair | 4/6 | 5/6 |
| Equal-degree matchings and their edits | 4/6 | 4/6 |
| **Total** | **13/30** | **19/30** |

Each family has two sizes. The first four use a threshold, a shortage and a
single-exclusion deletion. The matching controls use two aligned columns, two
crossed columns and a one-exclusion repair of the crossed case. Independent
matching or component enumeration computes all 30 fresh labels from the
signed inputs, including the undecided cases. A second build reproduces the
proof payloads, source digests and logical ledgers. Reproduce from the root with
`python3 -m experiments.measure_cnf_incident_positions /tmp/incident-check`
and a new output directory. [Protocol](../experiments/results/cnf-incident-positions/protocol.json) ·
[Checkpoint](../experiments/results/cnf-incident-positions/checkpoint.json).

The expanded panel has **1,336 checked answers on 1,347 inputs**. Eleven fresh
inputs remain open. Six contain 36 demand pairs, and three are larger
four-cycle shortages or edits. These nine have checked answers at the
diagnostic limits of four million operations and 400,000 words. The two
56-row crossed-matching inputs remain open even at those diagnostic limits.
Four exceptional rows supply all the permitted pairs in both formulas.
The next structural experiment should read both exceptional columns exactly,
enumerate which disjoint pairs they can support, and check that all remaining
columns contribute at most one place. A single added sharing permission must
change the result from UNSAT to SAT.
