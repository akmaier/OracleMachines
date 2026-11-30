# Exact savings from independent demand–resource components

All twelve unresolved resource interactions from the preceding checkpoint
now have verified answers. Six involved disjoint demand pairs competing for
one resource. Six involved three demands sharing one resource. Source-only
coverage on the 294 inherited inputs rises from 272 to 284. On 26 fresh
inputs it rises from two to 23. The three fresh misses are linked chains
whose state tables exceed the storage budget.
[Previous star criterion](star-resources.md) · [Implementation and checker](../experiments/cnf_resource_components.py).

## Decomposition and recognition

Make a bipartite graph on demands and resources. Join a resource to a demand
if the demand can share it with at least one other demand. A compatible set
of k ≥ 2 demands on one resource saves k − 1 slots. Select disjoint groups
on distinct resources within each component. The rectangle is satisfiable
exactly when the number of resources plus the sum of the component maximum
savings reaches the number of demands.

Indeed, choosing one true literal per row in any model gives such a packing.
Conversely, a packing serving m rows on k resources saves m − k slots.
If its savings reach the threshold, the remaining rows fit singly on
distinct unused resources. These singleton assignments can cross component
boundaries. This last step is essential because the sharing graph omits
every row and column that offers no double use.

The source policy recovers signed disjoint demand clauses and joins the
two choices in each binary exclusion. The new route requires each resulting
exclusion component to meet every demand exactly once. Within a recovered
column, missing exclusions give its entire graph of permitted pairs.
Disconnected exclusion columns, ordinary graph-coloring encodings with
identical columns, star-only inputs, and inputs with at most two columns
containing multiple permitted pairs retain the preceding routes. Other
CNFs continue through the existing bounded fallback. The component identity
itself applies whenever a valid rectangle is known.

## Construction and independent checking

For each resource, enumerate every clique of at least two demands in its
permitted-pair graph. Keeping smaller cliques matters. If two resources
respectively admit ABCD and CDEF, one can take AB and the other CDEF.
The two full groups cannot be selected together.

Within a component, process resources in order. A table maps the occupied
row mask to the greatest savings attained so far. Skip the next resource
or add a compatible group disjoint from the mask. Only the greatest score
per resulting mask matters. Backtracking the layers supplies a model for
a feasible rectangle. With b participating demands, each layer has at
most 2^b masks. Both the feasible groups and the state table can grow
exponentially in a large component.

To reuse a table, first group rows by their degrees on each incident
resource and the number of permitted pairs on that resource. Try the
row orders within tied groups when there are at most 24 combinations.
Otherwise retain a deterministic order within the ties. Sort the local
resource descriptions. A cache hit requires equality of the complete
local pair lists and the row count. The ordering limit can miss a reuse
opportunity. Every hit has an explicit mapping back to the source.

For UNSAT the certificate stores those maps and the upper-bound layers.
The verifier reads the signed clauses again and checks that every permitted
pair and its resource belong to one submitted component. It independently
enumerates compatible groups. Starting at the empty mask with bound zero,
every skip and occupied-group transition must reach a submitted state
whose bound covers the prior bound plus the gain. By induction the largest
terminal bound covers the component optimum. The sum must certify a strict
deficit. Identical bound obligations can be checked once. A SAT certificate
is a full assignment verified directly on the raw CNF.

## Measurements

The procedures receive unlabelled signed clauses and share a per-input
budget of two million logical operations and 200,000 logical storage
words across discovery and checking. Build work includes stopped attempts.
Cold work includes only certified cases.

| Panel | Previous → current decisions | Previous → current build work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited fixed corpus | 162 → 162 of 171 | 47,803,193 → 48,387,602 | 1,844,470 | 51,120 / 20,897 |
| Inherited pair conflicts | 0 → 6 of 6 | 11,368,832 → 343,320 | 116,829 | 6,166 / 4,907 |
| Inherited three-way sharing | 0 → 6 of 6 | 11,980,505 → 241,154 | 78,805 | 5,157 / 3,996 |
| New independent blocks | 0 → 10 of 10 | 11,609,022 → 1,763,167 | 603,931 | 14,342 / 11,650 |
| New linked chains | 1 → 7 of 10 | 10,109,681 → 3,070,438 | 508,007 | 196,266 / 137,302 |
| New overlapping four-demand groups | 1 → 6 of 6 | 10,618,451 → 261,432 | 88,745 | 5,859 / 4,551 |

On the pair-conflict panel, 34 component occurrences produced 21 table
hits. One global table tried 22,585 group transitions across the six inputs.
Factoring tried 151 without reuse and 67 with reuse. On the ten fresh
independent-block inputs, a global table closed six and factoring closed
all ten. The 25 cache hits reduced attempted transitions from 480 to 155.
Including recognition and checking, total work with factoring fell from
1,774,062 to 1,763,167 when table reuse was enabled.

The checkpoint contains 35 new payloads in a 1,559,030-byte JSON file and
reuses 272 parent payloads. Cold replay verified all 307 decisions on
320 inputs with discovery and optimization disabled. The recorded build,
including comparison runs, took 7.29 seconds and peaked at 66,584,576
bytes of process RSS. Cold replay took 0.357 seconds and peaked at
64,487,424 bytes. Tests cover 512 signed formulas against complete
Boolean truth tables, 512 further edits against all row assignments and
4,096 pairs of four-demand compatibility graphs against independent
subset enumeration.
[Build and ablations](../experiments/results/cnf-resource-components/build.json) ·
[Cold replay](../experiments/results/cnf-resource-components/replay.json) ·
[Tests](../solver/test_cnf_resource_components.py).

## Remaining interaction

Each fresh block has one resource that can serve AB or CD, another that
can serve AB or EF, and a third that can serve EF. The chain adds an
option on the middle resource to serve AB in the next block. Deleting its
local AB option in the first block creates a deficit. The five-block
deficit was certified at a peak of 196,266 words. Its compact JSON payload
was 217,076 bytes. The five-block SAT case and both six-block cases stopped
during discovery at requested allocations of 256,308 to 274,974 words.

The table still distinguishes occupancies on demands that no later resource
can share. Projecting each mask onto the demands with future options gives
the next exact comparison. Measure how resource ordering affects that
boundary, and retain witness predecessors and independently checked bounds.
The nine fixed source-only misses and the six-pentagon recognition storage
stop remain separate. The fixed historical portfolio covers all 171 inputs.
