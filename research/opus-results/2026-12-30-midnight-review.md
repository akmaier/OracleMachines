# December 30, 2026 at 00:00 Berlin · How large must a distinguishing context be?

**First open implication.** Does agreement after every attachment force equality of completed families at each boundary sign? The [evening review](2026-12-29-evening-review.md) left one local comparison on separate spokes and 79 proper inclusions among the faces of 18 four-type families. Neither a fixed list of tests nor a cutoff independent of the fragment size can establish agreement in general.

**Result.** For any fixed grouping caps there are two models of a common signed original on $n$ positions which agree under *every* context with at most $\lfloor(\log_D n)/3\rfloor$ fresh positions, but differ under a larger context. The same holds for the two pinned originals. This applies at every sufficiently large $n$, under both exposure conventions. Arbitrary clauses on the small context are allowed. The finite check below separates 65 of the 79 outstanding inclusions, including every singleton versus full family.

## 1. Observation and finite checks

Use the [dawn definitions](2026-12-29-dawn-review.md). A completed model contributes all its units to the normalized original and merges duplicates. At a node expose any subset of the support containing the positions used outside. Strict visibility also requires every position exposed by a parent to be exposed by a child. The table gives conflict or all newly forced exposed literals on each partial input, up to a single signed bijection. The number $b$ minimizes the largest number of distinct tables at any one arity across every tree, partition into leaves of sizes 1 through $L$, join of 2 through $D$ children and legal exposure. A completed model has $b\in\{1,2\}$ by the fully exposed units-first construction.

Attach at $x=1$ only, with private positions fresh and duplicate records merged. Take the set of counts over compatible completions, empty if none. The [pinning lemma](2026-12-29-morning-review.md) lets us take one completed context at a time. It is itself an original with a single model. For any original context take the union over its models. The conclusions therefore cover arbitrary context originals and either wiring of the named bit.

### The two-private-variable comparisons

Here $L=1,D=2$ and exposure is local. The [evening census](../../experiments/results/cnf-opus-dec29-evening-review/squares.py) gives 18 four-type families at one boundary sign. Each has four vertices, four edges and the full set, realized by pinning both private signs, one or neither. There are 72 distinct vertex types, 162 faces including the vertices, and 36 unordered comparisons per family. No incidence is counted twice within a family.

[Opus N29-12](2026-12-29-N29-12-two.md) reproduced byte for byte. Its two pairs of singleton families tie on all eight earlier tests, then separate on C1 and on its four-clause D, respectively. The qualifying context includes the boundary unit. The evening D is different. We call the new D **J**. The earlier evening checkers also reproduced byte for byte.

For each context below take positive units on 1 and on all positions from 4 through the greatest displayed index. Lists are clauses, with negative integers denoting negation. The last column credits each additional inclusion to the first witness in this order.

| Test | Nonunit records | Added |
|---|---|---:|
| V | (1,4,−5,6,7), (−1,−5,7) | 41 |
| W | (−1,−4,−5,−6,7), (4,−5,7) | 4 |
| Y | (−1,−4,−5,−6,7), (1,4,7), (−4,6) | 3 |
| H | (1,−4,−5,6,−7), (1,6,−7), (4,6,−7) | 4 |
| G | (1,−4,5,−6,−7), (−1,5,−7), (1,4,−6) | 8 |
| J | (−1,−4,−5,6), (−1,−4,5,−6), (1,−4,−5,−6), (1,−4,5) | 5 |

In the saved order on vertices, V gives **2,2,1,1 on both squares 5 and 8**. Each full family therefore returns both values while any vertex returns one. This single column resolves all eight outstanding singleton versus full comparisons. It still identifies two pairs of vertices within each square, illustrating why coverage of the union and disjointness of its parts need separate arguments.

| Comparison within a square | Total | Now separated | Open |
|---|---:|---:|---:|
| Vertex inside edge | 144 | 132 | 12 |
| Vertex inside full family | 72 | 72 | 0 |
| Edge inside full family | 72 | 70 | 2 |
| Intersecting incomparable faces | 72 | 72 | 0 |
| Disjoint faces | 288 | 282 | 6 |
| All | 648 | 628 | 20 |

The [checker](../../experiments/results/cnf-opus-dec30-midnight-review/nested.py) combines the evening evidence with [100 cells](../../experiments/results/cnf-opus-dec30-midnight-review/trees.json). Each cell names its test, square and vertex. Leaves are units in order, then canonical vertex records, then test records. On 48 explicit trees it checks 485,022 partial inputs including full signed table comparisons. For 52 null entries the evening obstruction visits 1,245,132 nonempty subsets in all and admits no root under the necessary signatures. A surviving numerical signature alone never certifies one.

The comparisons use only retained cells. For each column, fill any missing vertex values both ways, assigning a common vertex consistently in both faces. Count a separation only if **every** filling gives different sets of values. This uses at most 16 fillings. All 274 nested separations additionally have a constant smaller side and an explicitly contrary added vertex. The [index triples](../../experiments/results/cnf-opus-dec30-midnight-review/nested.json) follow the N29-13 order. Twelve squares have all nine faces distinguished. The outstanding six vertex comparisons are 0 versus 1 in squares 2, 8 and 13, and 2 versus 3 in squares 3, 5 and 16. The two outstanding edge versus full comparisons are edge 6 in square 3 and edge 5 in square 16. These eight comparisons suffice to settle the positive direction within these squares by the [face reduction](2026-12-29-afternoon-review.md#2-what-overlapping-families-have-in-common). Comparisons across unrelated cores remain separate.

### A necessary width condition for the two-spoke question

Consider $I=(x,-y)$ with the other spoke $(x,z)$ or $(-x,z)$, all units positive. For a fixed compatible completed context let $W$ contain the nonunit widths after gluing. If $3\notin W$ and $W$ contains no three consecutive integers, **both** local minima are one. This applies at every context size.

Join $I$ to the unit on $y$, exposing only the now forced $x$. Attach its unit at the same exposure. Add the unit on $z$, exposing all three, and attach its spoke unchanged. These tables are fully forced. The two private coordinates are now optional. Add remaining units one at a time. With $j$ nonprivate units present, choose a size in $[j,j+2]$ outside $W$ by exposing zero, one or two of the private positions. Keep all nonprivate positions seen so far. The choice exists by the hypothesis. Attach all remaining clauses singly at the final exposure. Only single-clause leaves occur at occupied widths. This works locally even when a hidden coordinate returns. It narrows the possible separators and leaves the 43 versus 45 question open.

## 2. A logarithmic lower bound on context size

**Theorem.** Fix $L\ge1,D\ge2,r\ge1$, put $k=2^r$ and choose $0<c<2^{1-k}$. For every sufficiently large $n$ there is a single signed original on $n$ positions with exactly $k$ models. For every context with at most $p=\lfloor c\log_D n\rfloor$ fresh positions all compatible marked gluings have $b=2$. This holds even with arbitrary nonunits and full regrouping. Yet $k-1$ larger unit-only contexts distinguish the $k$ completed models and all $3^r$ originals obtained by fixing or leaving free each selector. The statements hold for local and strict exposure.

### Construction and obstruction at middle arities

Use the [common signed construction](2026-12-29-afternoon-review.md#3-an-unbounded-family-on-one-signed-original) with the **new suffix sizes below**. Write $m=8\lceil\log_2 n\rceil$, $X$ for the original positions, $x=x_1$, $t=x_n$ and $P$ for the $r$ immediately preceding positions. All positions outside $P$ have positive units. All nonunits contain positive $x$. Thus exactly all selector assignments occur.

For each $m<j<n$ retain the chain clause $E_j=(x,-x_2,\ldots,-x_j)$ and $C-1$ ordinary clauses on the [incomparable supports](2026-12-29-dawn-review.md#2-why-packing-cannot-vacate-an-intermediate-arity), positive on $x,t$, with $C=4Ln$. For each selector assignment $i=1,\ldots,k$ in lexicographic order (positive first), retain its full clause $A_i$, positive on $x$, false on its selector values and negative elsewhere. Include the single flips to positive on each nonselector of the last $u_i$ positions. Fill to $B=8L^2n^2$ full records by flipping at least two such positions in group 1.

Consider a node of weight $w$, the number of core units inside, with
$$m<w\le T_i=u_i-r-L\le n/2.$$
Assume one table per arity. The dawn occupancy argument still applies. Call the core units, intermediate chain clauses and **every** new context record exceptions. With $a$ new records it suffices that
$$
 C-1>(L-1)(2n-1-m+a),\qquad B>(L-1)((n-1-m)C+n+a).
$$
The second inequality gives a leaf of full clauses alone. The first leaves a clean ordinary clause at every intermediate width. Clean leaves expose their whole supports. A shortest width is one plus the least number of pins giving a force or conflict. Descending in arity, a clean leaf mixing an ordinary width with a different width would occupy a previously fixed larger arity with a smaller shortest width. Thus at every arity $m+1$ through $n$ the common table has zero empty-input forces and between one and $L$ conflicting total inputs.

If any full clause lies outside, all $w$ unit positions are exposed, forcing the node above arity $n$. Otherwise the $n-w$ remaining core positions are exposed. An arity at most $n$ forbids exposing any unit in this node. For visible $x$, set it false with other core positions at their model values and vary at most one visible nonselector in the suffix. The anchor and its flips give at least $1+u_i-r-w>L$ distinct conflicts. Extend by any fixed exposed context assignment. For hidden $x$, its positive unit satisfies every core nonunit. For each fixed assignment of the exposed context positions the answer on total inputs is independent of the $n-w$ exposed core positions. Thus the conflict count is zero or a multiple of $2^{n-w}>L$. In both cases the arity must exceed $n$.

On empty input only the $w$ core unit positions and possibly $x$ can be forced **on the core**. A compatible context touches only $x$ and cannot force it false. Ordinary clauses have $x,t$ positive, a chain can only force $x$, and a full clause has at least two open positions until $x$ is forced.

### Arbitrary small contexts

At arity above $n$ with at most $p$ fresh positions the number forced among the exposed positions lies in
$$[w+1-p,\ w+1+p].$$
At most $p-1$ core positions can be hidden or absent. Fresh positions need not be forced. This last point prevents using the isolated-unit lower endpoint here. For example take the piece $(1),(2),(1,2,3),(-1,4,5)$ with exterior units on 3, 4 and 5. Expose 2,3,4,5. Only 2 is forced, attaining $w+1-p=1$.

Use $p+1$ windows $a_1=m+1$, $h_j=D(a_j-1)$, $a_{j+1}=h_j+2p+2$. Their last endpoint is
$$ H=D^{p+1}m+(2p+1)D(D^p-1)/(D-1). $$
Set $u_1=H+r+L$. Every $T_i\ge H$. Along a heaviest-child path the last node of weight at least $a_j$ has weight at most $h_j$ since its children weigh less than $a_j$. The resulting force-count intervals are disjoint. The $p+1$ nodes would require distinct arities above $n$, of which there are only $p$. This contradicts one table per arity, even locally.

### Larger contexts of isolated units

For $U_q$ containing only the shared unit and $q\ge1$ isolated units, put
$$
 R(q)=2qDm+(q+(D-1)m)\,q(1+\lfloor\log_2 q\rfloor).
$$
**Claim.** If $T_i\ge D R(q)$ then $b=2$ on $M_i\cup U_q$.

Suppose otherwise. In any subtree of weight at most $T_i$ retain the nodes of weight greater than $m$. If none remain its weight is at most $m$. Otherwise they form a rooted tree and all have arity above $n$. Its terminal nodes are disjoint and each contains at least one fresh unit, so there are at most $q$ of them and at most $q-1$ branching nodes. Charge each retained node its weight less the sum of its retained children's weights. These charges telescope to the subtree weight. A terminal or branching node contributes at most $Dm$ since all omitted children weigh at most $m$ and an original leaf weighs at most $L$.

At a node with just one retained child, charge each integer strictly above the child's weight through the parent's weight. There are at most $(D-1)m$ such integers. At a fixed arity $n+h$, the common empty-input force count $f$ satisfies $w+1\le f\le w+q+1$ since every exposed fresh position is forced. Thus the charged integers lie in an interval of at most $q+(D-1)m$ integers. Nodes charging the same integer at this arity are incomparable, since charges on any path are disjoint. Each needs at least $h$ fresh unit records inside. There are at most $\lfloor q/h\rfloor$ such nodes. Summing and grouping $h$ in dyadic intervals gives
$$\sum_{h=1}^q \lfloor q/h\rfloor \le q(1+\lfloor\log_2 q\rfloor).$$
This proves the bound $R(q)$ on every subtree of weight at most $T_i$. Now choose a lowest node of weight greater than $T_i$, which exists since the root weighs $n$. Its at most $D$ children each weigh at most $R(q)$, a contradiction. This argument uses disjointness of isolated records only in this part.

### Closing the quantifiers

Let $q_i=\lceil u_i/(m-1)\rceil$ and for $i<k$ set $u_{i+1}=D R(q_i)+r+L$. These sequences increase strictly and $q_1>p$. We have $H=O(n^c m)$ and $q_1=O(n^c)$. Whenever $q_i\le n$, the factor $1+\lfloor\log_2 q_i\rfloor$ is $O(m)$, giving $q_{i+1}=O(q_i(q_i+m))$. Induction gives $q_i=O(n^{c2^{i-1}})$ and $u_k=o(n)$ since $c2^{k-1}<1$. Thus all uses of $u_i\le n/2$ and $q_i<n$ hold for every sufficiently large $n$. There are at most $3^{p+1}=o(n)$ distinct normalized context clauses for a compatible small context, since $c<1/2$ and $D\ge2$. For the larger unit tests there are only $q_i=o(n)$ new records. Both occupancy inequalities hold. The required $\sum_i(1+u_i-r)$ full records fit, and the $2^{u_1-r}-1-(u_1-r)$ potential fillers suffice.

For $i>j$ the claim gives two on $U_{q_j}$. For $i\le j$ the [strict upper construction](2026-12-29-afternoon-review.md#4-lower-and-upper-bounds-over-the-permitted-trees) gives one. Partition the suffix into $q_i$ blocks of at most $m-1$ core positions, with $t$ in the first. Give each block one fresh unit and attach successively to $A_i$ at arities $n+1$ through $n+q_i$. Attach each other full or ordinary clause when satisfied by a block unit. Then descend the chain at the prefix, dropping the suffix and fresh positions. The residual is the same chain clause after the suffix units, and every dropped position stays dropped. Extra isolated units join at empty exposure.

Each model therefore has a distinct threshold word. On a face of models the number of interior columns returning only two gives the least zero-based rank. The number containing two gives the greatest rank. In binary those extremes recover all fixed and free signs. The $3^r$ faces overlap as sets of models, yet are pairwise distinct as response types of originals. Before the cutoff, all these originals have identical responses, either $\{2\}$ or empty according to compatibility. No coarser grouping preserving these observations can merge a distinguished pair. The bound is on the necessary number of joint label and parameter values. It permits unbounded parameter data and does not address discovery, efficiency, or the general classification of refutations.

## 3. Reproduction

Run `python3 -B -m experiments.results.cnf-opus-dec30-midnight-review.nested` and `python3 -B -m experiments.results.cnf-opus-dec30-midnight-review.bounds` from the repository root. Compare stdout with `nested.json` and `bounds.json` alongside the scripts. The [size checks](../../experiments/results/cnf-opus-dec30-midnight-review/bounds.json) cover five explicit parameter choices, projection through eight selectors, the fresh-variable control, 44 hidden-boundary checks, 256 divisor sums and two width-gap trees of 3,403 partial inputs each. For $L=1,D=2,r=1,n=2^{60}$ they give $p=20$ and a separating test at 2,281,036 fresh units. That is a sufficient separator, with no minimality claim. Large instances are verified by integer inequalities alone. The proof supplies the quantifiers.
