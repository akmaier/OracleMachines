# Two matchings for a residual even cycle

Trying the two alternating pairings closes all six open cases from the
previous cycle experiment. Across all ten inherited cycle inputs, logical
work falls from 8,231,589 to 5,635,762 operations, including verification.
Peak storage falls from 199,992 to 52,212 words. The policy also closes
all 18 new simple-cycle controls, including repairs that require moving
an already matched pair to a different resource.
[Previous saturation experiment](forced-partners.md) ·
[Solver and certificate checker](../experiments/cnf_alternating_cycle.py).

## Reduction and reuse

In a rectangle with twice as many demands as resources, triangle-free
sharing permissions on each resource force every resource to take two
demands. A demand with just one remaining partner therefore forces that
pair. After removing the endpoints of all such pairs, consider the union
of the permitted pairs on the remaining demands. If this union is one
simple even cycle, pairing one vertex with its clockwise or counterclockwise
neighbor determines every other pair in alternation. These two possibilities
cover every complete assignment.

For each choice, put all its pairs and all previously forced pairs on one
side of a bipartite graph. Each pair is adjacent to every resource on
which it can occur. A matching that covers all pairs gives a complete
assignment to the original rectangle. If a partial matching already
covers the forced pairs, copy it for each branch and extend it by
augmenting paths. The resources in the copied matching remain available
for reassignment through those paths. One control puts a forced pair
initially on resource 0. The only feasible cycle pairing needs that
resource. The second branch moves the forced pair to resource 4 and
produces a checked model.

For an unsuccessful branch, the first pair whose addition fails already
yields a shortage among the pairs processed so far. The alternating search
identifies a subset of pairs whose union of supporting resources has
smaller cardinality. A shortage among the common forced pairs alone
also suffices for the earlier forced-partner certificate.

## Verifying the evidence

SAT uses a complete assignment checked against every source clause.
For a two-branch refutation the verifier reads the signed demand rows
and binary exclusions once. It checks the occupancy bound, the forced
prefix and the submitted cyclic order. Each forced leaf may have only
its stated partner among the demands still live at its removal. Every
residual permission must link cyclic neighbors. A stronger source may
remove more cycle edges, in which case every possible pairing still
belongs to one of the two branches. An extra chord invalidates that
coverage argument.

The proof lists a Hall-deficient subset for each branch. The verifier
resolves the subset indices against that branch's forced and alternating
pairs, recovers their supporting resources from the original clauses,
and checks the strict shortage. For the largest inherited UNSAT cycle,
the payload including its source digest is 12,095 bytes. It takes 427,836
logical operations and 30,140 words to check cold.

The test suite checks the cycle walk on all 32,768 labelled six-vertex
graphs and both branch pairings for each of the 60 accepted graphs.
On 4,096 distinct resource assignments to the edges of a six-cycle it
checks verdicts against exhaustive enumeration of the six demands'
choices. Other tests modify the forced trace, the cycle, a branch's
Hall subset and the source clauses.
[Tests](../solver/test_cnf_alternating_cycle.py).

## Measurements

Each input receives two million logical operations and 200,000 storage
words for recognition, construction and verification together. Stopped
attempts contribute to build work. Cold work covers checking the
retained answers in a fresh process. The ten inherited cycles form a
subset of the inherited panel.

| Panel | Previous → current decisions | Previous → current build work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited inputs | 465 → 471 of 493 | 167,032,949 → 164,437,122 | 29,004,293 | 199,998 / 141,985 |
| Inherited even cycles | 4 → 10 of 10 | 8,231,589 → 5,635,762 | 1,618,518 | 52,212 / 30,140 |
| New single cycles | 6 → 18 of 18 | 14,185,495 → 8,959,287 | 2,448,922 | 50,102 / 28,120 |
| New cycles with one chord | 4 → 4 of 12 | 9,488,492 → 9,489,520 | 166,998 | 199,995 / 12,774 |
| New coupled cycles | 4 → 4 of 12 | 10,506,469 → 10,508,085 | 221,578 | 200,000 / 14,698 |

Across the 28 single-cycle inputs, the preceding policy spent 22,417,084
operations and settled ten cases. The new policy settled all 28.
Rebuilding the forced matching for each branch took 14,653,149 operations
and 751 augmenting-path searches. Sharing the forced matching took
14,595,049 operations and 531 searches across the same 45 branches.
That saves 29.3% of the searches and 0.40% of total work compared with
rebuilding. Both settings produced identical retained evidence.

Across all 535 inputs, 497 answers replayed, up from 479. Every previous
decision was preserved. The checkpoint reuses 461 parent payloads and
stores 36 new ones in 777,252 bytes. Two runs reproduced the generated
CNFs, proofs and logical ledgers. Cold replay disables layout discovery,
cycle tracing, matching search and frontier optimization. An independent
implementation enumerates perfect demand pairings and tests whether their
pairs can occupy distinct resources. It confirms all eleven cycle refutations
and all 42 fresh control labels. For the controls it uses the generator's
cell map and includes the budget stops.
[Protocol](../experiments/results/cnf-alternating-cycle/protocol.json) ·
[Build and reuse comparisons](../experiments/results/cnf-alternating-cycle/build.json) ·
[Cold replay](../experiments/results/cnf-alternating-cycle/replay.json).

## Where two branches stop covering the source

The new controls place a six-cycle beside a dense block of 4 to 24 forced
pairs. In the collision case, two edges of each alternating pairing compete
for the same resource. Repairing either pairing gives a satisfiable
neighbor. Adding a chord between opposite vertices gives a third pairing.
On one satisfiable control this is the only feasible pairing. Adding a
second demand cycle instead gives four combinations. The cycles share a
resource, and choices that work for each in isolation can collide when
combined.

All eight larger chord controls and all eight larger coupled-cycle
controls exceed the frontier storage limit. The next experiment can
branch on one live demand's possible partners, resume leaf removal, and
share the matching of previously forced pairs. Completeness then requires
checking every available partner at each split. The small number of
pairings observed here is specific to these controls.
[Control construction](../experiments/measure_cnf_alternating_cycle.py).
