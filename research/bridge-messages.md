# Reusing occupancy proofs across exclusion bridges

The previous experiment could explain nine open chains once given their four
connector rows. The solver now finds the three joining exclusions in each chain
from the signed formula. On the largest shortage it verifies that 50 demands
have only 49 places. Deleting one exclusion restores the fiftieth place, and the
solver returns an assignment that satisfies the edited formula. [Previous
supplied-row calculation](contact-neighborhoods.md).

## Why two values suffice at a bridge

In one private column, vertices are demand rows and edges are exclusions. A set
of rows can share the column exactly when it is independent. A depth-first walk
finds the bridges, the edges whose removal disconnects their endpoints. Remove
them to obtain blocks joined in a forest. Root each tree. At a child block,
record the subtree's unrestricted optimum $F$ and its optimum $Z$ after
forbidding the row at the child end of the parent bridge. Deleting that row
from an optimal placement loses at most one place, so $F-Z$ is zero or one.

Start a parent block with the sum of its children's unrestricted optima. For
any independent placement in the parent, selecting a row costs one place for
each child attached there with $F-Z=1$. If the cost is positive, removing
that parent row sacrifices one place and recovers at least one in its
children. Therefore an optimum exists omitting every such row. The parent
needs at most two ordinary local packings on the remaining rows, one free and
one omitting its own parent-facing row. This also handles several children
at the same row and incoming and outgoing bridges at different rows. Walking
back down the forest recovers a maximizing placement. The disjoint private
sharing supports let the solver construct a model whenever capacity suffices.

## When the connecting edges form a cycle

When the graph has no bridge, first look for a row whose removal splits a
component. If there is none, number the non-tree edges of a depth-first forest.
Each such edge determines a fundamental cycle with its tree path. Give each
edge a bit for every fundamental cycle containing it. The two endpoints of a
non-tree edge receive its bit, and an XOR accumulated up the tree gives the
signature on each tree edge. Two distinct edges with the same nonzero signature
form a cut. Otherwise a path after deleting both could close a cycle through
just one of them, contradicting equality on a cycle basis.

Among candidate pairs, favor cuts with branching vertices on both sides, then
favor balance. Choose one endpoint $v$. The omitted branch prices $G-v$ and
the occupied branch prices $G-N[v]$ plus one. Removing an endpoint breaks
one of the joining edges, which can expose bridges in each remaining graph.
This works even on a ring with two different connector rows per block where
no single vertex disconnects the original graph. The selected row is a search
heuristic. Both exact branches must succeed before the new rule issues a bound.

## What the verifier can reuse

A local proof gives an independent placement and a matching upper bound from
paths and cycles, a partition into exclusion cliques, or a verified contact
cover. The solver tries a degree-ordered breadth-first numbering to identify
repeated graphs. A hit requires equality of the entire ordered adjacency
matrix. Different numberings of isomorphic blocks can miss a hit. Equal sizes
and degrees alone cannot authorize transfer.

For a shortage the cold checker rebuilds exclusions from the signed source,
checks that the submitted blocks cover the rows exactly, and verifies that
each block has at most one edge to all later blocks. It reconstructs the
subtree recursion and every induced local graph in both branches. A template's
placement and upper bound are checked once, and each reuse has to match its
full adjacency. A SAT answer is checked directly against every source clause.
Tests compare bridge and articulation discovery on all 1,024 five-row graphs,
two-edge cuts with direct edge-pair deletions, and forest optima with exact
occupancy. They also reject a stale shortage proof on the repaired formula and
a transfer between graphs with identical degree sequences. [Solver and cold
checker](../experiments/cnf_bridge_messages.py) · [Regression tests](../solver/test_cnf_bridge_messages.py).

An additional exhaustive check visited every one of the 32,768 labeled
six-vertex exclusion graphs. Bridge discovery returned a forest for 19,101
graphs and a conditioning row for another 870. For each of these 19,971
graphs the witness size and independently checked bound agreed with an
exhaustive independent-set optimum. The remaining 12,797 graphs had no
interface selected by this rule.

## Coverage and cost

Each fresh topology has three sizes with a threshold formula, a one-column
shortage and a single-exclusion deletion from the shortage. Some deletions
leave the shortage intact. The generator enumerates boundary states to label
the controls. An independent whole-column include/exclude calculation then
checks all 90 labels against the signed clauses.

| Fresh topology | Prior portfolio | With bridge messages |
| --- | ---: | ---: |
| Star with three leaves | 0/9 | 9/9 |
| Chain with different incoming and outgoing rows | 0/9 | 9/9 |
| Chain and isolated block | 7/9 | 9/9 |
| Chain of unequal blocks | 0/9 | 9/9 |
| Four to six repeated blocks | 3/9 | 9/9 |
| Three blocks in a triangle | 9/9 | 9/9 |
| Chain with a doubled middle link | 0/9 | 9/9 |
| Four-block ring with shared connector rows | 0/9 | 9/9 |
| Five-block ring with shared connector rows | 0/9 | 9/9 |
| Four-block ring with distinct connector rows | 0/9 | 9/9 |
| **Total** | **19/90** | **90/90** |

Turning off single-row conditioning leaves the last three families open.
Allowing articulation rows still leaves all nine distinct-connector rings
open. Choosing a row from a two-edge cut closes all nine. A separate diagnostic
given one connector row agrees with the independent reference occupancy in
all nine cases. The discovery totals use only the signed input.

| Shortage | Local queries | Distinct templates | Discovery work | Source check | Peak words |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived chain of four 11-row blocks | 6 | 2 | 900,396 | 712,159 | 39,267 |
| Chain of six repeated blocks | 9 | 2 | 807,157 | 638,608 | 36,785 |
| Five-block ring | 18 | 5 | 918,630 | 719,539 | 39,308 |
| Four-block ring with distinct connector rows | 15 | 6 | 918,822 | 714,733 | 39,264 |

Across the 99 inputs using the new route, 875 local queries use 392 distinct
proofs, each cache scoped to one formula. Running the same route without
renumbering or transfer also decides all 99. Transfer saves 17,768 of
116,018,064 logical operations end to end. It costs extra on 42 inputs and
saves work on 57. Most of the gain in coverage comes from decomposing the
graph. The smaller number of local packings gives only a modest net saving
once graph matching and signed source checking are charged.

Cold replay verifies **1,212 of 1,227** signed inputs, comprising 690 models
and 522 refutations. All 1,113 previously archived payloads are reused
byte-for-byte. The checkpoint stores 99 additional payloads in 3,797,349
bytes. On the 1,113 prior decisions, aggregate work falls by 869,813 operations
and the median change is zero. The portfolio now screens for disjoint supports
before either interface search and orders the two searches by the number of
permitted contact pairs versus exclusion edges. Each case retains the limit of
2,000,000 logical operations and 200,000 storage words across discovery and
verification. [Comparison ledger](../experiments/results/cnf-bridge-messages/build.json) ·
[Cold replay and independent capacities](../experiments/results/cnf-bridge-messages/replay.json) ·
[Benchmark](../experiments/measure_cnf_bridge_messages.py) ·
[Checkpoint](../experiments/results/cnf-bridge-messages/checkpoint.json).

Two independent builds reproduced the generated source bytes, proof bytes and
all logical ledger entries. Each build replayed its saved answers in a fresh
process with layout discovery, bridge discovery, local proof construction
and matching search disabled.

## Next gap among the fifteen historical stops

Two inputs have fifteen disjoint four-cycles, each of capacity two. Both have
67 demands. The threshold formula has 71,254 clauses, the shortage 69,043.
With a separate four-million-operation limit, the existing solver constructs
and checks a threshold model in 2,851,195 operations and a shortage proof in
2,479,939. Both remain open under the production limit. Exclusion indexing
alone consumes 1,138,992 and 1,103,616 operations, respectively. Test whether a
single pass can bind the repeated column structure more cheaply. Measure the
SAT model construction and source check separately from the shortage proof
and its independent source check.

The other thirteen are six fixed 32-row controls (blocked path, cycle, two
clique tails, ternary edit and two triangles), four Hall controls with 32 candidate pairs and 66 demands, one
fresh 32-row mixed-domain case, and two 72-variable Boolean controls. The
private-column reduction applies to one recognizable structure. Coverage and
cost on these panels leave general SAT complexity open.
