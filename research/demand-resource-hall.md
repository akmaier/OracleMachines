# One resource shortage across all partner choices

The ten-cycle pool has ten demands that must occupy different resources and
only nine resources on which they can share. A single certificate discovered
from the signed clauses now refutes the input in 825,015 logical operations,
including verification. The previous tree built 1,024 Hall leaves and needed
2,639,649 operations to finish when given a separate verification budget.
The one-permission repair still yields a checked satisfying assignment.
[Previous tree and cost measurement](partner-search.md) ·
[Current build ledger](../experiments/results/cnf-demand-resource-hall/build.json).

## Why a resource shortage proves UNSAT

In a rectangle with twice as many demands as resources, select one true
cell per demand in any proposed satisfying assignment. If every three cells
in a column contain a pair forbidden together, at most two demands can select
that column. Counting the selected cells then forces exactly two per column.
Thus every demand must use a column on which it has a possible partner.

Let S be a set of demands that can never share a column with each other.
Let U contain every column that permits any member of S to share with any
other demand. Each member of S needs a different column in U. Finding
fewer columns than demands gives a contradiction for every possible pairing.
A satisfying assignment for additional clauses would still have to satisfy
the same demand clauses and binary exclusions.

The solver first groups rows with identical sharing resources. It colors the
sharing graph greedily within each group to obtain mutually incompatible rows.
When this misses, it colors all rows, beginning with small resource domains.
Within each resulting class it tries to match rows to distinct resources.
A failed augmentation returns a Hall-deficient subset, which can be smaller
than the class. If first-fit coloring uses more than two classes and finds no
shortage, the solver tries to two-color each connected sharing graph by
propagating opposite colors along its edges. On success it tries matching
within each of the two resulting sides. On an odd cycle it returns to
partner search. Class selection is heuristic, including the relative
orientation of disconnected bipartite components.

The evidence contains the signed matrix and the selected row indices. The
verifier binds each demand to the original CNF, reconstructs all permitted
pairs from the binary exclusions and checks every column for a permitted
triangle. It also checks that no selected pair can share and counts the
columns incident to any selected demand. It accepts a strict shortage.
It needs neither the partner tree nor a matching. SAT results still require a
model checked against the raw clauses.
[Solver and verifier](../experiments/cnf_demand_resource_hall.py).

## Coverage and cost

Each case has the same two-million-operation and 200,000-word combined limit.
The table includes stopped attempts. Cold work counts verification of retained
answers in a separate process. The common-pool and ring rows are subsets of
the inherited panel.

| Cases | Previous → current decisions | Previous → current work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited inputs | 548 → 549 of 571 | 203,779,523 → 202,392,041 | 39,749,490 | 199,998 / 141,985 |
| Inherited common pool | 7 → 8 of 8 | 5,220,003 → 3,676,178 | 1,064,484 | 37,339 / 21,892 |
| Inherited rings | 14 → 14 of 14 | 5,782,492 → 5,729,312 | 1,657,918 | 37,413 / 21,897 |
| Fresh unequal pools and resource repairs | 8 → 10 of 10 | 8,954,783 → 6,738,985 | 1,895,129 | 50,077 / 29,486 |
| Fresh pools with crossing permissions | 8 → 10 of 10 | 8,766,362 → 6,577,938 | 1,895,219 | 50,098 / 29,497 |
| Signed relabelings of the ten-cycle crossing | 0 → 12 of 12 | 23,999,591 → 9,974,206 | 3,310,536 | 24,110 / 21,901 |

The ten-cycle certificate takes 8,795 bytes with its source digest and
275,821 operations to check cold. In the fresh unequal pools of sizes four
through twelve, each of the selected demands has a distinct domain, and
their union has one fewer resource than demands. The two largest sizes reach
the work limit when discovery considers only equal-domain groups before
falling back to the tree. Trying the extra projection on all ten fresh SAT
cases raises their combined work from 7,292,188 to 7,351,225.

Adding a permission between two distinguished demands invalidates that
choice of rows. With one crossing the source is still UNSAT. The solver
found a different set of 19 demands on 18 resources in the ten-cycle case,
and 23 on 22 in the twelve-cycle case. Adding a second crossing on the
spare resource restores SAT
at every tested size. These paired edits exercise both sides of the
independence condition.
[Source generator and comparisons](../experiments/measure_cnf_demand_resource_hall.py) ·
[Cold replay and witness sizes](../experiments/results/cnf-demand-resource-hall/replay.json).

To test sensitivity to variable names, signs and clause order, we generated
twelve more encodings of the ten-cycle one-crossing source. The previous
partner search exceeded budget on all twelve. Greedy coloring with matching
closed seven. On the other five it split the sharing graph into three classes.
Two-coloring recovered the missing shortage on all five. These twelve cases
test the same structure and are counted separately from the other controls.

Across 603 encodings the solver retains 314 SAT models and 267 UNSAT proofs.
The new checkpoint references 538 parent payloads and stores 43 payloads
in 846,761 bytes. Two runs reproduced the generated source bytes, proof bytes
and logical ledgers. Cold replay disables layout discovery and matching
search. An independent set-based checker validated all 33 new-format proofs.
A separate perfect-pairing search, given the generator's cell map, checked
all 32 fresh labels. Regression tests also compare discovery with exhaustive
row assignments on 4,096 signed six-demand instances and exercise invalid
certificates above row index 63.
[Checkpoint](../experiments/results/cnf-demand-resource-hall/checkpoint.json) ·
[Tests](../solver/test_cnf_demand_resource_hall.py).

## Remaining boundary

The 22 open inputs comprise nine fixed sources, four large disjoint-pair
cases, two private-resource cases, the six-pentagon case, and three each with
slack and triple occupancy. The three open slack controls are satisfiable.
With one fewer demand and triangle-free columns, selecting one cell per
demand forces exactly one singleton column. A candidate for the next run
is to choose the singleton demand from the odd partner-graph component,
match the remaining pairs, and give the singleton the unused resource.
In the one-singleton case every other component must have even size.
Test both successful models and sources where every singleton choice fails.
[Slack and triangle controls](forced-partners.md).
