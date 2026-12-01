# Finding a contact partition with a smaller SAT instance

The solver now decides all ten archived cases where every contact permits
several opposite partners. Six have a satisfying assignment and four have
a capacity deficit. On the same 1,020 inputs, checked coverage rises from
995 to 1,005. An additional 45 signed controls distinguish finding a
partition, reducing its expansion cost, and recognizing cases that need
more than two groups. [Build ledger](../experiments/results/cnf-contact-side-sat/build.json).

## What the smaller SAT problem decides

In one private column, form the exclusion graph $G$ on the rows that can
share that column. An edge forbids choosing both rows. Let $H$ be the
contacts, the vertices of exclusion degree greater than two. We want
a partition $H=L\cup R$ such that both $G-L$ and $G-R$ have maximum
degree at most two. Each resulting component is a path, a cycle, or an
isolated vertex, for which a maximum placement is easy to construct.

Use one Boolean variable per contact. For contact $v$, count its $d$
excluded neighbors outside $H$. These neighbors survive either omission.
If $d>2$, no such partition exists. Otherwise, for each set $T$ of
$3-d$ excluded contact neighbors, forbid $v$ and all members of $T$
from taking the same Boolean value. This takes two CNF clauses on the
same variables, one all-positive and one all-negative.

These clauses are necessary and sufficient. A violated clause leaves
$v$ with at least three surviving excluded neighbors on its own side.
Conversely, a surviving vertex of degree at least three must have been
a contact, and its surviving neighbors include one of the forbidden
sets. Noncontacts can only lose edges. With $h$ contacts the encoding
has $O(h^4)$ literal occurrences in the worst case. Building it is polynomial.
Finding a model of it and enumerating the placements admitted by that
model have separate costs.

The solver first checks for a simple obstruction. Seven mutually
excluding contacts cannot fit the two sides, since four on one side
would each have at least three surviving neighbors. A short greedy
search can recognize this obstruction. Otherwise the solver fixes one
contact's side by symmetry and uses unit propagation and branching on
the paired clauses. Failure to find a partition sends the original CNF
to the existing fallback. The three-group controls include satisfiable
formulas whose side instances are unsatisfiable.

## Reusing the partition

For a successful split, pack the two whole-side omissions. A placement
using contacts on both sides must lie in a complete bipartite subgraph
of the cross permissions. Each maximal such subgraph, together with the
noncontacts, again induces maximum degree at most two. The largest of
these packings and the two omissions gives the exact capacity. A model
is checked on the original clauses. A shortage certificate records the
signed demands and the two sides so a cold checker can rebuild the graph
without running the Boolean search. [Mixed placement proof](matching-crossings.md).

The first partition discovered can be expensive to expand. Try moving
contacts from one side to the other, accepting a move only when the
moved vertex and its new neighbors still have degree at most two.
Try this in both directions and retain the partition with the smaller
minimum side. The two sides can differ in size from the generating
groups. On the archived shortage with two 17-cycles and six contacts
per generating side, the discovered split has sizes four and eight.
It requires ten maximal bicliques. The first valid split requires 22,
and the generating split admits 62. All three certify 39 places for
40 demands. On a fresh shortage with eight contacts per generating
side, tightening reduces the expansion from 126 bicliques to 62.
This is a heuristic. The number of maximal bicliques can still be
exponential in the smaller side.

Sometimes the permission graph on contacts already separates into
several connected components. Occupied contacts are mutually permitted
and must belong to a single component. Retain all noncontacts and one
permission component at a time. If each induced exclusion graph has
maximum degree two, the maximum across the components is exact. The
new certificate lets the checker verify every cross-group exclusion and
independently count each residual's capacity. It can also check a
two-side certificate in another column of the same source. On three
13-cycles with five contacts each, three such alternatives prove that
45 demands have only 44 places. Removing one original exclusion restores
a satisfying assignment. [Solver and checkers](../experiments/cnf_contact_side_sat.py).

## Measured coverage

All experiments used the inherited limits of 2,000,000 logical work
units and 200,000 storage words per input, including discovery and
verification. The ten newly decided archived formulas each required
12 side variables, 12 to 160 clause pairs and three to eight search
nodes. Each benchmark family below contains a threshold, a shortage,
and a one-exclusion repair at three sizes.

| Fresh geometry | Previous portfolio | Current portfolio |
| --- | ---: | ---: |
| Two odd cycles, three consecutive permitted partners | 6/9 | 9/9 |
| Two odd cycles, every opposite contact permitted except its counterpart | 3/9 | 9/9 |
| Two even paths, two consecutive permitted partners | 3/9 | 9/9 |
| Three odd cycles with all cross-group contacts mutually excluded | 6/9 | 9/9 |
| Same three cycles, with three permitted pairs joining the groups | 6/9 | 6/9 |
| **Total fresh controls** | **24/45** | **42/45** |

Cold replay checks 612 models and 435 refutations on 1,065 signed inputs.
Of the 995 previously decided cases, 990 reuse the same proof payload.
The checkpoint stores 57 payloads in 1,022,730 bytes, covering five
replacements, ten previously open sources and 42 fresh controls. Across the 43 cases that use
the Boolean split, tightening reduces the number of maximal bicliques
packed from 1,554 to 1,082. Fifteen expansions shrink. The other 28 incur
the cost of trying the moves and pack the same number of bicliques.
Together the 43 trials use 323,755 fewer logical operations with
tightening. On the 995 previously decided cases, total work falls by
216,657 operations against the previous portfolio and the median change
is zero. The seven-contact obstruction avoids a 399-node search on the
older 13-by-11 separated-cliques input.
An independent include/exclude calculation on the signed clauses checks
all 45 new labels, including the three for which discovery runs out of
storage. A second generation reproduced the inputs, proof bytes and
logical measurements. [Benchmark](../experiments/measure_cnf_contact_side_sat.py) ·
[Tests](../solver/test_cnf_contact_side_sat.py) ·
[Checkpoint](../experiments/results/cnf-contact-side-sat/checkpoint.json) ·
[Cold replay and independent capacities](../experiments/results/cnf-contact-side-sat/replay.json).

## Next gap

Eighteen inputs remain open within the budget. Fifteen predate these
contact experiments. The three new stops use three 13-cycles with a
different permitted pair linking each pair of groups. Those three
edges connect the permission graph, and the two-side instance has no
model. Independent capacities are 45 at threshold, 44 on the shortage
and 45 after one exclusion is removed.

With the generating groups known, every mixed placement uses the two
ends of one of the three permitted cross edges. Their endpoints are
distinct and there is no triangle spanning groups. The three pure groups
and three endpoint pairs therefore cover every placement. At the shortage
each of these six alternatives seats at most 14 rows in the special
column. The repair raises that bound to 15 in the first pure group.
The next experiment is to recover such a cover from signed clauses,
verify that it contains every permitted contact clique, and measure its
discovery and replay costs. The conditional calculation is excluded from
the portfolio's 1,047 checked decisions.
