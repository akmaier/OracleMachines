# What changes when two edits can interact?

A fixed composition rule handles two simultaneous changes anywhere in the recursive ternary block family. Along a chain of clean copies, **the set of possible labeled transfer relations is exactly the same at every length from six onward**. It contains 5,490 relations. This is a fixed point of an exhaustive finite calculation. Growing the number of independently queried edges has a different effect. An exact self-contained response for arbitrary outside constraints and arbitrary simultaneous replacements on $k$ disjoint edges needs $9^k$ bits in the worst case.

## The instance and the question

Each vertex takes one of three values. A scope is an ordered-by-ID pair of vertices with a binary constraint, represented by the subset of its nine color pairs that it forbids. A clean block has terminals 0 and 1, an internal vertex 2, and spokes 3, 4 and 5. Each of the nine edges from the first three vertices to the spokes forbids a cyclic matching. The block has 18 full assignments and projects to inequality on its terminals. A fresh copy can replace a matched edge by transporting the second endpoint's palette along its matching. Iterating this operation leaves the original core decision intact. We consider independent queries against one fixed revision. Each query replaces both chosen source masks at once. [Block definition and recovery](recursive-palette-blocks.md) · [Single-edit theorem](single-edit-palette-profiles.md)

Omit the two masks and call the extendible ordered pairs of port values $J$. A port value is one of nine ordered color pairs. For replacement forbidden sets $F,G$, SAT is equivalent to there being $(a,b)\in J$ with $a\notin F$ and $b\notin G$. Testing the two marginal sets independently would lose correlations. A six-vertex control pins the terminals to $(0,2)$. Adding either of two particular exclusions leaves a model. Adding both makes it UNSAT. The same effect can be transported through any number of clean layers. The raw experiment checks this control against materialized source clauses.

## A finite partition across arbitrarily long paths

Omit an edge in a fresh copy. Its one-step relation $L$ has nine rows. Row $t$ gives all child port values feasible conditional on the parent terminal pair $t$, with the other eight constraints present. Align the right color at each port to its left along the omitted matching. The parent can be attached in any compatible frame, comprising a common permutation of three colors and an optional interchange of endpoints. Read the child in its local aligned coordinates. There are nine child roles and twelve parent frames. Enumerating all $3^6$ assignments gives 60 distinct labeled transfers from these 108 choices.

Begin with the identity relation. To extend each arm by one step, take its Boolean matrix product with each of the 60 transfers. Other intact subtrees implement their original edge matching and can be eliminated before computing the step. At a join, the two arm relations $A,B$ transport a local joint relation $C$ to the answer $A^\mathsf{T} C B$, again with Boolean products. The frame choices of different grafts may be made independently. Any listed product can therefore be realized by a chain of grafts, and induction gives the converse. If a generator fixes a particular orientation or outer graph, it can realize a subset.

| Arm length | Distinct labeled relations at exactly this length |
|---:|---:|
| 0 | 1 |
| 1 | 60 |
| 2 | 576 |
| 3 | 3,168 |
| 4 | 5,394 |
| 5 | 5,622 |
| 6 and every greater length | 5,490 |

The sets at lengths six and seven are equal element for element. Applying the same transition to equal sets proves the statement for every later length. Their union across all lengths, including zero, has 6,775 elements. The ledger records a digest for each enumerated set. The census measures distinguishable parent-to-leaf relations in the specified coordinates. A single matrix multiplication rule generates all of them.

For the meeting block, omit two of the nine input edges and enforce its other seven constraints. For each of its 36 port pairs, ordered by spoke and then left vertex, enumerate all assignments and take the union of the joint tuples over the available terminal context. Child values use the same local alignment as above. The previous single-hole fixed point supplies the exact sets of possible parent contexts for independently transported grafts under an arbitrary outer condition.

| Number of clean layers above meeting | Parent contexts in aligned coordinates | Distinct joint tables for two sibling ports |
|---:|---:|---:|
| 0 | 512 | 16,052 |
| 1 | 330 | 10,352 |
| 2 | 272 | 8,581 |
| 3 and every greater depth | 248 | 7,867 |

These are labeled local relations after pooling the 36 port pairs in the stated orientation. Exchanging the query order transposes the answer. Together with the arm census this gives a finite exact factorization even for two widely separated leaves in one graft. The table counts individual factors. Several triples of factors can have the same product. Distinct residual roots may also interact through an arbitrary base graph.

## Sharp tolerance to adding exclusions

Take a positive-depth clean uniform expansion of an ordinary three-colorable graph with at least one edge. Add restrictions by forbidding individual *previously allowed* color pairs on existing leaf scopes. The minimum number that can make the expanded instance UNSAT depends on how widely the additions may be distributed.

| Maximum number of edited scopes | Minimum number of additions |
|---:|---:|
| 1 | 6 |
| 2 | 6 |
| 3 | 5 |
| 4 or more | 4 |

For the lower bounds, simultaneously cycling the three colors preserves the source and acts freely on full models. This holds in the generator's common coordinates. A palette relabeling conjugates the action on each vertex, and transport along a matching extends the action through each new block. On any named leaf, all six allowed pairs occur in global models by the single-scope theorem. They split into two orbits of size three. On an orbit of three global models, each new exclusion hits at most one model.

At scope $i$, let $h_i$ and $l_i$ be the larger and smaller edit counts on its two allowed orbits. Choose a model using the less affected orbit at the scope with maximum $h_i-l_i$. It exists by full support. Among this model and its two cyclic images, at most
$$H=\sum_i h_i-\max_i(h_i-l_i)$$
are hit, using the union bound. If $H<3$, at least one model survives. With one or two scopes, $H$ is at most half the total number of additions, rounded down. With four additions on three scopes the counts are $2,1,1$. If both additions at the double scope hit one orbit, choose its other orbit. If they split, choose a model avoiding a singleton's orbit. In each case at most two models are hit. With three singleton scopes, avoiding one singleton also suffices.

For the upper bounds, the last expansion layer contains a complete clean block. A set of exclusions killing all its local models makes the entire instance UNSAT in every exterior. For example, $(0,0,3,1)$ denotes forbidding value 0 at vertex 0 together with value 1 at vertex 3. The four restrictions $(0,0,3,1),(0,2,5,1),(1,0,5,0),(1,2,3,2)$ hit all 18 local models. Exhausting the subsets of up to four of the 54 possible additions gives exactly 63 killing sets, each with four additions on four distinct scopes. The ledger also gives witnesses using six additions on one and two scopes, and five on three. Each individual removal restores a local model. The scope restriction matters. Pinning the terminals, for instance, invalidates the rotational argument and permits the two-edit obstruction above.

## What must grow with the number of queried scopes?

Two disjoint ternary ports have 81 jointly selectable tuples. If they share a vertex, only 27 tuples are consistent. An arbitrary exterior can realize every subset of these tuples. More generally, fix $k\geq1$ disjoint ports on $2k$ vertices. For each unwanted joint assignment $w$, impose the requirement that some vertex differs from its value in $w$. The following encoding uses just ternary variables and binary constraints, so the lower bound holds already in this representation.

Use a fresh binary tree of ternary selectors for each unwanted assignment. A selector may be inactive (0), select its left child (1), or select its right child (2). Force the root active by a binary constraint with a private dummy. When a selector chooses an internal child, require that child to be active. When it chooses an input leaf, require the input to differ from its designated value. All those requirements use a single binary constraint per tree edge. An active root forces a path to a differing input. Conversely one differing input supplies an active path and all other selectors may be set to zero. Private selectors permit conjunction of the trees. The exterior has size $O(k9^k)$ in the worst case. The ledger checks the four-input construction on all 6,561 forbidden-point/query pairs.

In a query, allow just one named color pair on each port. Its verdict reads exactly the corresponding membership bit of the exterior relation. There are $2^{9^k}$ possible response functions. A self-contained, fixed-width exact record for all simultaneous replacements thus needs at least $9^k$ bits in the worst case. The explicit membership table attains this bound. Source size can grow exponentially in $k$ in this construction. Access to the original graph, structure shared across queries, restrictions on the replacement masks, and the cost of a single yes/no decision each give a different resource question.

There is a complementary upper bound for **one supplied query on a known clean hierarchy**. Suppose $k$ leaf masks change, the depth is $d$, and $U$ is the number of distinct blocks on their paths to residual roots. Follow parent pointers, stopping a traversal at the first already marked block. Then recompute the marked blocks bottom up, reading nine child masks and enumerating at most $3^6$ local assignments per block. Unaffected subtrees already have exact summaries. Induction therefore gives the exact updated root constraints. With stored parent and child links, traversal and local recomposition take $O(k+U)$ operations in the unit-cost indexed model, where $U\leq\min(B,kd)$ for $B$ total blocks. The residual solve, initial acquisition and any full witness lift incur their own costs. This gives one fixed evaluator at arbitrary depth and query width when the residual core is bounded. An explicit table answering every possible future replacement can be substantially larger than the work of answering one supplied query.

## What the measured implementations cost

The pair index acquires a versioned block hierarchy and computes exact outside contexts. The arm census assumes the specified graft hierarchy. Exact automatic recovery of every intended layer has been proved for clean uniform expansions of cores with minimum degree at least two. On other inputs, the query algorithm uses whichever valid blocks the recognizer finds and charges the remaining core. For each query it follows both paths to their first common node. A block join enumerates a six-vertex relation. A shared scope intersects compatible values after counting the other constraints that also forbid each tuple. Paths reaching different residual roots require a residual operation. With at most four incident vertices, at most 81 complete assignments suffice. For larger residuals, the compiler pins each consistent joint tuple and calls the existing solver. This takes at most 81 calls on disjoint ports and 27 on ports sharing a vertex. The on-demand evaluator computes only the requested decision. The table evaluator compiles all joint points once, charging 20 logical words for a selected port pair, then answers replacements in 34 logical operations. Its time to read a recognized path grows with path length. Neither routine prebuilds all pairs. The separate rotation guard certifies its symmetry on the actual source before using the loss bound.

The matched benchmark covers shuffled triangle and four-clique expansions at depths one through three, plus two parallel blocks with a direct terminal constraint. For each of 17 port pairs it compares 81 double flips, 81 point probes and 32 seeded general replacements. All 3,298 decisions agreed with versioned tentative edits. The eager competitor starts with a checked original verdict, retains a model when available and skips search whenever that model survives or a previously UNSAT instance only becomes stronger. Work is measured in repository logical operations, with recognizer, compilation and any model checks counted at their respective stages.

* At depth one or two the compiled table first recovered **all** its preparation costs within 34–103 queries on the triangle and four-clique panels. At depth three it stayed more expensive over the entire 194-query workload for each chosen pair. For the depth-three four-clique, acquisition took 2,484,667 operations with 450,432 retained words across 546 recovered blocks and 4,374 leaf scopes. Compiling a selected sibling pair then took 14,415 operations. The 194 table queries cost 6,596 more. Guarded eager setup and requests cost 658,456 and 958,480 respectively.
* On an expanded triangle the rotation rule certified all 128 five-addition trials at each of three depths. It used 98 operations per supplied pair of masks after preparation. Every trial was independently checked with full replacements. This comparison uses tentative edits as a correctness control and the ledger separately prices the guard's acquisition.
* On a 20-vertex cycle, exhaustive residual enumeration hit the two-million-operation limit. Converting each joint point into a pinned residual instance recovered the complete 81-point table in 360,695 operations after 70,663 of setup. The on-demand rule answered one decision in 3,543. The same pinned compilation finished at 80 and 128 vertices under the warm work cap. At 168 vertices it exhausted that cap while one on-demand decision still cost 28,037. Acquiring the 168-vertex index itself took 4,609,157 operations at the scaling cap.
* On the pinned signed CNF, each single addition with a redundant second operation was SAT and the two genuine additions together were UNSAT. On a shuffled 580,481-clause four-clique source, setup through pair compilation took 21,676,242 operations. Deleting two clauses changed the answer to SAT. The compiled decision took 118 operations. Lifting and checking its model brought the warm total to 2,388,624, exceeding the original two-million-operation cap. Cold rebuilding took 20,950,724. Adding two redundant copies left the same original instance UNSAT and took 118 operations through the verdict.

The arbitrary residual can already encode ordinary graph 3-colorability. Family-specific closure and a lower bound for a particular query representation leave the complexity of unrestricted SAT open.

Reproduce the deterministic ledger with `python3 -m experiments.measure_cnf_palette_joint_edit /tmp/joint-edit.json`. [Verification data](../experiments/results/cnf-palette-joint-edit/verification.json) · [Implementation](../experiments/cnf_palette_joint_edit.py) · [Direct-enumeration and rollback checks](../solver/test_cnf_palette_joint_edit.py)
