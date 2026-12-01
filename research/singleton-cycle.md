# Rotating a singleton around an odd demand cycle

All three open odd-cycle controls from the path experiment now have checked
SAT models. The largest uses 52,078 logical storage words and 1,664,860
operations including verification. The previous frontier search exceeded its
200,000-word storage limit. On 20 fresh cycles and repairs, verified decisions
rise from eight to 20. Six larger controls with a chord remain open.
[Build ledger](../experiments/results/cnf-singleton-cycle/build.json) ·
[Earlier path experiment](singleton-paths.md).

## One pair changes at a time

Consider a signed rectangle with one fewer demand than twice the number of
columns. The union of the per-column sharing permissions consists of even
paths and one odd cycle. The solver checks that no column can hold three
demands. Choosing one true cell per demand then leaves exactly one singleton.
Every even path has a forced perfect pairing. The singleton must lie on the
odd cycle, and deleting it leaves an even path with a unique pairing.

Moving the singleton two edges around the cycle exchanges one pair. This
visits every vertex of an odd cycle before returning to the start. The
solver keeps the resource assigned to each surviving pair and augments
from unmatched pairs. A complete matching leaves a free column for the
singleton and yields a model checked against the clauses.

When augmentation fails, the reached pairs have too few resources. Each
cycle edge stays selected for a consecutive run of rotations, including
runs that cross the starting position. A Hall witness applies throughout
the intersection of those runs. Discovery skips the positions it covers.
The verifier checks coverage independently in **vertex order**. For an
oriented edge from vertex 0 to vertex 1 of a cycle of length 2m+1, deleting
any of vertices 2, 4, …, 2m forces that edge. Advancing the edge by one
vertex rotates this set by one. The verifier intersects the sets for the
submitted pairs and checks that every possible singleton is covered by a
valid shortage. On a three-vertex cycle it also checks each column for a
permitted triple.
[Solver and verifier](../experiments/cnf_singleton_cycle.py).

## A bound shared by every rotation

A cycle of length 2m+1 must place exactly m pairs in distinct columns.
Let U be the union of columns permitting any cycle edge. For any subset
S of the forced path pairs, let N(S) be their possible columns. Every
model needs at least m + |S| distinct columns in the union of U and N(S).
A smaller union refutes all rotations with one witness.

After the first failed rotation the solver estimates how many forced pairs
can fit outside U by bipartite matching. If too few fit, the matching's
vertex cover gives a subset S for which the inequality fails. Verification
only needs the identities of S. It binds the cycle and paths to the raw
signed clauses, recovers their actual permission sets and counts the union.

In the 17-vertex pool control the cycle requires eight pairs. Nineteen
forced pairs compete with those eight for 26 columns. All 29 columns in
the formula permit some pair, but three columns are outside this subset's
union. Giving one cycle edge another column restores SAT. Rotation alone
needed a different Hall witness for each of the 17 positions. The shared
bound reduces combined work from 1,460,072 to 1,398,394 operations on that
source. Peak storage rises from 34,046 to 35,113 words.
[Controlled source edits](../experiments/measure_cnf_singleton_cycle.py).

## Coverage and cost

Each case has two million logical operations and 200,000 storage words for
discovery plus verification. Work includes stopped attempts. Cold work counts
verification of retained answers in a separate process. The five inherited
odd cycles are included in the inherited panel.

| Cases | Previous → current decisions | Previous → current work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited panel | 613 → 616 of 638 | 248,386,237 → 247,613,349 | 52,798,310 | 199,998 / 141,985 |
| Inherited odd cycles | 2 → 5 of 5 | 4,094,015 → 3,321,127 | 842,890 | 52,078 / 13,752 |
| Fresh cycles with contested edges | 2 → 5 of 5 | 4,397,940 → 2,820,976 | 936,968 | 35,020 / 31,885 |
| One-permission repairs | 2 → 5 of 5 | 3,922,859 → 3,338,722 | 842,935 | 52,214 / 13,752 |
| Shared-pool shortages | 2 → 5 of 5 | 5,337,329 → 2,795,115 | 921,593 | 35,113 / 31,697 |
| Shared-pool repairs | 2 → 5 of 5 | 5,306,333 → 3,319,802 | 841,270 | 52,306 / 13,752 |
| Chords preserving a shortage | 2 → 2 of 5 | 3,985,298 → 3,985,298 | 165,747 | 199,999 / 15,114 |
| Chords repairing a shortage | 2 → 2 of 5 | 4,333,817 → 4,333,817 | 58,616 | 199,999 / 3,552 |

Across 25 cycle comparisons, carrying resource assignments forward reduced
augmentation attempts from 2,108 to 636 with the shared pool bound disabled.
Both settings tried 117 positions. With assignment reuse enabled, skipping
positions already covered by a witness reduced positions tried from 203 to
117, and total work from 15,788,143 to 15,676,634. Adding the shared pool
bound reduced work further to 15,595,742. It replaced 65 rotation witnesses
with five pool witnesses across the five pool shortages. On the five
contested-edge shortages, attempting that bound increased combined work by
18,065 operations. Local witnesses still resolved those cases.

The checkpoint contains 351 verified SAT models and 289 UNSAT proofs. It
references 611 parent payloads and stores 29 payloads in 678,138 bytes.
Two runs reproduced the generated source bytes, proof bytes and logical
ledgers. Cold replay disables matching, rotation discovery and the pool test.
An independent enumeration of singleton positions and partner choices
confirmed all 30 fresh labels, including the open controls, and all ten new
cycle refutations. Regression tests compare 16,384 seven-cycle edits against
exhaustive row assignments and 5,120 pool configurations against every subset
of two forced pairs. They also check coverage near the wraparound above
vertex 63 and reject stale proofs after permission changes.
[Protocol](../experiments/results/cnf-singleton-cycle/protocol.json) ·
[Replay](../experiments/results/cnf-singleton-cycle/replay.json) ·
[Tests](../solver/test_cnf_singleton_cycle.py).

## Next gap

With a chord, deleting the singleton can leave several valid pairings.
Among the fresh controls, one chord lets a previously blocked demand use
the spare resource, while a different chord leaves the shortage intact.
The three larger SAT and three larger UNSAT cases all exhaust fallback
storage. The next experiment can split on whether the selected pairing
uses the chord. Omitting it recovers the odd-cycle case. Taking it fixes
one pair and leaves an odd path and an even path between the chord
endpoints, with the singleton on the odd path. Both branches must share
the same bound of two demands per column and retain their competition
for resources. The current benchmark leaves 22 inherited and six fresh
inputs open.
