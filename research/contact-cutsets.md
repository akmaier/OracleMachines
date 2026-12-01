# Certifying private-column occupancy with three contact rows

The solver now decides all nine previously open signed inputs with three
contacts on each of two odd cycles. Their answers depend on where the
contacts lie. On two 15-cycles, excluding all nine cross pairs allows
14 occupants when the contacts are spaced and 13 when they are consecutive.
Removing one cross exclusion from the consecutive case restores the
fourteenth place. The solver discovers these capacities from the clauses.

| Consecutive contacts, two 15-cycles | Answer | Discovery work | Check work | Peak logical words |
| --- | --- | ---: | ---: | ---: |
| Exact threshold | SAT | 349,647 | 115,578 | 23,176 |
| One column short | UNSAT | 262,714 | 172,917 | 18,780 |
| Same shortage with one cross exclusion removed | SAT | 332,343 | 109,611 | 22,091 |

The middle proof bounds 36 demands by 35 places. Deleting the single
cross exclusion causes its cold replay to fail. The repaired formula has
a full model that satisfies every original demand and surviving exclusion.
[Per-input evidence and costs](../experiments/results/cnf-contact-cutsets/build.json).

## From clauses to an exact capacity

In a recovered column, put an edge between two rows when the signed
binary clause forbids both choices. A legal placement is an independent
set. Search for a set of at most three rows whose deletion leaves degree
at most two. Whenever a surviving vertex has at least three neighbors,
every valid deletion must hit the vertex or one of three chosen neighbors.
Branch on those four possibilities. At depth three this takes at most
85 search nodes per support.

For a discovered cut, try each independent subset of its rows as the
occupied contacts. Remove the other contacts and the neighbors of all
occupied contacts. Each residual component is a path or a cycle. On a
path of order $m$, alternating vertices attain $\lceil m/2\rceil$. On a
cycle they attain $\lfloor m/2\rfloor$ with the last vertex dropped
when its inclusion would close an odd cycle. Add the occupied contacts
and take the largest of at most eight results. This handles a missing
cross exclusion without a separate recognition rule. It also works when
three contacts meet five on the opposite side.

The packing gives a complete rectangle decision when sharing supports
of different columns are disjoint. With $w$ columns and private maxima
$\alpha_j$, the capacity is $w+\sum_j(\alpha_j-1)$ over the sharing columns.
Each packed row belongs to just one such support. After those rows are
placed, the solver can put each remaining row alone in an unused column
when the capacity reaches the demand count. The full model checker then
checks every input clause.

For a deficit the certificate gives demand clauses, exclusive groups,
and for each sharing column its signed vertices, exclusion edges and cut.
The cold checker verifies those edges against the source. It also verifies
that outside rows conflict with each other and all sharing rows in the
column. It calculates the upper bound independently, by counting the
vertices and degrees of residual components under each admissible assignment.
Locally numbered bit masks track which required exclusions still need a
source clause. Extra source exclusions can only strengthen the bound.
[Discovery and checker](../experiments/cnf_contact_cutsets.py).

## Coverage and the next gap

| Fresh signed controls | Previous portfolio | With contact cuts |
| --- | ---: | ---: |
| Three consecutive contacts opposite three separated contacts | 6/9 | 9/9 |
| Three consecutive contacts opposite five consecutive contacts | 6/9 | 9/9 |
| Four consecutive contacts on both sides | 6/9 | 6/9 |

Each family uses two cycles of length 7, 11 or 15 and compares the exact
threshold, a one-column shortage and a repair that removes one clause.
An independent maximum-independent-set search read the signed exclusions
and confirmed all 27 labels. Exhaustive tests on all 1,024 labeled simple
graphs of order five compared cut discovery to every possible deletion
and both capacity calculations to every independent set.

Cold replay verified **912 of 930 inputs** (522 SAT and 390 UNSAT).
All 879 earlier answers survived, and 871 proofs were reused byte for
byte. Across those 879 inputs the median work increased by 40 logical
operations and total work decreased by 1,620,936. The checkpoint stores
41 new payloads in 622,346 bytes. A second
build and cold replay reproduced the compressed sources, proof bytes
and logical ledgers.
[Measurement](../experiments/measure_cnf_contact_cutsets.py) ·
[Tests](../solver/test_cnf_contact_cutsets.py) ·
[Checkpoint](../experiments/results/cnf-contact-cutsets/checkpoint.json) ·
[Cold replay](../experiments/results/cnf-contact-cutsets/replay.json).

Eighteen inputs remain open within budget. Fifteen predate the
three-contact experiment. The three fresh stops join two 15-cycles
through four contacts on each side. Even with one cross edge removed,
deleting three vertices leaves a vertex of degree at least three
among the contacts. Removing all four contacts on either side suffices.
The existing fallback reaches the 200,000-word storage limit.

The next experiment can exploit the complete bipartite graph between
the two contact sets. Any placement must omit one whole side's contact
set. This gives two path-and-cycle calculations even as the sets grow.
With one cross exclusion missing, a third case can occupy both endpoints
and omit all other contacts on either side. The remaining gap is to
recognize the two sides from the clauses and verify this composition on
the threshold, shortage and repaired inputs under the same budgets.
