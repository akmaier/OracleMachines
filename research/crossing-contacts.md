# When one whole set of contacts must be omitted

The three previously open four-contact cases join two 15-cycles in a single
private column. The original signed clauses determine two sets of four
contacts. When all 16 cross pairs are excluded, one side must omit its four
contacts. The two cycles then seat at most 13 rows together. Deleting the
one exclusion between two interior contacts allows them to seat 14. The
solver now constructs both models and certifies the intact shortage.

## Three placements cover the crossing

Let $G$ be the exclusion graph on the rows that can share a column.
Let $L,R$ be disjoint sets of contacts. Suppose deleting either set leaves
only paths and cycles. When every cross pair is excluded, any independent
set is contained in $G-L$ or $G-R$. The exact column capacity is the
larger independence number of these two residual graphs. The number of
alternatives stays at two as the contact sets grow.

If precisely one cross pair $(a,b)$ may share, a placement meeting both
sides must use both $a$ and $b$. Every other contact conflicts with at
least one of them. Remove both contact sets and the neighbors of $a,b$,
take a maximum independent set of the residual, and add two places.
This gives a third candidate for the maximum. All three bounds are
attainable by alternating placements on paths and cycles. Private
sharing supports ensure that the maximizing placements compose across
columns. The assembled SAT model is checked against every original clause.

To find the sides, take the rows of degree greater than two in $G$. On
these rows, join two vertices when they are *permitted* to share. If each
side is connected in this permission graph, a complete crossing separates
the two components. One permitted cross pair joins them by a bridge.
Every bridge belongs to the spanning tree. Removing it separates one
rooted subtree from its complement. The recognizer considers those subtree splits
and verifies the actual cross pairs and both residual degrees before
accepting a split. The connected-side condition limits which crossings
this search discovers.

For UNSAT the certificate stores the signed demand matrix and the two
lists of contact rows per crossing. The checker reads the raw clauses
once, verifies every demand and reconstructs the within-column exclusion
masks. Rows that exclude every other row can occupy the column alone.
The checker counts vertices and degrees to bound each remaining component
under the two or three alternatives. It accepts only when the sum of
column capacities is strictly smaller than the number of demands.
[Discovery and independent checker](../experiments/cnf_crossing_contacts.py).

## Measured coverage and cost

| Archived four-contact input | Answer | Alternatives | Discovery work | Check work | Peak words |
| --- | --- | ---: | ---: | ---: | ---: |
| Exact threshold | SAT | 2 | 348,152 | 115,641 | 23,156 |
| One column short | UNSAT | 2 | 247,462 | 195,977 | 16,750 |
| Same shortage with one permitted interior pair | SAT | 3 | 331,968 | 109,674 | 22,071 |

The shortage certificate bounds 36 demands by 35 places. Replaying it
after the single-clause deletion fails the strict deficit test because
the checker finds the third alternative. All three archived attempts had
previously exhausted the 200,000-word storage allowance.
[Per-input evidence and costs](../experiments/results/cnf-crossing-contacts/build.json).

| New signed controls | Previous portfolio | With crossing recognition |
| --- | ---: | ---: |
| Five consecutive contacts on both sides | 3/9 | 9/9 |
| Four consecutive contacts opposite seven | 3/9 | 9/9 |
| Four consecutive contacts opposite four separated contacts | 3/9 | 9/9 |
| One endpoint pair permitted, then a second pair on repair | 3/9 | 7/9 |

Each family uses two cycles of length 9, 13 or 17. The three variants are
an exact threshold, a shortage and a repair that removes one clause from
the shortage. An independent include/exclude search verified all 36 labels
from the signed sources. On the four-by-seven 17-cycle shortage, two
alternatives suffice to bound 40 demands by 39 places. Tests also compare
every recognized packing against brute force on all 32,768 labeled simple
graphs of order six. A separate 39-row signed control puts two crossings
in distinct private columns. Four alternatives in total verify its exact
threshold and a shortage of one place.

Across the expanded panel, 546 SAT models and 403 UNSAT proofs replayed.
All 912 earlier decisions survived. The median change on those 912 inputs
was 48 additional logical operations per input, and the total fell by
1,011,325 operations. The checkpoint reuses 905 earlier payloads and stores
44 new ones in 642,856 bytes. Independent runs reproduced the signed
inputs, proof bytes and logical measurements.
[Reproducible benchmark](../experiments/measure_cnf_crossing_contacts.py) ·
[Tests](../solver/test_cnf_crossing_contacts.py) ·
[Checkpoint](../experiments/results/cnf-crossing-contacts/checkpoint.json) ·
[Cold replay](../experiments/results/cnf-crossing-contacts/replay.json).

## Remaining boundary

Seventeen inputs remain open within budget. Fifteen predate the contact
experiments. They comprise nine fixed inputs, four 32-row Hall controls
and two controls each containing fifteen four-cycles. The two new stops
are the length-13 and length-17 repairs with
two permitted cross pairs on four-by-four crossings. The endpoint pair
alone leaves the shortage intact. Permitting an interior pair as well
lets both cycles attain their maxima. The permission graph now links the
two sides twice, so neither link is a bridge.

These two permitted pairs have distinct endpoints. More generally, if
the permitted cross pairs form a matching, a placement meeting both sides
can use exactly one matched pair. The two whole-side omissions plus one
residual per matched pair cover all possibilities. The next experiment
can test how cheaply the solver recovers these sides and checks the matching
from the clauses. Pairs sharing an endpoint provide a distinct control,
since a single contact may then coexist with several opposite contacts.
