# Two resource matchings for one competing demand pair

All eight previously open single-overlap cases now have checked answers.
On the 24-resource pair of inputs, construction and verification took
26,072 storage words for UNSAT and 39,940 for SAT. The previous frontier
construction exhausted its 200,000-word storage budget on both. Across all
twelve inherited overlap cases, total work fell from 7,925,569 to 3,862,205
logical operations.
[Previous matching criterion](pair-resource-matching.md) ·
[Implementation and verifier](../experiments/cnf_pair_resource_split.py).

## When the split covers every packing

A demand pair is permitted on a resource when its two choices can both be
true. Take the union of those pairs across resources. Suppose one pair e
can be removed so that all remaining pair types have disjoint endpoints.
The union contains no triangle, so at most two demands can share any
resource. Every shared use saves one slot.

* In the first branch, omit e. All other types keep their original resources.
* In the second, retain e and all types disjoint from e. Omit its rivals.

In a source model, choose one true literal per demand. If the resulting
packing uses e, its two demands are already assigned and it cannot use a
rival. All packings omitting e fit in the first branch. The branches can
overlap on solutions that use neither e nor a rival. In each branch a
matching of size m places 2m disjoint demands on m resources. With d
demands and r resources, the remaining demands fit singly exactly when
m ≥ d − r. Thus the larger of the two maximum matchings gives the exact
savings, for any number of supporting resources per type.

To find e, each conflict between types p and q restricts the candidate
to {p, q}. Intersect these sets while scanning the pair occurrences. A
demand with three distinct partners rules out every single-edge deletion.
The implementation first tries the preceding disjoint-pair rule, then
the split, then the existing component tables on the recovered rectangle.
Its cost includes acquiring the rectangle from signed, unlabelled clauses.

## What gets reused and checked

Build the pair–resource graph once. First match the types that touch
neither endpoint of e, then copy that matching to seed each branch.
Starting with a maximum matching, adding one left vertex increases the optimum by at most
one. Any new augmenting path must start at that new vertex and may reassign
its predecessors. Search can stop once enough demands fit. A feasible
branch yields a full model checked on every original clause.

A shortage certificate contains the signed matrix, a list of the ordinary
pairs followed by e, and a vertex cover for each branch. Each cover must
have fewer than d − r vertices. The verifier checks the pair topology.
For a pair permitted on a column, every branch containing that type must
cover the incidence via the pair or the column. This **intersection** is
essential for a pair common to both branches. A cover in one branch alone
could conceal an uncovered edge in the other. The verifier checks every
demand and every exclusion needed to enforce these restrictions in one
scan of the raw clauses. Additional clauses preserve a certified deficit.

A separate replay reconstructs the permitted pairs by looking up all
within-column binary exclusions, adds the branch restrictions to the raw
CNF, and submits ordinary capacity cores to the original capacity checker.
All 18 split refutations pass both branch checks. Tests include a stale
proof whose missing exclusion allows three demands on one resource and a
SAT case that would pass an incorrect union of the two covers.

## Measurements

The shared per-input limits are two million logical operations and 200,000
logical storage words. Build work includes stopped cases and the cost of
checking completed answers. Cold work covers the measured independent
verifier on decided cases. The inherited overlap row is part of the first row.

| Panel | Previous → current decisions | Previous → current work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited inputs | 362 → 370 of 386 | 112,207,916 → 108,145,254 | 14,858,745 | 199,995 / 141,985 |
| Inherited single overlaps | 4 → 12 of 12 | 7,925,569 → 3,862,205 | 1,211,330 | 39,940 / 22,880 |
| New middle-pair controls | 11 → 12 of 12 | 7,704,848 → 5,474,887 | 1,729,440 | 43,938 / 27,583 |
| New outer-pair controls | 12 → 12 of 12 | 5,163,022 → 5,222,486 | 1,654,466 | 41,860 / 26,631 |
| New two-overlap controls | 6 → 6 of 10 | 5,884,414 → 5,889,994 | 360,337 | 200,000 / 21,728 |

On the 36 single-overlap cases, keeping the initial matching reduced
augmenting-path searches from 894 to 570. Including source recognition,
proof construction and verification, total work fell from 14,629,994 to
14,559,578 operations, a 0.48% reduction. On the 24-resource inherited
UNSAT input alone, searches fell from 46 to 24. Its 9,111-byte payload
including the source digest took 337,320 operations to check cold.

Across all 420 inputs, 400 answers replayed with discovery disabled.
Every previous decision was preserved. The checkpoint reuses 358 parent
payloads and stores 42 new ones in 786,406 bytes of JSON. Including
comparison runs, the build took 9.62 seconds with peak process RSS of
229,081,088 bytes. Replay including the extra 36 branch checks took
2.65 seconds with peak RSS of 232,652,800 bytes. Those extra checks are
excluded from the cold logical work column. A second run reproduced the
logical ledgers, generated source bytes and retained proofs. Tests compare
512 signed inputs in both matching modes with every possible row
assignment and check pivot detection on all 1,024 five-demand graphs.
[Protocol](../experiments/results/cnf-pair-resource-split/protocol.json) ·
[Build and reuse comparisons](../experiments/results/cnf-pair-resource-split/build.json) ·
[Cold replay](../experiments/results/cnf-pair-resource-split/replay.json) ·
[Tests](../solver/test_cnf_pair_resource_split.py).

## Remaining interaction

The fresh controls use four demands with three possible adjacent pairs
AB, BC and CD. In the middle-pair panel all sharing initially competes for
k resources and k + 1 savings are needed. Giving BC a spare resource
makes only the second branch feasible. In the outer-pair panel saturation
requires AB and CD together. They have only one common supporting resource
until the repair gives CD a second option. These edits exercise both truth
values and both routes to a model.

The two-overlap controls put two such four-demand paths on distinct
resource sets beside a dense block of k disjoint pairs. Neither path shares
a demand or resource with the dense block. The current policy declines
a global single-pair split and attempts frontier tables throughout.
For k = 12 and 16, both outcomes stop during discovery at the storage
limit. On the k = 16 repaired source the recovered components contain
4 demands on 2 resources, 4 on 2, and 32 on 16. A local policy could handle
the dense block with matching, solve each path separately and combine the
three optimum savings. A useful
boundary case would let the two paths compete for a resource.

The other open inputs are nine fixed source-only cases, the six-pentagon
control, two private-resource cases, and four large disjoint-pair cases
that reached the work limit.
