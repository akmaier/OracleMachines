# December 30, 2026 · Evening review · One long clause and a small supply of isolated positions

**First open implication.** Does agreement under every attachment force the same family of completed records at each boundary sign? The [Gray edge and square](2026-12-30-dawn-review.md) would disprove this if they agreed on every test. In order 00, 01, 11, 10, a separating pinned completion must give the same answer at both ends and the opposite one somewhere inside. In particular some earlier rank must give two and a later one must give one. Call this a reversal.

**Lemma.** Take the [morning family](2026-12-30-morning-review.md#1-statement-and-inherited-construction), fixed caps $L,D$, fixed $r$ selectors, shared $x$, and one extra clause $C=(x,-v_1,\ldots,-v_f)$. The $q=f+p$ fresh positions have positive model units. Of these, $f$ are tied to $C$ and $p$ are isolated. Write $\ell=\lceil\log_2 n\rceil$, $m=8\ell$, $A=(D-1)m$. Use binary logarithms. Under local visibility, along **any sequence of reversals** with $p>0$, $\rho=q/p\to\infty$ and $\log\rho=o(\log q)$,
$$
                Z=\frac{Aq\log q}{\log\rho},\qquad Z/n\longrightarrow 1.
$$
Above $(1+\epsilon)n$ all ranks give one for each fixed $\epsilon>0$ and sufficiently large $n$ in this regime. Below $(1-\epsilon)n$ there is no reversal, and **all** ranks give two if $p\le q_0/8$ and $m<f+1\le n$. Here $q_0=\lfloor n/(32(4D^2)^{2^r}\ell^{2^r+1})\rfloor$. With strict visibility a reversal always requires $q=\Omega(n/m)$. The same lower order holds locally if $p=0$ or $\rho\ge q^\epsilon$. This leaves a relative window, without assuming monotonicity in $f$. No separating example follows.

The proposed $O(m(q+p\log n))$ weight bound in P30-16 fails. A small supply of isolates can be used repeatedly while every tied position remains exposed. Section 4 gives a sequence of actual trees.

## 1. Where a reversal would have to occur

Count $b$ as in the [record convention](2026-12-29-dawn-review.md#1-observation-and-claims). Add the model units, merge duplicates, partition the records into leaves of sizes 1 through $L$ and use joins of 2 through $D$ children. Every shared position is exposed. Strict visibility also requires every exposed parent position to appear in a child's exposure. At each arity identify propagation tables on all partial inputs by one signed bijection. Minimize the maximum number of classes at any arity over every admissible tree and exposure. A completed model gives one or two. Weight $w$ counts units on the $n$ core positions $X$.

For a reversal from rank $i$ to a later $i'$ the [noon localization](2026-12-30-noon-review.md#5-only-one-polarity-and-an-intermediate-range-remain) and [afternoon separate arm](2026-12-30-afternoon-review.md#3-what-remains-of-one-long-clause) give
$$
 q<P=\lceil n/(m-2)\rceil+2,\quad q=\Omega(n/\ell^2),\quad f>3q/4,\quad m<f+1\le n,\quad I=q+f\le n .
$$
Locally $p<P_i=O(u_i/(m\log n))$, hence $\rho=\Omega(\ell)$ for positive $p$ since $i\le k-1$, $k=2^r$ and $u_i=\Theta(n/\ell^{k+1-i})$. The previous tests already exclude the other polarities.

In a tree attaining one at $i'$ **every** node with $m<w\le n-m-1$ must have arity above $n$. Indeed the proof at noon shows that any exception contains all full records and neither $C$ nor any of its units. Its weight exceeds $T_{i'}=u_{i'}-r-L$. The crossing inside this isolated-only subtree requires $p>\lfloor5q_{i'-1}/4\rfloor$ with $q_j=\lceil u_j/(m-1)\rceil$ for $j\ge1$. That already gives one at $i$ using a separate arm for $C$. Also, without assuming a reversal, if $I\le n$ and $p\le q_0/8$, such an exception is impossible at **any** rank. The [isolated bound](2026-12-30-afternoon-review.md#1-definitions-and-lower-bounds) gives $D J(p)\le D B(q_0)=T_1$ for large $n$, including $p=0$. These arguments apply to arbitrary masks and groupings.

## 2. A joint bound on the children of the first crossing

Take a lowest node weighing more than $n-m-1$. Its children together have this same weight. In the forest of children retain all nodes weighing more than $m$. In the preceding situation each has arity $n+h$, $1\le h\le q$. For $q>0$ let $t=\lceil\log q\rceil$, $j\ge1$ integral, $K=2^j$. Define
$$
 V=4q+p(1+t+Kt)+\lceil qt/j\rceil
$$
and take just $V=4q$ when $p=0$. We prove that the children's **total** weight is at most
$$
 M=(2q+2)Dm+2A+2(A+3)q+(A+1)V+q .
$$
Under strict visibility another bound is
$$
 M_s=(2q+2)Dm+A(4q+2f+1)+1 .
$$
Thus the applicable bound must exceed $n-m-1$. For $q=0$ no retained node is possible.

Charge $Dm$ for all small child roots. Each retained node pays its weight less the weights of its retained children. At most $q+1$ disjoint terminals each contain a fresh unit or $C$. At most $q$ nodes branch. Their charges are at most $Dm$ apiece. A remaining node, unary in the retained forest, pays at most $A$.

**Strict case.** At most $q+1$ unary steps receive a fresh unit or $C$ in an omitted sibling. At most $q+f$ introduce a previously absent core position, by assigning each entry to that absent position in a terminal below the retained child. It enters only once on that chain. The sum of absent core counts at disjoint terminals is at most their fresh support sum, at most $q+f$ by occurrences. Drops are permanent and require no exterior use. There are at most $q$ fresh drops and $q+f$ core drops, since the disjoint retained roots still have arity above $n$. At any remaining step with positive charge, exposure stays unchanged and every added core unit was visible in the child. Only $x$ could already have been forced, since every nonunit contains positive $x$ and the completion has $x$ true. Any other new force changes the empty-input count at the same arity. Allow one extra unit for $x$. This gives $M_s$.

**Local case, path charges.** Let $s$ count absent core positions, $z$ unforced fresh positions in the support, $F_h$ the common empty-input force count at arity $n+h$. The only possible extra core force is $x$, indicated by $\delta\in\{0,1\}$. Every hidden position has its unit inside. Counting unforced positions gives
$$
 y=w+s-z=F_h-h-\delta .
$$
For each upward path let $H(y)$ count integers up to $y$ in the union of $[F_h-h-A,F_h-h]$ over offsets on that path. On a path edge from child $c$ to parent $v$, put $d$ equal to the unary charge at $v$ or zero for a branch. The last $d$ integers through $y_v$ belong to the union and $w_v-w_c\ge d$. Thus
$$
 d\le H(y_v)-H(y_c)+(s_c-z_c-s_v+z_v)_+ .
$$
This [telescopes even across branches](2026-12-30-morning-review.md#charging-paths). The fall of $s$ costs at most its initial value, at most $q$. Increases of $z$ cost at most $q$ since a force persists and each fresh position enters support once along a path.

Nodes containing $C$ and nodes containing **all** full records form at most two upward paths. Truncate one where they meet. Each costs at most $(A+3)q$ in unary charges on its edges, plus $A$ for a possible unary step into its bottom. The rest form a forest closed under retained descendants.

**Local case, counting possible offsets in the remaining forest.** Outside each such node are both $C$ and a full record. All present core positions and all $b$ tied units must stay visible. All fresh positions inside have units, so $z=0$. With $e$ isolated units inside, the only possible offsets are integers in
$$
                         [b-s,b-s+e].
$$
Continue each path through a child of largest mass $b+e$. This mass is positive and additive across disjoint unit sets. The number of distinct offsets visited per path is at most the size of the union of its intervals. Both ends are nondecreasing upward. At a step from $c$ to $v$ the increase of this union is at most
$$
             \Delta e+\min(\Delta b+s_c-s_v,e_c+1).
$$
Indeed when the new interval separates, only its own length is added. Otherwise the right endpoint pays the increase.

The initial lengths and $\Delta e$ telescope to the sum of $1+e$ at path tops. There are at most $q$ paths, one per terminal, and each isolate belongs to at most $1+t$ tops because a nonchosen child has at most half the parent mass. Falls of $s$ across all paths cost at most $q$ by the disjoint terminals. Tied units in omitted children cost at most $q$ in total. At a branching let $a'$ be the combined mass of the other retained children. The remaining term is at most $1+\min(a',e_c)$. The ones cost at most $q$. This accounts for $4q+p(1+t)$.

* If $a'\le(b_v+e_v)/K$, charge $a'$. Every charged unit passes to a child with at most $1/K$ of parent mass on descent. Hence all such charges total at most $qt/j$.
* Otherwise charge $e_c$. Even the chosen child has at most $(1-1/K)$ of parent mass. A given isolate can meet at most $Kt$ such steps, since $(1-1/K)^K<1/2$. This costs at most $pKt$.

For $p=0$ both minima vanish. This proves the bound $V$ on the sum of distinct offset counts. The path inequality now charges at most $(A+1)V+q$ since $z=0$ and the total falls of $s$ cost at most $q$. Adding all terms proves $M$. No factor $D$ multiplies the path sum at the crossing.

## 3. A matching construction with all tied positions visible

Use $B\ge2$ as a grouping factor implemented by successive **binary** joins, $d\ge1$ levels, $N=B^d$ base groups. Take integers $a>s\ge1$ with $Na\le f$, $Ns\le p$, $N\le u_1-r$. Here $s$ denotes isolates per group. Assume $m<f+1\le n$. For $h=1,B,\ldots,B^{d-1}$ and $2\le j\le B$ put
$$
 w_j(h)=\min(jhs,ha-1),\qquad W=\sum_h\frac{N}{Bh}\sum_{j=2}^B w_j(h).
$$
A sufficient condition for one locally at every rank is
$$
 b_0=\lfloor(n-N)/W\rfloor\in[1,A],\qquad
 \lceil(n-N-b_0W)/(m-1)\rceil\le f-Na .
$$

At the chosen rank take $N$ distinct nonselectors in its suffix. For each such position $z$ take the full variant flipping just $z$. Join it to a pair of units on $z$ and one tied position. Then add another $a-1$ tied and $s$ isolated units singly. All are exposed. These branches use disjoint unit records. Their full clauses are satisfied by their own $z$. Offsets run from 1 through $a+s$.

At level $h$ combine $B$ groups of $h$ bases each, one at a time. On joining group $j$ expose $X$ and all $jha$ tied positions. Hide **only** the isolates. Next return one isolate at each of $w_j(h)$ steps. Each step adds $b_0$ unused core units in at most $D-1$ fully exposed blocks of size at most $m$. No isolate's record is added twice. The support persists and the next join may hide it again.

The offset intervals $[jha,jha+w_j(h)]$ are disjoint in increasing order for successive $(h,j)$, starting above $a+s$. At the end of one level the last offset is below $(B+1)ha\le2Bha$. Different groups using the same offset have equal numbers of core units by induction. All internal nonunits already have a satisfying unit. Thus a table simply imposes its exposed forces with the other positions free. Matching the forces with signs, then the free positions, gives a single bijection for **all** partial inputs, including conflicts. The low blocks are fully forced.

After the final return, use a new tied unit per remaining piece of at most $m-1$ core units. Then join the rest of the fresh units individually. Each join increases the offset by one. Attach $C$ and the remaining core clauses singly at unchanged exposure, ending with empty exposure at the last join. Their units already satisfy them. Each singleton nonunit leaf has width in $(m,n]$ and a single-clause table. No tied position disappears while $C$ is exterior. This constructs a tree separately for each completion.

For an integer check put $c=\min(B,\lfloor(a-1)/s\rfloor)$, $z'=B-c$. Summing the two portions gives
$$
 W=d(N/B)\big[s(c(c+1)/2-1)+z'a\big]-z'(N-1)/(B-1).
$$

## 4. Leading terms and a counterexample to the linear estimate

If $\rho\to\infty$ with $\log\rho=o(\log q)$, choose $j=\lfloor\log\rho-2\log\log\rho\rfloor$ for large $q$. Then $pKt\le qt/(\log\rho)^2$, $j\sim\log\rho$ and $M\le(1+o(1))Z$. All linear terms in $mq$ are lower order. Section 2 excludes a reversal below $(1-\epsilon)n$ and excludes one at any rank there when $p\le q_0/8$ under the stated width condition. In the latter application $q=o(n/m)$, so $I\le n$. For $\rho\ge q^\epsilon$ instead take $j=\lfloor(\log\rho)/2\rfloor$ to get $M=O(mq)$. For $p=0$ this is immediate. The strict result follows directly from $M_s$.

Suppose $Z\ge(1+\epsilon)n$ in the first regime. For $q\ge P$ the [noon construction](2026-12-30-noon-review.md) suffices. Otherwise $q=\Omega(n/\ell^2)$, $\log q\sim\ell$ and $m<f+1\le n$ for large $n$. Choose
$$
 R=\lceil f/p\rceil,\quad B=R\lceil\log R\rceil,\quad
 d=\left\lfloor\log_B\frac{f}{B^2\ell^{k+2}}\right\rfloor,\quad
 N=B^d,\quad a=\left\lfloor(1-1/\sqrt{\log R})f/N\right\rfloor,\quad s=\lfloor a/R\rfloor .
$$
Then $R\sim\rho$, $d\sim\log q/\log\rho\to\infty$, $N\le u_1-r$, $Na\sim f$ and $Ns\le p$. Since $f/N\ge B^2\ell^{k+2}$, rounding $s$ costs a vanishing fraction. All but $O(R)=o(B)$ joins in each group have $w_j(h)=ha-1$. Consequently
$$
                  W\sim dNa\sim q\log q/\log\rho .
$$
Now $AW\ge n-N$ eventually and $W=o(n)$ because $q=O(n/m)$ and $\log\rho\to\infty$. The remainder needs at most $\lceil W/(m-1)\rceil=O(1+f/\log R)$ tied positions, covered by the reserved $f-Na$. Section 3 applies and proves the lemma.

**Counterexample.** Fix $L=1,D=2,r=2$, $p=\lfloor q_0/8\rfloor$ and $f=\lfloor c n\log\ell/(m\ell)\rfloor$ for constant $c>0$. Then $\log\rho\sim3\log\ell$, so $Z/n\to c/3$. For $c=1$ all four give two locally. For $c=6$ all four give one locally and two strictly by Section 2, since $mq=o(n)$. Yet $m(q+p\log n)=o(n)$. A child at the first crossing of $n-m-1$ has weight $\Omega(n)$ and every node above weight $m$ in that subtree has arity above $n$. This violates the proposed bound even before finishing the tree. The tied positions never need to be hidden to get the gain.

## 5. Proofs, originals and the independent review

**All sizes.** Keep verdict, proof roles and the original. For the [addition-only RUP convention](2026-12-29-dawn-review.md#6-which-partitions-are-complete), the disjoint individual counts are 1 and 2 for models, 1 through 3 for binary-join refutations and 1 and 2 for larger join caps. Every accepted completion has one minimum. Union on originals is exhaustive by model and refutation completeness. Different count classes overlap on precisely the originals attaining both counts. Recording the whole nonempty spectrum restores disjointness. This holds at every size even when some classes are empty. The even narrower first-conflict binary convention remains separate.

For the covered prefix tests, the extrema of each face give the exact set for each compatible context completion. Union over its completions preserves equality. Incompatible signs contribute nothing. Isolated tests distinguish unequal extrema. Hence the [face counts](../../experiments/results/cnf-opus-dec30-evening-review/bands.json) remain $2^r$ marked profiles, $4^r$ incidences on $3^r$ originals and $2^r+r2^{r-1}$ distinct response classes. In the square there are 4, 16, 9 and 8 respectively. These comparisons concern reoptimized minima. Substitution up to a signed isomorphism fixing the boundary transports all trees and masks, while a common local table or a single selected tree alone provides no such transport. Variable data can retain all marked records, wiring, signs and proof history. The narrow window, other attachment families, refutation substitution and arbitrary parameterizations prevent a general impossibility conclusion.

**N29-11.** With singleton leaves and binary joins, $Z_0=(x,z)$ with positive units distinguishes $U$ from $I,P$ strictly. Only $x$ alone is smaller and cannot distinguish them. The 137 two-fresh contexts with at most two nonunits are a restricted check. The [existing strict witness](../../experiments/claude_n29_09_biip.py) already uses only **three** fresh positions for BI versus IP. The two-fresh universe of $2^{16}$ normalized positive-marked nonunit subsets remains distinct from the 137 checks.

**N29-14.** Equality of one completed type identifies the nonunits up to signed boundary-preserving renaming, since completion changes only units. For fixed nonunits and boundary sign, take the image of the models obeying the original units in the orbit set of **all** models under nonunit symmetries. The restrictions need not be invariant under that group. The [independent enumeration](../../experiments/results/cnf-opus-dec30-evening-review/overlap.json) fixes private signs from a supplied model and only then considers the private swap. Of $2^{18}$ originals of widths one and two on three declared positions, 26,365 have models, with 31,632 distinct original/type incidences. The remaining 235,779 have no model. For each boundary sign there are 330 nonempty fibres. The 54,285 unordered distinct pairs split into 137 nested, seven incomparable overlapping (all two versus two), and 54,141 disjoint, including 1,268 disjoint two versus two. Distinct singleton profiles alone cannot imply distinguishable unions. Abstractly, rows 00 and 11 versus 01 and 10 give the same two column sets. Realizability is a separate question.

**N29-15.** Dropping the last use of a variable and dropping its declared unit are different operations. At local caps $(1,2)$, BI with $Z_0$ gives one. Removing $Z_0$ but keeping $(z)$ still gives one. Removing $(z)$ as well gives two. The conclusion about nonmonotonicity survives at fixed support. Start with $(x),(y),(x,y)$ and $(z)$. The counts with no added clause, then $(x,z)$, then also $(x,-z)$ are **1, 2, 1**. Thus deletions in the reverse chain move in both directions. All 31 proper subsets of the five nonunits of $K$ still fail to distinguish BI and IP when all three fresh units remain. Eight masks needed a fresh check.

## 6. Reproduction

~~~sh
python3 -B -m experiments.results.cnf-opus-dec30-evening-review.bands
python3 -B -m experiments.results.cnf-opus-dec30-evening-review.trees
python3 -B -m experiments.results.cnf-opus-dec30-evening-review.overlap
~~~

Each output reproduced twice and matches the [archive](../../experiments/results/cnf-opus-dec30-evening-review/). The three Opus scripts for N29-11, 14 and 15 also reproduced their submitted JSON twice. The arithmetic check compares 11,550 explicit sums with the closed formula and evaluates seven large parameter sets. At $n=2^{180}$, $L=1,D=2,r=2,p=\lfloor q_0/8\rfloor$, the obstruction excludes one through $f=72\,648\,057\,101\,041\,998\,613\,273\,182\,480\,442\,343\,268\,582\,199\,037\,474$ for $f>m$. A sufficient construction works at $f=628\,770\,771\,287\,116\,840\,261\,202\,777\,465\,662\,606\,401\,014\,289\,097\,168$. The gap between them is real uncertainty. Three parameter sets certify separation of the two visibility rules for all four marks. These are arithmetic certificates using the proved bounds.

The reduced replay separately checks 24 trees on all four marks across six configurations, 11,484 nodes and 576 returns. It checks support, exterior uses, record coverage and the exact forced/free or single-clause form at each arity. All 24 fail under strict exposure and all 24 fail when a tied position is illegally exchanged for an isolate without changing arity. Reduced trees omit the large lower-bound multiplicities.
