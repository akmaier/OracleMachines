# Forgetting demands after their last sharing opportunity

All ten linked chains now have checked answers, up from seven. On the
five-block deficit, the certificate shrank from 217,076 to 4,497 bytes.
On the six-block SAT chain, the construction kept at most six states in
one layer and peaked at 16,271 logical words including the source check.
The preceding construction exceeded its 200,000-word budget on that input.
[Previous component tables](resource-components.md) ·
[Implementation and checker](../experiments/cnf_resource_frontier.py).

## Which occupancies can be forgotten?

A shared resource holding a group of k demands saves k − 1 slots. As in
the component construction, choose at most one group per resource and
use each demand in at most one group. The still-unassigned demands can be
placed singly on distinct unused resources if the total savings reach
the number of demands minus the number of resources.

Process one component's resources in a fixed order. The boundary after a
resource consists of demands that occur in a permitted pair both before
or at this resource and strictly after it. Two prefixes agreeing on which
boundary demands are occupied have exactly the same remaining group choices.
Every possible conflict with the prefix would involve one of those demands.
The table therefore retains the greatest gain for each occupied boundary
mask. For each allowed group, first check for conflicts with the preceding
mask, then add the gain and intersect the new occupancy with the next
boundary. Skipping the resource uses the same update with an empty group.
The final boundary is empty, so its single score is the component optimum.

The winning predecessor stores the actual group before projection. Reading
the predecessors backwards recovers a source model, including demands that
were forgotten. A deficit certificate gives the resource order, local
permitted pairs, upper bounds per layer and maps from each component to
its table. Equal local descriptions can reuse one table. The verifier
computes last uses from the submitted pairs, enumerates every move and
checks the bound inequality at its projected successor. It then verifies
each signed demand and every exclusion outside the submitted pair lists
against the source. This last step also permits replay on a stronger CNF.
SAT evidence is checked as an assignment against all source clauses.

A boundary of w demands admits at most 2^w states. The constructor compares
the canonical component order to a breadth-first order starting at a
resource farthest from the first canonical resource. It chooses the smaller
maximum boundary width and breaks ties by the sum. Both orders decide every inherited
chain with projection. On the six-block SAT chain, changing the order
reduces width from 14 to 6, peak layer size from 112 to 6, and attempted
transitions from 1,426 to 167. On the ten-block SAT ring and ladder, the
canonical order reaches the storage limit and the selected order finishes.

## Measurements from signed, unlabelled clauses

Each case has a shared budget of two million logical operations and
200,000 logical storage words for discovery and verification. Work includes
stopped attempts. The chain row below is a subset of the inherited row.

| Panel | Previous → current decisions | Previous → current work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited inputs | 307 → 310 of 320 | 67,023,035 → 65,446,772 | 6,399,824 | 169,452 / 141,985 |
| Inherited chains | 7 → 10 of 10 | 3,070,438 → 1,660,567 | 505,611 | 16,271 / 13,234 |
| New rings | 2 → 8 of 8 | 5,781,545 → 6,511,814 | 2,001,430 | 42,932 / 34,610 |
| New ladders | 2 → 8 of 8 | 6,221,913 → 6,580,767 | 2,007,164 | 60,263 / 35,013 |
| New dense interactions | 2 → 6 of 8 | 7,848,817 → 7,275,983 | 969,984 | 199,993 / 29,559 |
| New single-resource choices | 6 → 8 of 10 | 1,986,913 → 2,628,503 | 560,798 | 199,995 / 104,481 |

The 34 new controls move from 12 to 30 verified answers. Their combined
work rises from 21,839,188 to 22,997,067 operations. On all 354 inputs
the construction preserves every previous decision. A separate process
verified all 340 answers with discovery disabled. It used 11,939,200
logical operations. The checkpoint retains 54 new payloads in 1,016,161
bytes of JSON and reuses 286 parent payloads. Build including comparison
runs took 7.95 seconds and peaked at 175,833,088 bytes of process RSS.
Cold replay took 0.857 seconds and peaked at 173,686,784 bytes.
A second construction reproduced the source bytes, proof bytes and
logical ledgers. Exhaustive tests compare both orders against direct
packing on 4,096 three-resource configurations and compare 512 edited
signed formulas against all row assignments.
[Protocol](../experiments/results/cnf-resource-frontier/protocol.json) ·
[Build and order comparisons](../experiments/results/cnf-resource-frontier/build.json) ·
[Cold replay](../experiments/results/cnf-resource-frontier/replay.json) ·
[Tests](../solver/test_cnf_resource_frontier.py).

## What the four new misses isolate

Each ring, ladder and dense block has six demands and three resources.
The first resource offers AB or CD, the second offers local EF or AB in
one of its destination blocks, and the third offers EF. Every resource
must serve two demands to fill the rectangle. CD forces the first resource,
and the third takes EF. The flexible resources must therefore cover every
destination AB once. A ring permits the current and next destinations.
The ladder also permits the other block in each consecutive pair, and
the dense case permits every destination. The unedited controls allow the
identity assignment. The deficit edit leaves the first two destinations
with a single common supplier and forces a shortage. At ten dense blocks,
the SAT construction exceeds storage with a boundary of 22 demands.
The deficit construction finishes, then exhausts the shared work budget
during verification.

Every distinct permitted demand pair in these blocks is disjoint from the
others. This suggests an exact bipartite matching between pair types and
the resources that can serve them. Each match saves one slot and every
possible shared use gives one such match. Recognizing this condition and
checking both a matching and its upper bound on the raw source is the
next experiment. A boundary control should introduce two unequal pairs
sharing one demand.

The private-choice controls isolate a different cost. One resource can take
at most one demand from each of q disjoint forbidden pairs. It has 3^q
compatible subsets including empty and singleton choices. Two other
resources each support a disjoint triangle. All boundaries are empty.
The maximum total gain is (q − 1) + 2 + 2 = q + 3. With 2q + 6 demands,
q + 3 resources suffice and q + 2 give a deficit. Both verdicts close at
q = 9. At q = 11, materializing the groups exhausts storage on both.
Factoring the exclusion graph of a private resource could produce its
maximum and a checkable bound without listing all subsets.

The inherited gaps are nine fixed source-only inputs and the six-pentagon
control. Their existing evidence and the full 171-input historical
portfolio remain available in the parent checkpoints.
