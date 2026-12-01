# Which rows can share a column?

The two previously open 56-row formulas now have opposite, source-checked
answers. Both fit the existing limit of two million logical operations and
200,000 storage words, including discovery and verification.

| Archived formula | Answer | Discovery | Source check and packing | Total work | Peak words |
| --- | --- | ---: | ---: | ---: | ---: |
| Crossed matchings | UNSAT | 423,378 | 1,184,447 | 1,607,825 | 61,930 |
| Delete one exclusion | SAT | 420,993 | 1,185,368 | 1,606,361 | 61,930 |

With 56 demands and 54 columns, two columns must each accommodate an extra
row. The first column allows pairs (1,2) and (3,4). The second allows (1,3) and (2,4).
Every first-column pair meets every second-column pair. Removing one exclusion
allows (3,4) in the second column, so (1,2) and (3,4) can occupy different columns and
the other 52 rows can each take a private place. The missing edge decides the
case even though the two original columns have identical row degrees.
[Preceding gap](incident-positions.md) · [Per-input measurements](../experiments/results/cnf-shared-row-boundary/build.json).

## Recovering the coordinates

The portfolio tries this route on inputs of at least 4,096 clauses whose size
fits a complete rectangle with one to four excess demands, allowing up to 32
missing clauses or four additional clauses. This gate predicts where to spend
discovery work. The constructor collects the signed demands and samples binary exclusions.
An exclusion between two cells proposes that they belong in the same column.
Merging smaller trees into larger ones identifies columns without retaining
every exclusion. Once there is a tree containing a majority of the rows for
each column, the constructor counts the memberships missing in each demand.
If a demand has one unknown cell, its unused column determines its position.
The certificate is the resulting signed matrix.

A deterministic permutation spreads the sampled positions over the whole
file. On the 60-row crossed shortage stored in column order, sampling needed
10,579 clause positions. Reading in file order needed 100,930 and found the
same signed columns. On the independently shuffled version, file order needed
9,372 positions and sampling needed 11,660. The checker reads the whole source
in both cases. [Discovery comparisons](../experiments/results/cnf-shared-row-boundary/replay.json).

## Certifying the answer

The checker binds each matrix row to a signed demand and requires distinct
variables across cells. Every nontrivial clause must be a demand or a signed
exclusion within a column. For each column it starts with all row pairs
permitted, then strikes the pairs whose exclusions occur in the input.
Duplicate clauses clear the same bit. The missing exclusions determine the
actual permitted row sets.

For every set of $k$ rows that can all share one column, using it saves $k-1$
places. The checker enumerates those sets by extending cliques of permitted
pairs. In one column it can select at most one set. Across columns the selected
sets must be disjoint. A table indexed by the rows already used retains the
largest saving and a placement attaining it. Columns with identical local
permission graphs can reuse the same list of sets.

If the maximum saving is $g$ and there are $w$ columns, at most $w+g$
demands can be assigned. To see the converse, put the chosen sets in their
columns and assign each remaining demand to an unused column. This constructs
a model whenever the bound reaches the number of demands. If the bound falls
short, any satisfying assignment would contradict it after selecting one true
cell per demand. Search can grow exponentially with the number of interacting
rows. All table construction, storage and combinations are metered.
[Classifier](../experiments/cnf_shared_row_boundary.py) · [Exhaustive small tests](../solver/test_cnf_shared_row_boundary.py).

Two groups of exceptional columns can be solved independently if their sets
of potentially sharing rows are disjoint. On a 56-row shortage with three
such groups, joining their results took 192 logical operations for combining
table entries, compared with 1,984 when all twelve exceptional rows shared one
table. The full source check and packing fell from 1,150,629 to 1,141,351
operations. Most of the work still went into binding the source.

## Coverage and the next experiment

| Fresh family | Previous solver | Shared-row portfolio |
| --- | ---: | ---: |
| Crossed pairs | 0/16 | 12/16 |
| Three competing columns | 4/12 | 12/12 |
| A triple and an overlapping pair | 0/12 | 12/12 |
| Three independent crossed blocks | 4/16 | 12/16 |
| Ten interacting rows | 4/12 | 12/12 |
| Cross-column exclusion and uncoupled controls | 0/6 | 2/6 |
| **Total** | **12/74** | **62/74** |

The earlier panel retains all 1,336 checked decisions and gains two, reaching
1,338 of 1,347. The combined panel has **1,400 checked answers on 1,421
inputs**. Independent enumeration assigns the exceptional rows directly to
columns and confirms the labels of all 74 fresh controls. The replay also
decodes every SAT result from the new proof format and checks the resulting
assignment against every signed clause. The two corpus runs use different
processes for discovery and replay. Reproduce in a new directory with
`python3 -m experiments.measure_cnf_shared_row_boundary /tmp/shared-row-run`.
[Protocol](../experiments/results/cnf-shared-row-boundary/protocol.json) ·
[Checkpoint](../experiments/results/cnf-shared-row-boundary/checkpoint.json).

Of the 21 open cases, nine come from the earlier size boundary. Eight new
64-row inputs hit the work limit during verification. At double the limits
they require 2,228,378 to 2,302,123 total operations. The other four expose
a structural gap already visible at 32 rows. Start with the repaired crossed
matching and add a single exclusion between columns. Forbidding row 1 in the
first column together with row 3 in the second blocks the only disjoint
pairing. Reversing the two column choices leaves that pairing intact. The
current matrix checker declines both sources, and the portfolio still leaves
them open at double the limits. The next experiment should
carry the two linked cell choices in the packing table and check the extra
clause against the original input. The blocking and harmless additions give
opposite answers at both 32 and 56 rows.
