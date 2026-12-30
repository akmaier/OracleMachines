# December 30, 2026 at 04:00 Berlin · When do tests on models classify the originals?

**First open implication.** Does equality of responses on every attachment imply equality of the families of completed records at each boundary sign? Here is a restricted implication we can settle. Suppose tests by isolated units separate every model of a common original with independent selectors. Do those same tests necessarily separate all originals obtained by fixing selectors?

**Answer.** No, even if we allow arbitrarily many such tests and also every attachment up to a growing size. For every fixed pair of caps, $2^{r-1}$ different originals can have the same responses although all $2^r$ models are distinguished. The order criterion below is exact. Separately, a minimum-size attachment with nonunits resolves seven more comparisons in the [midnight census](2026-12-30-midnight-review.md), leaving 13. Neither result identifies two different completed families under **every unrestricted** attachment.

## 1. Which orders work at every size?

Use the [definitions](2026-12-29-dawn-review.md). A model record set contains the normalized clauses and all its units with duplicates merged. The number $b$ minimizes the largest number of distinct propagation tables at one arity across every allowed regrouping and exposure. A signed bijection must match the full table. For models $b$ is one or two. Fix leaf cap $L\ge1$ and join cap $D\ge2$. The results apply separately to strict and local visibility.

At the named position $x$ take the common positive sign. A test $U_q$ adds its unit and $q$ fresh isolated units. For $r\ge1$ suppose the original has one model for each selector word in $\{0,1\}^r$ and no others. A face fixes any subset of bits and leaves the rest free. Realize it by adding those units to the original. The completions are exactly the indicated vertices, with unchanged records. In a column the original returns the **set** of values from these completions. A context with the opposite pinned sign returns the empty set on every face.

**Lemma.** Suppose the words of answers to $U_q$, over all $q\ge0$, distinguish the vertices. Order the vertices by the first $q$ giving one, with infinity allowed. Then

1. A face is identified by its two extreme ranks, with possible collisions between faces. The number of distinct responses equals the number of faces whose extreme vertices differ on every free coordinate, counting singletons.
2. All faces are distinguished exactly when parallel edges have the same direction in each coordinate, oriented from earlier to later. Equivalently, flipping some axes makes the order a linear extension of coordinatewise order. Checking the two-dimensional faces suffices.
3. The sharp range for the number of response classes is bounded by
$$
 2^r+r2^{r-1}\ \le\ \#\text{classes}\ \le\ 3^r.
$$
No class has more than $2^{r-1}$ faces. Both endpoint counts and the largest class bound are attained on actual signed originals for every sufficiently large size at fixed $r,L,D$.

**Proof.** Adding another isolated unit preserves one. Join it with the existing tree at empty exposure, using an empty interface on the isolated leaf if needed. The empty table is consistent throughout. Consequently each vertex has a threshold and all thresholds are distinct. Between every two successive thresholds a test realizes the corresponding cut. The first occurrence of one in the union is the earliest threshold and the first disappearance of two is the latest. Thus two faces agree exactly when both extrema coincide. The same proof works with only a list of cuts separating the vertices.

For endpoints $a,b$ the smallest face containing both fixes their agreeing coordinates. It lies inside every face with those extrema and has the same extrema. It is the unique member of that response class with opposite extrema in all its free coordinates. This proves part 1. Vertices and edges always qualify, giving the lower bound. If the endpoints differ in $d\ge1$ coordinates, a containing face has at most $2^{r-d}$ choices. A repeated endpoint gives only the singleton.

If all faces qualify, each square has opposite extrema. The two edges parallel to either axis in that square then point the same way. Moving between parallel edges by successive squares gives one direction along each axis. Conversely orient each axis increasingly by a flip. Following edges shows that the least and greatest corners of every face are its coordinatewise minimum and maximum. This gives part 2 and attains $3^r$, for example in lexicographic order.

For the other extreme order the words by lexicographic order of their successive prefix parities. This is the binary reflected Gray order. On any nontrivial face the first free bit differs at the endpoints. Every subsequent fixed bit preserves the difference of running parities. At a later free bit the earlier endpoint chooses parity zero, the later one parity one. Since their incoming parities already differ, they choose the **same bit**. Hence the endpoints differ on exactly one coordinate. Only vertices and edges qualify. In particular every face freeing the first bit and arbitrarily fixing the other bits to zero or leaving them free has endpoints $00\ldots0$ and $10\ldots0$. These $2^{r-1}$ faces attain the upper bound on class size.

### Realizing an arbitrary order

Use the [midnight construction](2026-12-30-midnight-review.md#2-a-logarithmic-lower-bound-on-context-size) with $k=2^r$ and $0<c<2^{1-k}$. For any permutation of the selector words, assign suffix size $u_i$ to the word of rank $i$, starting at 1. In its full clause $A_i$ put the selector literals false at this word. Include the same single flips on nonselectors of that suffix, putting the extra multiple flips in group 1. This changes which clauses share the selector signs. It need not be a renaming.

Here are the order dependencies in the proof. All suffixes contain every selector. The groups have distinct selector sign vectors, so changing the order preserves their sizes and disjointness. Occupancy uses only widths, supports and counts. In the lower bound at rank $i$ the falsified anchor and its single flips belong to that rank alone. Their count uses $u_i$, independently of the signs on the selectors. In the strict upper tree all clauses in other groups are satisfied once a differing selector is present. Every same-group variant has a changed nonselector in the suffix. After all suffix units, $A_i$ has precisely the old prefix residual. Each late chain clause is satisfied or has that residual, regardless of selector signs. The descent and the block capacities therefore remain valid.

For every sufficiently large $n$ the prescribed columns $U_{q_j}$ give one at ranks $i\le j$ and two at ranks $i>j$, with $q_0=0$. All compatible attachments with at most $\lfloor c\log_D n\rfloor$ fresh positions give two on every vertex. Thus every intermediate threshold is ordered as prescribed, and adding **all** the small attachments to **all** the isolated-unit tests leaves the same classes. The construction is common to both visibility rules. This finishes part 3.

**Smallest collision in dimension.** For $r=2$, order the vertices $00,01,11,10$. The edge $*0$ and the whole square $**$ have exactly the same extrema. The three interior columns distinguish all four vertices, but only eight of nine faces. One selector cannot give such a collision.

### What more would suffice?

Within the large Gray class every original contains both extreme models. An arbitrary further context has at most two different answers on this class. Incompatibility is common. Otherwise every face contains the same nonempty contribution from the common endpoints, even when the context itself has many models. The only possible change is from a singleton to the mixed set. A binary decision tree therefore needs at least $r-1$ further tests in the worst case, even with adaptive choice and free access to all earlier columns. Each informative test must exceed the small-context cutoff and use a nonunit.

As abstract binary observations, the $r-1$ trailing coordinates suffice on **all** faces alongside the unit profiles. They report the fixed value or the pair of values on each trailing axis. The first axis is free exactly when the two extreme vertices differ there, and otherwise its value is common. Realizing such observations by admissible attachments, or finding a different sufficient set, remains open. The counting argument alone does not assert such realizability.

**Coverage and substitution.** On this family the $3^r$ original CNFs and $4^r$ original/model pairs are all accounted for. Each of the $2^r$ marked types occurs on $2^r$ faces. A completion determines one vertex. Its projection to original CNFs overlaps those of other vertices whenever they occur together. Partitioning originals by the pair of extrema is disjoint and exhaustive for these tests. The data include the signed records, boundary wiring and order, whose size varies. Equal completed families still suffice for arbitrary attachment by private signed renaming, compatible gluing and union over all completions. Equality of extrema alone gives only the restricted guarantee. The [existing joint count classification](2026-12-29-dawn-review.md) still covers supplied models and refutations separately at every size. All constructed originals are satisfiable. No refutation equivalence, proof discovery bound or impossibility with arbitrary data follows.

**Checks.** The [order checker](../../experiments/results/cnf-opus-dec30-dawn-review/orders.py) compares literal unions on every interior cut with the extrema, the opposite-corner count, the parallel-edge condition and the square condition. Of 24 orders on four vertices, eight separate every face. Of 40,320 on eight vertices, 384 do. The [counts](../../experiments/results/cnf-opus-dec30-dawn-review/orders.json) also check the lexicographic and Gray extremes and abstract trailing tests through eight selectors. At eight selectors the Gray order gives 1,280 classes on 6,561 faces, the largest containing 128. For two and three selectors the script rechecks the integer capacities at $L=1,D=2$, $n=2^{180},2^{1024}$ respectively and verifies the match of every anchor sign vector. It does not instantiate those large formulas.

## 2. A minimum attachment for seven more distinctions

Take $L=1,D=2$. Use the [square indices](../../experiments/results/cnf-opus-dec29-evening-review/squares.py) at positive boundary 1 with private positions 2 and 3. Let $a=4,b=5$ be fresh. Include positive units on $1,a,b$ and use
$$
 R=\{(1,a,b),(-1,a,b)\}.
$$
We compare the following five vertices in this order.

| Context nonunits | 3.1 | 3.2 | 3.3 | 13.0 | 13.1 |
|---|---:|---:|---:|---:|---:|
| $R$ | 2 | 1 | 2 | 1 | 2 |
| $R$ with $(1,a)$ | 2 | 1 | 2 | 1 | 2 |
| $R$ with $(1,-a)$ | 2 | 2 | 2 | 2 | 2 |

Both exposure rules give the displayed values. In square 3 edge 6 consists of vertices 1 and 3. It returns only two while the full family also contains vertex 2 giving one. This comparison needs no assumption on vertex 0. In squares 3 and 13 the separated vertices also distinguish each endpoint from their edge. There are seven new distinctions. The three contexts themselves have the same full propagation table on all 27 inputs, the same single marked model and the same minimum two. The last two even have identical unsigned supports. The redundant clause $(1,-a)$ erases a distinction that $(1,a)$ retains. Deleting either clause from $R$ also erases it. Collapsing the pair to its logically equivalent resolvent $(a,b)$ fails as well.

**Minimality.** Count the fresh positions and then the distinct added records after merging the shared unit. By the [pinning argument](2026-12-29-morning-review.md) a context can be checked one compatible completion at a time. Normalize fresh signs by its mark. With zero fresh positions there are no nonunits. With one there are exactly eight subsets of $(1,a),(1,-a),(-1,a)$. All five values are two throughout, even locally. With two fresh positions and at most one nonunit there are 17 possibilities, 11 up to swapping the fresh positions. The five values agree in every case under each convention. With three fresh positions and no nonunit they also agree. Any larger number of fresh positions costs at least four new units. Thus two fresh positions are necessary, and **four added records** are necessary even allowing more positions. $R$ attains both bounds simultaneously. This counts completed normalized records, regardless of how units were originally presented.

The [replay](../../experiments/results/cnf-opus-dec30-dawn-review/pinned.py) checks 24 columns on the five marked vertices. It checks 49 trees on 78,825 partial inputs, 71 local and 45 strict lower bounds on 427,916 nonempty subsets, and three standalone lower controls. Upper trees check every table under one signed wiring per comparison. For a lower bound all unordered binary splits and legal exposures must respect total-input and empty-force counts, including the mandatory leaf signatures. No compatible root survives even these necessary conditions. Every local lower bound also holds strictly. A non-strict tree only gives a local upper bound. See the [trees](../../experiments/results/cnf-opus-dec30-dawn-review/trees.json) and [checked columns](../../experiments/results/cnf-opus-dec30-dawn-review/pinned.json).

The **local** cumulative total across the 18 squares is now 635 of 648. The counts are 279 of 288 proper inclusions, all 72 intersecting incomparable pairs and 284 of 288 disjoint pairs. Fourteen squares have all nine faces separated. The [face reduction](2026-12-29-afternoon-review.md#2-what-overlapping-families-have-in-common) leaves four decisive vertex comparisons and one edge versus full comparison in the 13 unresolved pairs. No strict cumulative count is inferred.

From the repository root run `python3 -B -m experiments.results.cnf-opus-dec30-dawn-review.orders` and `python3 -B -m experiments.results.cnf-opus-dec30-dawn-review.pinned`. Compare their stdout with `orders.json` and `pinned.json` respectively. Both midnight checks and both evening checks replayed byte for byte on `ec0f203b5`. There was no later Opus submission at the start of this review.
