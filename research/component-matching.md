# Composing matching and frontier optima

Choosing a method separately for each sharing component closes the four
previously open inputs with two independent overlaps. On all ten such
inputs, total work falls from 5,889,994 to 2,148,428 logical operations.
The largest SAT case peaks at 33,492 storage words and its UNSAT neighbor
at 25,832. Both previously exceeded the 200,000-word storage budget.
[Previous single-pair split](pair-resource-split.md) ·
[Implementation and checker](../experiments/cnf_component_matching.py).

## Which work can be done separately?

A demand and a resource are connected when the demand occurs in a pair
permitted on that resource. Each connected component contains every row
and resource involved in its sharing options. Within one component,
choose disjoint groups on distinct resources. A group of m ≥ 2 demands
saves m − 1 slots. If the maximum saving in component C is g(C), the
rectangle with d demands and r resources is satisfiable exactly when
r + Σ g(C) ≥ d.

Choosing one true literal per demand in any model gives local packings.
Conversely, their chosen groups have disjoint demands and resources
across components. If these groups cover M demands on K resources, they
save M − K slots. The remaining d − M demands fit singly on unused
resources when the displayed inequality holds. A singleton can use an
unused resource belonging to a different component.

The source policy retains the established whole-rectangle matching and
single-pair split when either applies. Otherwise it separates independent
components and chooses a local algorithm.

| Permitted demand pairs in the component | Local calculation | Upper-bound evidence |
| --- | --- | --- |
| Distinct pair types have disjoint endpoints | Maximum bipartite matching between pairs and supporting resources | One vertex cover |
| Deleting one pair restores disjointness | Two matching branches sharing their initial matching | A cover for each branch |
| Other sharing graphs, including possible triples | Projected occupancy table with witness predecessors | Upper bounds for every reachable transition |

Each local method supplies a packing attaining its upper bound. Repeated
components reuse a calculation when their complete local pair lists and
dimensions agree after relabelling. The source maps are stored separately.
The global SAT witness assigns also the singly placed demands and is
checked directly on every source clause.

## Certifying a sum of optima

For each distinct local template the deficit verifier checks the chosen
groups for disjointness and pairwise compatibility on their resources.
It verifies the matching covers or the frontier layers and requires the
upper bound to equal the exhibited gain. A two-branch cover must cover a
common type's incidences in both branches. A frontier bound must cover
every permitted clique, including groups smaller than a maximal clique.

The verifier checks that the block maps are disjoint in both demands and
resources. It reads the raw clauses to establish the signed demand rows
and every required exclusion outside the mapped local permissions. This
also checks cross-component pairs and any resources left for single use.
Only a strict deficit after summing the mapped upper bounds certifies UNSAT.
Adding clauses preserves such an upper bound. On a strengthened source
the exhibited packing still certifies the optimum of the recorded
relaxation and can cease to be feasible on the stronger input.

As a second check on the frozen inputs, an independent implementation
recovers permitted pairs by looking up all binary exclusions in the
normalized original CNF. It compares those permissions with every mapped
block and checks its packing. It enumerates compatible groups and searches
for a better packing, pruning by remaining resource capacity and the
number of available demands. This independently confirmed 91 local optima
across 28 composed refutations with discovery disabled.
[Cold replay](../experiments/results/cnf-component-matching/replay.json) ·
[Independent reference calculation](../experiments/measure_cnf_component_matching.py).

## Measurements

Each input receives two million logical operations and 200,000 storage
words for recognition, construction and verification combined. Build work
includes stopped attempts. Cold work covers the measured verifier on
decided inputs. The two-overlap row is part of the inherited total.

| Panel | Previous → current decisions | Previous → current build work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited inputs | 400 → 404 of 420 | 124,732,621 → 120,981,309 | 18,830,873 | 199,998 / 141,985 |
| Inherited independent overlaps | 6 → 10 of 10 | 5,889,994 → 2,148,428 | 603,704 | 33,492 / 18,873 |
| New separate, competing or repaired resource | 6 → 18 of 18 | 14,735,786 → 10,370,301 | 2,807,418 | 66,179 / 36,612 |
| New bridge to the dense component | 4 → 4 of 12 | 9,851,000 → 9,875,178 | 181,010 | 199,999 / 13,093 |
| New mixtures of all three methods | 4 → 8 of 8 | 7,222,098 → 4,634,462 | 1,327,876 | 47,174 / 27,847 |

On the 48 inherited and fresh controls compared with template reuse
disabled, reusing 23 repeated templates reduced two-branch compilations
from 62 to 39. Total work fell from 27,035,482 to 27,028,369 operations.
On the eight mixed controls alone, 18 hits reduced two-branch compilations
from 30 to 12. On the largest inherited UNSAT case, the 8,868-byte payload
including its source digest took 160,830 logical operations to verify cold.

Across all 458 inputs, 434 answers replayed in a separate process. Every
previous decision was preserved. The checkpoint retains 53 new payloads
in 1,079,305 bytes of JSON and reuses 381 parent payloads. Build including
comparison runs took 12.32 seconds and peaked at 229,457,920 bytes of
process RSS. Replay including the extra reference calculation took 2.86
seconds and peaked at 235,012,096 bytes. The reference calculation is
excluded from the cold logical work column. A second run reproduced the
generated source bytes, retained proof bytes and logical ledgers. Tests
compare exact local optima on 4,096 three-resource configurations against
direct enumeration, and 512 signed formulas against every row assignment.
[Protocol](../experiments/results/cnf-component-matching/protocol.json) ·
[Build and reuse comparisons](../experiments/results/cnf-component-matching/build.json) ·
[Tests](../solver/test_cnf_component_matching.py).

## What the bridge changes

The shared-resource controls place a dense block of k disjoint pair
types beside two four-demand paths. At saturation each path must use
its outer pairs AB and CD. With separate spare resources both paths fit.
Moving one CD option onto the other path's spare makes the two paths
compete. Giving CD another option repairs the shortage. With k = 24,
the deficit construction handles the dense component by matching and
attempts only 25 frontier transitions for the joined small component.

Adding the first path's middle pair BC as an option on one dense resource
joins all three components. Both outcomes reach the storage limit for
k = 12, 16, 20 and 24. Across these eight signed sources every resource
is triangle-free, d = 2r and each demand must share. A degree-one demand
forces its only partner. For k = 24, 28 such forced pair types cover all
56 demands, leaving the two middle pair types unusable. The smaller open
controls have the same structure. A source-checked forced-partner rule
could remove the bridge while preserving each forced pair's resource
choices. Testing that rule with spare capacity and allowed triples is
the next coverage experiment.

The other open inputs are nine fixed source-only cases, the six-pentagon
control, two private-resource storage stops and four large disjoint-pair
work stops.
