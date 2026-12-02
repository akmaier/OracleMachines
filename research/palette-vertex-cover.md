# Which outside constraints must a three-choice solver remember?

One rule decides every three-choice instance whose interaction graph has a supplied vertex cover of size three using at most 27 assignments to that cover. There can be arbitrarily many vertices outside it. A different question arises when the cover size grows. How much of the exterior must a scheme remember to tell whether **any specified cover assignment extends**? For schemes that keep a subset of the original exterior vertices, the worst-case answer grows cubically in the cover size for partial matchings and quadratically for perfect matchings. The following constructions give both bounds.

## Fixing the cover

Let $C$ be a labeled vertex cover of size $k$. Each vertex has three private choices. A binary relation on an edge specifies the forbidden pairs. Check cover-internal edges against the assignment. Every outside vertex then has an independent domain of at most three choices. The assignment extends exactly when every such domain has a surviving choice. A successful scan supplies a full model. This takes at most $3^k$ assignments and $O(3^k(n+m))$ operations given the graph and cover with constant-time local relation lookups. For fixed $k$ this is linear in projected input size. A uniform rule can handle every $k$, with the exponential factor explicitly charged.

The opt-in solver first runs the existing peeling and label-transport rules. On a surviving core, the endpoints of a greedy maximal matching form a cover of size at most twice optimum. Deleting redundant endpoints preserves coverage. On a bipartite graph we also try combining the smaller shore of each component. The routine verifies the chosen cover and conditions on at most six vertices by default. Larger discovered covers use the established ordered frontier. An accepted SAT assignment is extended to every exterior vertex and lifted back to the original clauses. [Solver](../experiments/cnf_palette_cover.py) · [Raw entry point](../experiments/cnf_palette_frontier.py)

## Arbitrary binary exclusions

An outside vertex fails precisely when each of its three colors has a blocker among the fixed cover choices. Pick one blocker per color. Discard inconsistent triples, and merge repeated choices. This leaves a forbidden partial assignment on one, two or three distinct cover vertices. The union of these partial assignments over all exterior vertices describes exactly which cover assignments fail outside. There are at most $\sum_{i=1}^{3}3^i\binom{k}{i}$ distinct ones. Mark an exterior vertex whenever it contributes a new partial assignment. The marked vertices preserve every answer, and a bitmap over all possible partial assignments describes the exterior in $O(k^3)$ bits given the labeled cover and its domains.

The exponent is necessary even when every incident relation is a partial matching with just one forbidden pair. For each triple $i<j<\ell$, an outside vertex can forbid its colors 0, 1, 2 respectively when $i,j,\ell$ take value zero. That vertex fails exactly when all three named cover variables are zero. Assign zero on a particular triple and one elsewhere. This isolates its vertex, making each of the $\binom{k}{3}$ exterior constraints indispensable if all are present. Independently include or omit each vertex. The resulting $2^{\binom{k}{3}}$ distinct extension predicates require $\Omega(k^3)$ bits in the worst case for any standalone exact description answering all labeled cover queries. Every instance in this construction is satisfiable by setting the cover to all ones. The lower bound concerns preservation of the extension predicate.

## Perfect local matchings

Suppose each cover-to-exterior edge pairs all three choices bijectively. Such a neighbor forbids one exterior color under a fixed cover assignment. An outside vertex fails if and only if some three neighbors forbid three distinct colors. For three forbidden colors $a,b,c$, their all-distinct indicator over $\mathbb F_2$ is

$$1+[a=b]+[a=c]+[b=c].$$

There are zero equal pairs if the colors are distinct, one if two coincide, and three if all coincide. Each equality of two neighbors' forbidden colors is the sum of three pair indicators on their private cover choices, with indices given by the two edge permutations. Every neighbor triple therefore yields an equation requiring this indicator to vanish. All these equations share a space with at most $D=1+9\binom{k}{2}$ coordinates, including the constant. Retain the source vertex of each equation that increases the rank. Every discarded equation is a linear combination of retained equations. Satisfying the retained vertices enforces the entire system, so at most $D$ original outside vertices suffice.

A standalone description can save the independent original triple equations by recording three cover indices and their three permutations per equation, costing $O(k^2\log(k+1))$ bits for $k\ge 1$. The implementation keeps the original graph for reconstruction, and its elimination workspace is separate. A related low-degree kernel for ordinary graph coloring appears in Jansen and Pieterse. Here the local permutations may differ on every edge. [Primary paper, IPEC 2017](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.IPEC.2017.22)

For a lower bound, fix cover vertex 0 as an anchor. For every unordered pair $i,j$ of other cover vertices, attach a vertex with identity matchings to $0,i,j$. Setting $i=1$, $j=2$ and all other cover vertices to zero blocks exactly that vertex. Thus $\binom{k-1}{2}$ marked vertices can be necessary, and selecting subsets gives a worst-case $\Omega(k^2)$-bit lower bound for standalone descriptions. This matches the upper bound in order for the number of retained vertices. The bit bounds still differ by a logarithmic factor.

For a mixture of edge types, the implementation applies the parity proof to an exterior vertex when every incident relation is a perfect matching. It applies the blocker proof to other vertices. The conjunction preserves every cover assignment. Representatives need not form a minimum set.

## Measurements

We compared the previous solver with direct cover enumeration and both ways of selecting representative vertices. All four routes share preprocessing, limits and witness checking. Two signed and shuffled raw encodings each of $K_{3,6}$, $K_{3,9}$ and $K_{3,18}$ give six UNSAT inputs and six SAT partners, each differing by exactly one removed binary clause. An independent enumerator checked all 27 assignments on the planted shore, recovered coordinates and relations were matched against the source, and each extendible assignment produced a clause-checked raw witness.

All four routes decided eight of twelve raw inputs at 2M work and 200k logical words. The four $K_{3,18}$ inputs stopped in coordinate recovery. All twelve were decided at 24M work and 500k words. On the first $K_{3,18}$ UNSAT input, total work ranged from 8,173,930 for a direct cover scan to 8,178,423 for the previous solver. Faster projected solving alone would have little effect on this raw panel.

The graph-only experiment repeats a noncritical neighbor before the six-neighbor obstruction and applies private color permutations. Reversing the vertex IDs changes the order in which the rules see the same graph. Total work on $K_{3,1024}$ includes verification of any model.

| Vertex order and verdict | Previous frontier after peeling/transport | Direct cover scan | Blocker representatives | Parity or blocker representatives |
| --- | ---: | ---: | ---: | ---: |
| Cover first, UNSAT | storage cap | 882,011 | 596,730 | 594,625 |
| Cover first, SAT repair | storage cap | 765,739 | 549,826 | 548,066 |
| Cover last, UNSAT | 402,245 | 328,389 | 490,896 | 488,811 |
| Cover last, SAT repair | 512,418 | 379,597 | 544,009 | 542,259 |

Six exterior representatives sufficed in each of these four runs. The direct scan won when the obstruction came early. On a twisted two-row circular ladder of length 64, cover discovery returned a cover of size 64. Falling back to the frontier increased work from 335,266 to 341,602. Across all 36 normalized perfect-matching patterns on three neighbors, parity retained 13 vertices while the blocker rule retained 11 in the tested order. A better asymptotic guarantee can still cost more on a particular input.

The lower-bound families were generated up to $k=16$. Every one of 560 partial-matching vertices and 105 perfect-matching vertices had an independently checked cover assignment blocked by that vertex alone. The tests also check every cover assignment of randomly generated small mixed instances and compare solver decisions with exhaustive search including internal cover edges. [Per-case ledgers](../experiments/results/cnf-palette-cover/verification.json) · [Regression tests](../solver/test_cnf_palette_cover.py)

Reproduce the ledger with `python3 -m experiments.measure_cnf_palette_cover /tmp/palette-cover.json`.

## Next experiment

The alphaXiv background search also surfaced work by Piecyk, Pieterse, Rzążewski and Wahlström on list coloring with a small vertex cover. Their graph $H$ fixes a common compatibility relation. Our edge restrictions can vary from one incidence to another. Their dependence on the allowed relation suggests testing the effect of deleting individual matching pairs. [alphaXiv listing](https://www.alphaxiv.org/es/abs/2507.12005) · [Authors’ paper](https://arxiv.org/abs/2507.12005)

How much of the quadratic representation survives sparse deletions from perfect matchings? Within a mixed exterior vertex, triples of completely matched neighbors can still use the parity rule. A blocker involving an incomplete incidence needs separate treatment. Measure how retained constraints and work grow with the number and placement of such edits, keeping cover size and graph fixed. Track raw coordinate recovery separately because it consumed the original budget before any cover rule ran on the larger raw controls.
