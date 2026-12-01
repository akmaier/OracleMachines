# Several permitted pairs across a private column

The two archived repairs with two disjoint permitted pairs now have
source-checked models. Both involve two odd cycles with four consecutive
contacts per side. Permitting an endpoint pair leaves the shortage intact.
Also permitting an interior pair gives each cycle its full occupancy.
Both previous searches reached the 200,000-word storage limit.

| Archived repair | Contact splits tried | Discovery work | Check work | Peak words |
| --- | ---: | ---: | ---: | ---: |
| Two 13-cycles | 13 | 240,447 | 77,653 | 18,173 |
| Two 17-cycles | 7 | 453,046 | 149,509 | 27,385 |

Each search used one pivot and four path-or-cycle calculations. Two omit
a whole side and two force an allowed pair. The cuts and placements came
from the signed clauses. [Archived input comparisons](../experiments/results/cnf-matching-crossings/build.json).

## Recovering the sides

Take the exclusion graph $G$ on the rows that can share a column.
Use its vertices of degree greater than two as contacts. Seek a division
of the contacts into $L,R$ such that both $G-L$ and $G-R$ have maximum
degree at most two.

Suppose a pivot has at most one permitted partner on the opposite side.
Start its candidate side with the pivot and every contact permitted to
share with it. Remove zero or one supposed opposite partner, and add up
to two excluded neighbors that could lie on the pivot's own side.
Every excluded neighbor outside the contacts reduces this last allowance
by one, as that neighbor survives either omission. Try pivots with the
fewest such combinations first and verify the residual degree bounds.
For a matching of cross permissions every pivot meets the partner
condition, so the first pivot's list includes the true partition. The
condition can also hold at a leaf or isolated contact in a more general
crossing.

## Reusing residual packings

Every placement occupying contacts on both sides uses a complete
bipartite subgraph of the *permission* graph across $L,R$. This gives
three ways to compute the maximum once the sides are known.

- For an isolated permitted pair, occupy both endpoints and remove
  all other contacts and the two endpoints' excluded neighbors. Two
  different pairs can leave exactly the same residual. Lookup by its
  vertex mask allows both branches to reuse one maximizing placement.
- If the permissions contain no four-cycle, every mixed placement has
  a single contact on at least one side. For a star centered there,
  force its center, omit other contacts on its side and drop its excluded
  neighbors. Alternating placements in the remaining paths and cycles
  can occupy several compatible leaves. Isolated pairs and centers of
  degree at least two cover all mixed placements.
- With a permitted four-cycle, enumerate maximal complete bipartite
  subgraphs, or **bicliques**. Intersect the permitted neighborhoods of
  left contacts, retaining each distinct nonempty right set once. Pair
  it with every left contact that permits the entire set. Each mixed
  placement lies in at least one such biclique. Retain the biclique and
  all noncontacts, then solve the induced graph. A retained contact has
  no cross exclusion within the biclique, so its degree is bounded by
  the corresponding whole-side omission. Every noncontact already has
  degree at most two. This establishes both the upper bound and how to
  attain it.

The solver takes the maximum over the mixed placements and the two
whole-side omissions. Its refutation stores the signed demand matrix and
the side lists. The cold checker rebuilds exclusions from the source,
independently counts path and cycle capacities, and generates mixed
alternatives without calling discovery or the packing cache. For a
permitted square it computes neighborhood intersections from the
opposite side. [Solver and checker](../experiments/cnf_matching_crossings.py).

## Measured coverage and cost

| Fresh controls, two cycles of length 9, 13 or 17 | Previous | Current |
| --- | ---: | ---: |
| Two disjoint permitted pairs, repaired with a third | 3/9 | 9/9 |
| Six disjoint permitted pairs | 3/9 | 9/9 |
| Pairs sharing a center | 3/9 | 9/9 |
| A three-edge path of permissions repaired into a square | 3/9 | 9/9 |
| Each contact permits two opposite partners in a cycle | 3/9 | 3/9 |
| Each contact permits every opposite contact except its counterpart | 5/9 | 5/9 |

Each group includes the threshold, one column short and a one-clause
repair. An independent include/exclude solver checked all 54 labels.
On the 17-cycle six-pair shortage the eight alternatives used five
distinct residual packings. The square repair used one maximal biclique
and the two omissions. Tests checked the maximal bicliques against
exhaustive enumeration on all 512 three-by-three permission graphs
and compared the certified capacities with brute force under four choices
of internal edges.

Cold replay checked **995 of 1,020 inputs** (578 models and 417
refutations). All 949 previously checked payloads were reused byte
for byte. The checkpoint adds 46 payloads in 733,765 bytes. On the 949
previously checked inputs the median work change was zero and total work
increased by 52,647 logical operations. A second run reproduced the
compressed controls, proof bytes and logical measurements.
[Benchmark](../experiments/measure_cnf_matching_crossings.py) ·
[Tests](../solver/test_cnf_matching_crossings.py) ·
[Checkpoint](../experiments/results/cnf-matching-crossings/checkpoint.json) ·
[Cold replay and supplied-side checks](../experiments/results/cnf-matching-crossings/replay.json).

## Where discovery and expansion still cost work

Twenty-five inputs remain open within the discovery budget. Fifteen
predate the contact experiments. Ten new stops have two 13-cycles or two
17-cycles. Six have a cycle of cross permissions, and four have complete
permissions except for one forbidden partner per contact. In both
geometries every contact has at least two permitted partners on the
intended opposite side. The pivot search misses that division and the
fallback reaches its storage limit.

With the generating sides supplied, the cold checker can verify the
shortages directly on the signed sources. For the two 17-cycle shortages
it certifies 40 demands against 39 places in 283,599 operations and
17,525 peak words for the permission cycle, and 287,129 operations and
16,509 peak words for complete permissions minus a matching. These
conditional results are kept separate from the discovery totals. Biclique enumeration can also
be costly after discovery. With $k$ contacts per side and just the
corresponding pairs forbidden, every nonempty proper subset of the left
side pairs maximally with its complement on the right. This gives
$2^k-2$ maximal bicliques, including 62 for the six-by-six controls.

The next experiment can encode the side search as a smaller Boolean
problem on the contacts. Give each contact one side bit. If a contact
has more than two excluded neighbors outside the contacts, this contact set
cannot work. With $d\le 2$ such neighbors, it can have at most $2-d$ excluded
neighbors on its own side. For each subset of $3-d$ excluded contact
neighbors, forbid the contact and all those neighbors from receiving
the same bit. Fix one contact's bit to remove the symmetry of exchanging
sides. Measure the cost of finding a partition and checking its residuals
on the ten fresh stops. The cost of this conversion and the cost of
solving the smaller instance can be recorded separately.
