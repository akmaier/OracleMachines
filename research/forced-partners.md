# Forced partners at double occupancy

Requiring each demand to have a partner settles all eight previously open
bridge cases. On the full 12-case bridge panel, verified decisions rise
from 4 to 12, logical work falls by 33.1%, and peak storage falls from
199,999 to 52,850 words. At the largest size the added bridge is a legal
sharing option in the input, but no complete assignment can use it.
[Previous bridge construction](component-matching.md) ·
[Solver and verifier](../experiments/cnf_forced_partners.py).

## When a partner is forced

In a recovered rectangle with d demands and r resources, choose one true
literal per demand in any satisfying assignment. If the permitted pairs on
each resource form a triangle-free graph, at most two of these choices can
use any one resource. At d = 2r, each resource must receive exactly two.
The chosen pairs therefore form a perfect matching of the demands. Each
pair must be assigned a distinct resource that permits it.

In the union of the resource graphs, a demand with a single neighbor must
take that partner. Remove both demands and keep all the resources available
until the partners have been determined. A new demand can now have a unique
neighbor. If a remaining demand has no neighbor, the rectangle is
unsatisfiable. A set of already forced pairs with too few supporting
resources also suffices for UNSAT, even if the remaining partners are
ambiguous. When peeling covers every demand, one bipartite matching
between those pairs and their supporting resources settles the rectangle.

The solver tries this reduction after its whole-rectangle disjoint-pair
and single-conflict matching rules. It declines when there is slack or
a triangle. If forced pairs match but some partners remain ambiguous,
the existing component or frontier calculation handles the source under
the remaining budget.

## What the proof checks

For SAT the retained assignment must satisfy every original clause.
For UNSAT the evidence retains the signed demand matrix, an ordered
list of forced pairs, and either a stranded row or a Hall-deficient
subset of that list. From the raw source clauses the verifier checks
the demand rows and constructs the permitted pairs for each resource.
It rejects a permitted triangle, even on a resource outside the claimed
shortage. At each step it checks that the proposed leaf has no other
live partner. For a Hall subset, the verifier counts the union of its
supporting resources directly. The deficit must be strict.

This argument also verifies a refutation against a stronger source.
Extra exclusions may remove a claimed partner. Under the assumption
that a model exists, the leaf still must take that partner, since it
has no alternative. The verifier never needs to add a permission that
the stronger source forbids.

Cold replay disables layout discovery, leaf peeling and augmenting paths.
An independent calculation on each of the 30 forced-partner refutations
recovers pair permissions from the normalized raw clauses, enumerates
perfect demand pairings and tests their resource assignments. The unit
tests compare peeling with every perfect matching on all 32,768 labelled
six-vertex graphs. They also compare decisions on 2,048 signed CNFs with
an exhaustive row-assignment oracle.
[Cold replay](../experiments/results/cnf-forced-partners/replay.json) ·
[Tests](../solver/test_cnf_forced_partners.py).

## Measurements

Each input receives two million logical operations and 200,000 storage
words for discovery, construction and verification combined. Build work
includes attempts that stopped. Cold work counts verification on retained
answers. The 12 bridge cases are included in the inherited panel.

| Panel | Previous → current decisions | Previous → current build work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited | 434 → 442 of 458 | 145,861,250 → 142,410,211 | 24,842,789 | 199,998 / 141,985 |
| Inherited bridges | 4 → 12 of 12 | 9,875,178 → 6,610,258 | 1,890,868 | 52,850 / 29,928 |
| New even paths | 4 → 10 of 10 | 8,392,358 → 5,614,058 | 1,610,763 | 51,509 / 29,926 |
| New odd path fragments | 2 → 5 of 5 | 4,213,510 → 2,528,351 | 837,328 | 30,362 / 29,920 |
| New paths with one spare slot | 2 → 2 of 5 | 4,084,606 → 4,084,606 | 45,378 | 199,997 / 3,128 |
| New paths with a permitted triple | 2 → 2 of 5 | 4,160,172 → 4,164,134 | 49,517 | 199,992 / 3,232 |
| New even cycles | 4 → 4 of 10 | 8,164,049 → 8,231,589 | 201,476 | 199,992 / 14,078 |

Across all 493 inputs, 465 answers passed cold replay, up from 448 under
the preceding policy. Every previous decision was preserved. The new
route supplied 31 models, 25 Hall shortages and five stranded demands.
The checkpoint reuses 416 parent payloads and stores 49 new ones in
795,399 bytes. An independent run reproduced the source bytes, proof
bytes and logical ledgers. On the largest inherited UNSAT bridge all 28
partners are forced. Four of those pairs have only three supporting
resources. The 12,079-byte payload including its source digest takes
424,984 logical operations to verify cold.
[Protocol](../experiments/results/cnf-forced-partners/protocol.json) ·
[Build ledger](../experiments/results/cnf-forced-partners/build.json) ·
[Measurement code](../experiments/measure_cnf_forced_partners.py).

## What the control edits show

The 35 new inputs combine a dense set of disjoint pair types with a
demand path on 8 to 16 vertices. An interior path edge can use a dense
resource. Every resource, including the final one, permits at least one
pair. On an even path the endpoints force alternating edges inwards.
Making the last two forced pairs compete for a resource yields UNSAT.
Giving the last pair a separate option restores SAT. Deleting an internal
matching edge instead leaves two odd paths, and peeling strands a demand.

Two edits let the colliding instance satisfy the original clauses.
Removing its final demand allows a singleton on the last resource.
Adding one pair permission creates a triple on the contested resource,
leaving a different demand free to use the last resource singly.
Direct assignments check all ten such control labels. For the other
25 controls, enumerating perfect pairings and testing their resource
assignments independently confirms their labels. These checks use the
known control matrix and are outside the measured source-only procedure.

Closing the path into a simple even cycle gives two alternating choices.
In the collision variant, one choice makes the last two outer pairs
compete and the other makes the closing pair compete with the last
interior pair. Moving the closing pair to the last resource repairs the
second choice. The six larger cycle cases still exhaust storage, as do
the three larger slack and three larger triple controls. The next
experiment can retain the forced pairs, extend their resource matching
with each of the two cycle pairings, and check a shortage in both
branches when neither can be assigned.
