# What survives a deleted matching pair?

Two different boundaries emerge for three-choice constraints. The location of missing pairs controls how many outside vertices a solver needs to preserve every assignment on a fixed vertex cover. The difficulty of deciding whether *some* assignment works can already reach NP-completeness with every matching intact. Both results use fixed rules for arbitrarily large instances.

## A sharp bound on retained vertices

Fix a labeled cover $C$ of size $k$ with three private choices per vertex. Every outside vertex has neighbors only in $C$. Start with perfect forbidden matchings on the cover-to-exterior edges and delete at most $e$ forbidden pairs. Suppose those deletions touch at most $h$ distinct vertices on the cover, with $0\le h\le k$. A representative set is a subset of original outside vertices giving the same extension answer for **each** assignment to $C$. Internal constraints on $C$ can be checked separately. For growing $k$, the worst-case minimum number of representatives is

$$\Theta\!\left(k^2+\min\{e,hk^2\}\right).$$

Thus arbitrarily many deletions at one cover vertex preserve the quadratic bound. One deletion at each of many outside vertices can require cubic growth if the deletions are spread across the cover.

**Upper bound.** For an exterior vertex $v$, consider its fully matched neighbors first. Three of these neighbors block $v$ exactly when their forbidden colors are all different. Represent this event by the quadratic parity equation from the previous experiment. Across all vertices there are at most $D=1+9\binom{k}{2}$ independent equations. Keep the vertex of each new independent equation. [Parity identity and proof](palette-vertex-cover.md#perfect-local-matchings)

For the remaining ways of blocking $v$, choose one blocker per exterior color. At least one comes from an incomplete edge. Merge repeated choices and discard inconsistent triples. Every resulting forbidden partial assignment touches a damaged cover vertex and uses at most three cover vertices. The number of distinct possibilities is at most

$$T(k,h)=\sum_{i=1}^{3}3^i\left[\binom{k}{i}-\binom{k-h}{i}\right].$$

Mark a vertex whenever it contributes a new such assignment. At most $T(k,h)$ extra vertices can be marked, and each requires at least one deletion at that exterior vertex. Hence $D+\min\{e,T(k,h)\}$ suffice. Enforcing the retained vertices enforces the entire parity basis and every forbidden partial assignment. The new implementation applies the two existing rules inside the same vertex. It groups blocker triples by the first of the three colors whose blocker comes from an incomplete edge. This avoids generating all-complete triples a second time. Checking a successful cover assignment still includes choosing a value for every omitted vertex. [Implementation](../experiments/cnf_palette_cover.py)

**Lower bound.** The perfect-matching family already requires $\binom{k-1}{2}$ vertices with no deletions. For the other term, partition the cover into $A,B,C'$ with $a=\min(h,\lfloor k/3\rfloor)$ vertices in $A$ and split the remainder evenly between $B$ and $C'$. For any selected triple $(i,j,\ell)\in A\times B\times C'$, add one outside vertex with identity matchings to all three. Delete only the pair $(1,1)$ at its neighbor $i$. To isolate that vertex, assign every vertex in $A$ value 1 except $i$, which gets 0. Assign $j=1$, $\ell=2$ and every other vertex in the latter two groups 0. The target sees all three forbidden colors. Any vertex using a different $A$ neighbor sees at most two colors, and any vertex differing only in the other two positions misses color 1 or 2. Thus each selected vertex is indispensable. Selecting up to $\min(e,|A||B||C'|)$ triples proves the claimed order, together with the separate quadratic family. Every instance of this construction is satisfiable. The bound counts original exterior vertices required to preserve all labeled cover queries. It does not bound the space required solely for a SAT verdict.

At $k=24$, we checked the isolating assignment for every one of 132 vertices when deletions shared one cover coordinate, and all 512 with eight affected coordinates. The ledger also varies the deletion budget independently of the available triples. [Reproducible audit](../experiments/results/cnf-palette-damage/verification.json)

## Three outside vertices can enforce an arbitrary graph edge

Consider a bipartite graph with independent shores, three choices at each vertex and one forbidden perfect matching per edge. If every exterior vertex has at most two neighbors, every assignment on the other shore extends. With exterior degree three, deciding existence is NP-complete, even if every matching is a cyclic shift modulo three. Here is a linear reduction from ordinary graph 3-colorability. General correspondence homomorphisms have an established complexity classification. This construction identifies a restricted family in the representation our solver actually recovers. [Graph 3-colorability, Garey, Johnson and Stockmeyer](https://doi.org/10.1016/0304-3975(76)90059-1) · [Feder and Hell on correspondence homomorphisms](https://arxiv.org/abs/1703.05881)

For an edge with endpoint colors $x,y$, add a private ternary variable $z$ on the same shore. On the other shore add three private vertices $j=0,1,2$. Set $(s_0,s_1,s_2)=(1,1,2)$. At $j$ the three neighbors forbid, respectively,

$$x,\qquad y+s_j,\qquad z-s_j-j\pmod 3.$$

If $x=y$, the first two colors are different and the missing color is $x-s_j$. Thus vertex $j$ is blocked exactly when $z=x+j$. The three vertices eliminate all choices for $z$. If $x\ne y$, one shift $s_j$ makes $x=y+s_j$. That vertex always has a color. Each of the other two can forbid at most one value of $z$, so a choice of $z$ and all three exterior colors exists. Eliminating the four private vertices therefore gives exactly the relation $x\ne y$. With only two such exterior vertices and one private $z$, each forbids at most one $z$ for fixed endpoints, so they cannot exclude an endpoint pair.

Replace every edge of a simple graph with a fresh copy sharing its original endpoints. Private vertices of different copies are disjoint, hence a coloring of the terminals extends exactly when it is a proper coloring of the input graph. For $n$ vertices and $m$ edges the output has $n+4m$ vertices, $9m$ edges and $27m$ forbidden pairs. Constructing it and checking a complete witness both take linear time. Membership in NP follows. The cover grows with the graph. The quadratic projection bound on perfect matchings coexists with NP-complete decision because the remaining job is to find an extendible cover assignment. A uniform polynomial-time route for every instance of this restricted family would imply P = NP.

We counted all 729 assignments of one copy. With rows and columns in terminal-color order $0,1,2$, the numbers of extensions are $(0,2,4)$, $(4,0,2)$ and $(2,4,0)$. The gadget preserves the terminal relation and hence the decision. Its extension multiplicities vary. Nine composed tests use cliques, cliques minus one edge, and cycles on three to five vertices. An independent enumerator read each renamed private block using its supplied membership, tabulated its terminal relation, and counted the joint models. The general solver received only the projected graph and its conflict pairs. It decided six cases and reached the storage cap on three, including the 28-vertex encoding of the four-clique. That encoding has zero models. [Generator and independent checks](../experiments/measure_cnf_palette_damage.py) · [Regression tests](../solver/test_cnf_palette_damage.py)

## What it costs to use the rules

On 30 supplied-cover cases we held the cover at six and varied the number of exterior vertices (8, 32, 128), the matchings, and the number and placement of deletions. At each size one series preserves an all-zero witness and one uses unconditioned permutations. For both compilation methods we compared the extension answers to independent direct evaluation for all 729 cover assignments of every case. The ledger reports one-shot binding, compilation, query, omitted-vertex lifting, model checking and logical peak storage. These runs begin with the projected graph and a supplied cover. Work is counted in logical operations and storage in logical words. The exhaustive audit uses the original constraints and is outside the solver budget.

| 128 exterior vertices | Direct scan work | Previous rank/blocker rule | Mixed rule | Representatives, previous → mixed |
| --- | ---: | ---: | ---: | ---: |
| UNSAT, 128 deletions at one cover vertex | 76,145 | 508,291 | 450,166 | 29 → 26 |
| UNSAT, 128 deletions rotated across the cover | 75,685 | 507,831 | 460,261 | 26 → 44 |
| SAT, 128 deletions at one cover vertex | 16,075 | 448,537 | 382,507 | 30 → 29 |
| SAT, one deletion total | 16,095 | 424,667 | 444,173 | 15 → 14 |

The direct scan used the least total work on all 30 cases. Within the first row, the mixed rule reduced the stored blocker tuples from 540 to 270, and its independent parity equations had rank 46. Other placements increased the number of retained vertices even when compilation became cheaper.

The raw panel used a four-vertex cover, each exterior vertex joined by four matchings. On the same graph and shuffle, deleting one binary clause could repair the obstruction or leave it UNSAT, depending on the clause. All three methods decided six of twelve at the original 2M work and 200k-word caps. All six larger inputs stopped in coordinate recovery. All twelve finished at 24M work and 500k words. On the first 18-neighbor repair the mixed route used 10,535,041 total operations. Of those, 5,338,122 recovered coordinates, 3,951,295 extracted relations, 6,918 compiled the cover constraints, 6,910 searched them and 412 filled omitted vertices. The final raw lifting and verification stage cost 1,195,319. This measures the cost of applying the rule to shuffled clauses as well as deciding the graph after extraction.

Reproduce the ledger with `python3 -m experiments.measure_cnf_palette_damage /tmp/palette-damage.json`.

## Next question

Can the solver discover these private blocks and project their terminal relations directly on an unlabeled, locally renamed graph? The four-clique example supplies a small measured frontier failure. Test recognition, table generation, model lifting and verification against that case, its SAT neighbors, overlapping candidate blocks and one-pair edits that change or preserve the relation. A reusable relation with two terminals may itself be general graph 3-coloring. Its extraction costs and the cost of solving the remaining graph both belong in the comparison.
