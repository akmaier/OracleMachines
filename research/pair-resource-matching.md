# Matching disjoint demand pairs to resources

Both ten-block dense inputs now have verified answers from their signed
clauses. The SAT assignment used 55,262 logical storage words to construct
and check, and the UNSAT proof used 39,122. The previous frontier table
exhausted storage on the first input and the shared work budget on the
second. The same reduction decides 16 of 20 new inputs with a known
matching shortage or just enough capacity. The previous solver decided four.
[Previous frontier tables](resource-frontier.md) ·
[Implementation and checker](../experiments/cnf_pair_resource_matching.py).

## The reduction

In a rectangle with d demands and r resources, collect all pairs of demands
that can share at least one resource. If each demand has at most one partner
in this union, each resource can serve at most two demands. Form a bipartite
graph with one vertex per distinct demand pair on the left and one per
resource on the right. Join a pair to every resource on which it is allowed.

Each model, after choosing one true literal per demand, gives a matching
of its double uses. Conversely, every matching of size m places 2m distinct
demands on m resources. The remaining d − 2m demands fit singly on r − m
unused resources exactly when m ≥ d − r. Thus maximum matching gives the
exact savings. The number of pairs is at most half the number of demands,
even when the same pair occurs on every resource. Building the graph and
finding a matching take polynomial time in the explicit rectangle input.

The implementation reuses the signed-rectangle recognizer and its permitted
pair lists. It checks the partner condition once per pair occurrence, then
uses the existing augmenting-path search. It stops early when enough pairs
have been matched for a model. A failed partner check returns the recovered
layout to the frontier solver. Inputs outside the existing recognizer
continue through the previous source policy. The mathematical criterion also
applies to a supplied rectangle whose shape takes a different recognition
route in the implementation.

## Why an ordinary capacity proof suffices

If a maximum matching falls short, follow alternating paths from unmatched
pair vertices. The unreached pair vertices L and reached resources R cover
every edge. Each matched edge contributes exactly one endpoint to this cover,
and unmatched vertices contribute none. Hence |L| + |R| equals the matching
size and d − |L| exceeds r + |R|.

Remove one demand from each pair in L. Each uncovered resource can now
serve at most one remaining demand because every permitted pair on that
resource had a removed endpoint. On each covered resource, split the
remaining literals into two groups, separating the endpoints of every
remaining pair. This works simultaneously because the pairs are disjoint.
The result is a subset of source demands and a partition of their literals
into fewer groups, each certified by binary exclusions. It has the existing
capacity proof format and can transfer under additions of clauses.

The streaming checker indexes the submitted groups and records which
within-group exclusions still need source support. A binary source clause
clears at most one such obligation. Complementary literals in a group
already exclude each other. The checker also verifies the demand clauses
and the partition. All 30 matching-derived refutations were independently
accepted by the original capacity checker. A SAT witness is checked on
every raw source clause.

## Measurements

Every input receives two million logical operations and 200,000 storage
words for recognition, construction and checking combined. Build work
includes stopped attempts. Cold work counts verification on decided cases.
The dense row is included in the inherited total.

| Panel | Previous → current decisions | Previous → current build work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited inputs | 340 → 342 of 354 | 88,443,839 → 85,405,041 | 10,681,389 | 199,995 / 141,985 |
| Inherited dense blocks | 6 → 8 of 8 | 7,275,983 → 6,069,407 | 1,531,246 | 55,262 / 19,337 |
| New disjoint-pair Hall controls | 4 → 16 of 20 | 25,414,930 → 18,877,306 | 2,966,026 | 79,268 / 26,429 |
| New overlapping pairs | 4 → 4 of 12 | 7,924,638 → 7,925,569 | 78,666 | 200,000 / 8,127 |

The ten-block SAT case used 1,913,069 operations including the raw assignment
check. Its UNSAT neighbor used 1,437,288 operations and a 15,374-byte proof
payload including its source digest. Neither case constructed a frontier
layer. Across all 386 inputs, 362 answers replayed in a separate process
with discovery disabled. All 348 previous decisions were preserved in this
comparison, including the previous solver's eight answers on the fresh
controls. The fixed source-only corpus remains at 162 of 171.

The checkpoint reuses 310 parent payloads and retains 52 new ones in
1,156,100 bytes of JSON. Build including comparison runs took 8.86 seconds
with peak process RSS of 228,130,816 bytes. Replay including the extra
original-checker pass took 1.99 seconds with peak RSS of 228,130,816 bytes.
The measured cold work excludes that additional compatibility pass.
A second run reproduced all logical ledgers, generated source bytes and
retained proof bytes. Exhaustive tests compare all 512 three-pair,
three-resource support graphs at five thresholds against direct enumeration
and check every corresponding signed CNF verdict.
[Protocol](../experiments/results/cnf-pair-resource-matching/protocol.json) ·
[Measurements](../experiments/results/cnf-pair-resource-matching/build.json) ·
[Cold replay](../experiments/results/cnf-pair-resource-matching/replay.json) ·
[Tests](../solver/test_cnf_pair_resource_matching.py).

## Where the reduction stops

The Hall controls have p pair types, two additional single demands and
p + 2 + s resources, with slack s equal to zero or two. The first k = p/2
types can use only k − t resources. Every other type can use all of the
first p resources. The largest matching therefore has size p − t. Setting
t to s or s + 1 gives adjacent SAT and UNSAT cases. All cases through
p = 28 close. At p = 32 all four reach the work limit. Both UNSAT cores
are constructed before checking stops. Both SAT runs find enough matches
and stop at the work charge for constructing the source assignment. This
is a cost of the current explicit-CNF implementation.

The overlap controls give one row a second sharing partner. There are p
resources and 2p demands. One of the usual disjoint pairs is replaced by a
pair touching the first one. A perfect matching of pair *types* to resources
still exists, but one demand cannot double anywhere. With every resource
needing two occupants, the input is UNSAT. Restoring the original pair on
its own resource permits a model. Both verdicts close through p = 8 using
the fallback. At p = 12, 16, 20 and 24, both exceed the frontier storage
budget.

The next experiment can branch on the exceptional pair in these triangle-free
columns. Forbid that pair everywhere in one branch. In the other, retain its
resource options and forbid every unequal pair sharing either endpoint.
Any assignment choosing the exceptional pair falls in the second branch,
and any assignment omitting it falls in the first, after selecting one
literal per demand. In these controls both branches restore disjoint pair
types. An UNSAT certificate would need to bind this split to the current
source and check both branches. The two earlier private-resource misses,
the six-pentagon control and nine fixed source-only misses remain open.
