# Conditioning one exceptional resource

The five earlier work stops now have checked answers. The source-only procedure
decides **24/24** on the preceding signed-edit panel, **19/24** on a new panel
of interacting resource edits and **8/9** on constructed CLIQUE thresholds.
Its decisions on the 171 fixed inputs agree with those of the preceding
procedure. The combined historical portfolio still covers all 171.
[Preceding experiment](rectangle-matching.md) · [Source policy and checker](../experiments/cnf_exceptional_resource.py).

## Recognition and exact recomposition

The preceding matching rule runs first. On a miss, the new recognizer
normalizes the source, recovers equally wide variable-disjoint signed demands,
and checks that every remaining clause forbids two choices from different
demands. A regular resource appears as a connected component of the exclusion
graph that meets every demand once and lacks at most one edge. Remove those
components. If one choice per demand remains, those choices give the
exceptional column. Its exclusions may be arbitrary. This also recovers a
column split into several components, including a column with no exclusions.
The new detector requires at least three demands and width at least three.
Unclassified inputs go to the same depth-16 source search with the remaining
budget.

Let `B` denote the demands currently allowed to use the exceptional column.
Temporarily allow all of them to occupy it together. The demands outside
`B` have only the ordinary columns available. Their allowed pairs form a
general matching problem. A checked matching deficit for this outside set
rules out every compatible subset of `B`. If there is enough matching
capacity and `B` is internally compatible, assign all of `B` to the
exceptional column and lift the ordinary assignment to a full source model.

Otherwise choose a demand `v` in `B` with at least one forbidden neighbor.
One child removes `v`. The other removes all its forbidden neighbors.
Every compatible occupancy either omits `v` or survives in the second
child. Both children are strictly smaller. They can overlap, which is
harmless for a satisfiability disjunction. The initial set contains all
demands. These steps give an exact decomposition, subject to the stated
resource limits when executed.

The residual cache key consists of the number of double uses still needed and
the surviving ordinary demand pairs with their original demand indices.
Unpaired vertices contribute to the first quantity. Two different residuals
with the same key can share matched pairs or a matching upper bound. The
constructor fills their other slots separately. When ordinary columns are
intact, a greedy partition of the exceptional choices into pairwise conflicting
groups can produce an existing capacity-core certificate before branching.

The general UNSAT certificate stores the signed matrix once with the
exceptional column last. Its prefix-ordered tree stores either a pivot or a
reference to a shared odd-component barrier. The verifier derives exclusions
from the current source and checks that each pivot supports both child sets.
At each leaf it reconstructs the ordinary graph on the outside demands and
checks the deficit. A missing child, a trailing node, or an invalid barrier
fails replay. A SAT assignment is checked against every raw clause. Inputs,
history, construction and verification costs remain distinct.
[Certificate regression tests](../solver/test_cnf_exceptional_resource.py).

## Why this recognized family is NP-complete

Take a graph on `n` vertices and a CLIQUE threshold `2 ≤ k ≤ n`. Add two
isolated vertices to keep the demand width at least three and let `d = n + 2`.
Give the `d` demands one exceptional column and `d − k` ordinary columns
with complete exclusions. In the exceptional column permit exactly the
edges of the padded graph. At least `k` demands must occupy that column,
so any model yields a clique of size at least `k`. Conversely place a
`k`-clique there and inject all remaining demands into the ordinary columns.
The padding creates no clique of size two or larger. The construction has
polynomial size, and a full Boolean model is a polynomial certificate.

Thus SAT is NP-complete even on positive demand rows with all but one
resource intact. Recovering the matrix cheaply still leaves the exceptional
occupancy problem. On the restricted family in which *each* resource lacks
at most one exclusion, the preceding polynomial matching criterion applies.
[Karp, *Reducibility among Combinatorial Problems*](https://doi.org/10.1007/978-1-4684-2001-2_9).

## Measurements and remaining cases

All work figures include discovery and internal checking, capped at two million
logical operations and 200,000 logical words per input. The new panels use
shuffled signed variable names with no labels supplied to the procedures.

| Panel | Previous → current decisions | SAT / UNSAT / open | Previous → current work | Cold check work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed inputs | 162 → 162 of 171 | 106 / 56 / 9 | 46,588,054 → 47,580,172 | 1,844,470 | 51,120 / 20,897 |
| Earlier paired controls | 18 → 18 of 18 | 9 / 9 / 0 | 489,489 → 489,607 | 184,571 | 35,592 / 30,993 |
| Earlier signed edits | 19 → 24 of 24 | 12 / 12 / 0 | 11,041,834 → 1,348,511 | 409,010 | 40,916 / 33,974 |
| New mixed edits | 6 → 19 of 24 | 10 / 9 / 5 | 36,525,784 → 11,474,510 | 317,282 | 80,869 / 34,018 |
| New CLIQUE thresholds | 1 → 8 of 9 | 0 / 8 / 1 | 11,273,402 → 3,992,733 | 1,513,195 | 169,452 / 141,985 |

All 18 new mixed controls with one exceptional resource close. On a
12-demand, 9-resource example, three demands can share one resource. A
disjoint ordinary pair supplies the third required saving. Moving that
ordinary pair onto a member of the mandatory triple makes the formula
unsatisfiable. The two-exception controls account for the other six cases.
The fallback finds one model, reaches its depth limit once, and reaches
its work limit four times. The extra recognition pass costs 992,118 work
units across the fixed panel. [Per-input results and ablations](../experiments/results/cnf-exceptional-resource/build.json).

The CLIQUE thresholds have an exceptional exclusion graph made of disjoint
edges or disjoint five-cycles. With 13 disjoint edges the capacity certificate
uses 719,387 units including verification. With this shortcut disabled,
discovery produced a 16,383-node cover and its check reached the work cap.
On five disjoint five-cycles the verified cover has 6,249 nodes, 16
residual matching cache misses and 6,233 hits. Verification still costs
765,392 units. Across the 32 cases with ablations, caching reduced residual
matching calls from 33,496 to 345. Total charged work in the cover-only
arm fell from 8,302,172 to 8,267,396. Many repeated graphs were empty,
so the reduction in calls overstates the reduction in work.

The mixed panel took 0.73 seconds of case solve time versus 2.54 seconds
for the rerun baseline. The full build including baselines, ablations, and I/O
took 8.39 seconds at 48,447,488 bytes peak RSS. A fresh process replayed
all 231 completed answers in 0.18 seconds at 49,545,216 bytes peak RSS.
It loaded 198 byte-identical parent payloads by reference. The other 33
payloads occupy 224,729 bytes together. Frozen new input clauses occupy
173,620 compressed bytes. Timings are single-machine measurements. A repeat
reproduced proof bytes, compressed controls and all per-case logical counters.
[Cold replay](../experiments/results/cnf-exceptional-resource/replay.json) · [Checkpoint](../experiments/results/cnf-exceptional-resource/checkpoint.json).

Independent checks evaluated all 1,024 possible exceptional compatibility
graphs on a signed 5-by-3 rectangle against raw 32,768-bit truth tables under
four ordinary-resource contexts. A separate test enumerated every five-vertex
graph and each of four nontrivial CLIQUE thresholds, checked the direct clique
number, and compared it with the certified result on the generated CNF.
All 2,879 solver tests passed. The manuscript builds with the reduction and
all 97 earlier proof blocks. Hash checks passed for 89,804 artifact entries
across 292 research manifests and four publication manifests.

**Next experiment.** Start with the two-exception stars and disjoint pairs that
account for all five open mixed cases. Condition on which shared demands each
exceptional resource accepts and reuse the one-resource procedure on each
residual. The six-pentagon control exposes a separate cost gap. Its initial
layout allocation requests 274,668 logical words before branching, above the
200,000-word cap. With intact
ordinary columns, maximum occupancy in the exceptional resource is the sum of
the independent-set numbers of its exclusion components. Each five-cycle
contributes two. Test a streamed recognizer and independent per-component
occupancy proofs against the existing cover, measuring acquisition, evidence
size and cold replay. On sources with ordinary sharing opportunities, the
ordinary pair endpoints can couple these components.
