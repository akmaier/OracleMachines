# December 30, 2026 at 08:00 Berlin · How large must a separating attachment be?

**First open implication.** Does equality of the sets of attainable counts under every attachment force equality of the families of completed records at each boundary sign? In [the Gray example](2026-12-30-dawn-review.md), the edge $*0$ and square $**$ differ as families. A separator must give one common count on both endpoints and the opposite count somewhere inside. For an original context that has several compatible completions, its contributions from the endpoints must agree across **all** of them. A single compatible completion witnessing the difference can be pinned with its units.

**Lemma.** For the construction of Section 1 with $r=2$, and for either visibility convention, a separator requires a nonunit and more than $q_1=\Theta(n/(\log n)^4)$ occurrences of fresh variables in the completed attachment. On the *unchanged* dawn square with $n=2^{180},L=1,D=2$, the new argument excludes all attachments through **2,031,338,850** fresh occurrences. Existence above these bounds remains open.

The key is to follow variables **absent from the support**. A hidden variable can return under local exposure. An absent variable enters the support at most once on an upward path. This replaces the quadratic term in the earlier bound and handles repeated fresh variables in arbitrary clauses.

## 1. Statement and inherited construction

Use [the record convention](2026-12-29-dawn-review.md#1-observation-and-claims). A completed model adds all model units, merging duplicates. A tree groups records into leaves of sizes 1 through $L$ and joins of fan-in 2 through $D$. Each node exposes any part of its support containing every position shared with exterior records. Strict exposure additionally requires every parent position to be exposed by a child. At each arity identify tables of unit propagation on **all partial inputs** up to one signed bijection. The outputs are conflict or newly forced exposed literals. Minimize the maximum number of classes at any arity over all admissible trees and exposures to obtain $b$. On completed models $1\le b\le2$ by joining units first and attaching clauses one at a time.

Identify only the named position $x$. Count fresh literal occurrences $I$ in the normalized completed attachment, including each fresh unit once, excluding $x$ and ignoring duplicate records. For a compatible completion the shared unit is already in the core. Every new record contains a fresh variable. Thus the number of new records and the number of fresh variables are each at most $I$. If a context has several compatible models, its completed widths and $I$ are the same for each, since the nonunits stay fixed and the units cover all positions.

Fix $L\ge1,D\ge2,r\ge1$. Write $k=2^r$, $\ell=\lceil\log_2 n\rceil$, $m=8\ell$. For $t\ge1$ put
$$
 B(t)=(2t-1)Dm+((D-1)m+3)t(1+\lfloor\log_2 t\rfloor),\qquad B(0)=m.
$$
Write $K=4D^2$ and set
$$
 q_0=\left\lfloor\frac{n}{32K^k\ell^{k+1}}\right\rfloor,\quad
 T_i=D B(q_{i-1}),\quad u_i=T_i+r+L,\quad
 q_i=\left\lceil\frac{u_i}{m-1}\right\rceil,\quad 1\le i\le k .
$$

**Claim.** For every sufficiently large $n$ and any order of the $k$ selector marks there is one signed original on $n$ positions such that

* mark $i$ has $b=2$ for every compatible completed attachment of cost $I\le q_{i-1}$, even locally,
* mark $i$ has $b=1$ for every attachment of $q\ge q_i$ isolated units, even strictly.

Use [the signed construction](2026-12-29-afternoon-review.md#3-an-unbounded-family-on-one-signed-original) with the new $u_i$ and [arbitrary selector order](2026-12-30-dawn-review.md#realizing-an-arbitrary-order). Only the $r$ positions just before $x_n$ are free. All other units are positive. All nonunits contain positive $x=x_1$. For each $m<j<n$ keep $4Ln$ records, one prefix chain clause and the rest ordinary clauses on the pairwise incomparable supports, positive on $x,x_n$. At full width keep $8L^2n^2$ records. The anchor at rank $i$ contains positive $x$, literals false on that selector mark, and negatives elsewhere. Include each single flip of a nonselector in the last $u_i$ positions, filling the remaining places with multiple flips in group 1.

For large $n$, $q_0\ge1$. For $1\le t<n$, $B(t)\le 2Dm\ell t$. Hence for $t=q_{i-1}$ we have $t<q_i\le K\ell t$ for sufficiently large $n$ at the fixed caps. Inductively $q_k\le n/(32\ell)$, so $u_k\le n/4$. The required $\sum_i(1+u_i-r)$ records fit and $2^{u_1-r}-1-(u_1-r)$ fillers suffice. Also $n-u_k>m\ge\max(L,r+2)$ and $2^{m-1}\ge4Ln$. For each fixed $i$, $\log q_i=\Theta(\ell)$, so $q_i=\Theta(n/\ell^{k+1-i})$. All strict upper trees from [the block construction](2026-12-29-afternoon-review.md#4-lower-and-upper-bounds-over-the-permitted-trees) apply. The $q_i$ blocks hold up to $m-1$ suffix units apiece plus a fresh unit each. The ordinary records are satisfied once $x_n$ is present, other groups at a differing selector, and same-group variants at a changed nonselector. The residual prefix chain and all its exposures are unchanged. Extra isolated units join at empty exposure.

## 2. Lower bound for every grouping

Suppose a tree attains one class per arity. Give a node weight $w$ equal to the number of core units inside it. Use [the midnight obstruction](2026-12-30-midnight-review.md#2-a-logarithmic-lower-bound-on-context-size) for
$$m<w\le T_i\le n/2.$$
It still applies. With $a\le I\le n$ new records, the clean-leaf inequalities are
$$
4Ln-1>(L-1)(2n-1-m+a),\qquad
8L^2n^2>(L-1)((n-1-m)4Ln+n+a).
$$
Charging all new records as exceptions leaves arities $m+1$ through $n$ occupied by tables with no empty-input force and between one and $L$ conflicting total inputs. Each node in the weight range has arity greater than $m$. If a full clause is outside, every internal unit is visible. Otherwise every core position whose unit is outside is visible. To remain at arity at most $n$ no internal unit could be exposed. A visible $x$ then gives at least $1+u_i-r-w>L$ conflicting total inputs from the anchor and flips. With hidden $x$ its unit satisfies every core clause, so the conflict count is a multiple of $2^{n-w}>L$, possibly zero. **Every such node therefore has arity above $n$.**

### The offset identity

Write the arity as $n+h$, $h>0$, and $f_h$ for the common number of forces on empty input at this arity. At a node with support $V$ put

* $t$ equal to the number of fresh literal occurrences inside,
* $s=n-|V\cap X|$ for the core set $X$ of size $n$,
* $z$ equal to the number of fresh positions in $V$ unforced on empty input.

Then $s+h\le t$. At empty input the only forced core positions are the $w$ units and possibly one additional $x$ (indicator $\delta$). Indeed, compatibility prevents forcing $x$ false, the ordinary and chain records can only newly force $x$, and there are at least two open core positions before any such extra force. Every position in $V$ omitted from exposure has its unit inside, since an exterior unit would make it shared. Consequently **all unforced positions in the support are exposed**, giving
$$
 n+h-f_h=n-s-w-\delta+z,\qquad
 y=w+s-z=f_h-h-\delta .
$$

### Charging paths

In any subtree of weight at most $T_i$ retain the nodes of weight greater than $m$. If empty, the subtree weighs at most $m$. Otherwise they form a tree. Every terminal has positive $t$, and occurrences in disjoint subtrees are disjoint even if their variables repeat. There are at most $I$ terminals and $I-1$ branching nodes. Charge each retained node its weight less the sum of its retained children's weights. These charges telescope to the weight of the subtree. Each terminal or branching node contributes at most $Dm$, since omitted children weigh at most $m$ and $L\le m$.

At each retained nonterminal choose one child maximizing $t$. The chosen edges partition the vertices into paths. An unchosen child has at most half the parent's $t$, by additivity on disjoint record sets. For each path write $S$ for the $t$ at its top, nearest the root. Each occurrence belongs to at most $1+\lfloor\log_2 I\rfloor$ path tops. Thus $\sum S\le I(1+\lfloor\log_2 I\rfloor)$. For $I=0$ no node can be retained.

It remains to bound charges at nodes with just one retained child. On a given path let $A=(D-1)m$ and
$$
 J=\bigcup_{h\text{ occurring on the path}}
 ([f_h-h-A,f_h-h]\cap\mathbb Z),\qquad H(v)=|\{j\in J:j\le v\}|.
$$
There are at most $S$ different $h$, so $|J|\le(A+1)S$. Write $a=s-z$. On a chosen edge from child $C$ up to parent $P$, let $d$ be the parent's charge if unary in the retained tree and zero otherwise. Then $0\le d\le A$ and $w_P-w_C\ge d$. The last $d$ integers through $y_P$ belong to $J$ even for $\delta_P=1$. Hence $H(y_P)-H(y_P-d)=d$. Since $y_C\le y_P-d+a_C-a_P$ and $H$ is nondecreasing and 1-Lipschitz,
$$
 d\le H(y_P)-H(y_C)+(a_C-a_P)_+ .
$$
The inequality includes branching parents, so the potential telescopes along the *whole* path. The sum of downward changes of $a$ while moving up is at most $2S$. Indeed $s$ only decreases from at most $S$. An already forced position stays forced on extending a compatible block, since the same propagation steps remain justified. Thus increases of $z$ can only come from fresh positions entering the support for the first time, at most $S$ in all. The unary charges on this path sum to at most $(A+3)S$.

Summing proves the subtree bound $B(I)$. Take a lowest node of weight greater than $T_i$, which exists since the whole tree weighs $n$. Each of its at most $D$ children weighs at most $B(I)$, giving weight at most $D B(I)\le D B(q_{i-1})=T_i$. This contradiction proves the claim without any restriction on where fresh variables recur.

## 3. What the bound separates

At cost $\le q_0$ all marked responses agree. At cost $\le q_1$ **only the first mark can vary**. At the pinned isolated tests $U_{q_j}$ exactly the first $j$ marks give one. Adding isolated units preserves one. Consequently at every isolated count the set returned by a face depends only on its earliest and latest ranks. The $k-1$ interior tests distinguish every pair of unequal extrema. Arbitrary attachments through $q_1$ still give equal sets on faces sharing extrema. Such faces have the same membership of the first mark and agree on whether any later mark occurs. Taking unions over compatible context completions preserves this equality. With no compatible completion all answers are empty.

Thus [the extrema classification](2026-12-30-dawn-review.md) is exact for the combined tests, at every sufficiently large size. All $2^r$ marked completions are individually distinguished. The $3^r$ faces overlap as sets of models, with $2^r$ memberships per model and $4^r$ marked original and model pairs in total. Grouping by extrema partitions the **originals** disjointly. Lexicographic order gives $3^r$ classes, reflected Gray order gives $2^r+r2^{r-1}$. In the latter order the $2^{r-1}$ faces containing the first and last marks agree. Every informative additional test on this class needs cost above $q_1$ and a nonunit. This proves the lemma.

On $p$ fresh positions, each position occurs in at most $2\cdot3^p$ distinct normalized records, counting both signs, with the other $p$ coordinates including $x$ absent or signed. Thus every $p$ with $2p3^p\le q_1$ is also excluded. For fixed $r$ this covers $\log_3 n-O(\log\log n)$ positions. The occurrence bound is much stronger for sparse attachments.

For $L=1,D=2,r=2,n=2^{180}$, the old $T_2=205136785160496$ permits $2B(I)\le T_2$ through $I=2031338850$, although $U_{2158362}$ already separates the first mark from the rest. The previous all-context bound of 20 fresh positions remains valid there. The **new suffixes** at the same $n$ exclude 77 fresh positions regardless of density. Neither calculation gives a sufficient separator. These very large examples use integer inequalities only.

**Scope of coverage.** For every size the [unattached count classification](2026-12-29-dawn-review.md) still gives exactly one verdict and one minimum per completed proof. Projected count classes cover the originals by existence of models and completeness of the accepted refutations. Different counts can overlap on one original. Taking the entire set of attained counts gives disjoint classes. SAT admits spectra $\{1\},\{2\},\{1,2\}$, as does UNSAT when $D\ge3$. Binary UNSAT additionally admits $\{2,3\},\{1,2,3\}$. These are ranges across sizes. The path argument uses the unit for every variable in a model completion and makes no corresponding assumption on refutations.

Any decoder that preserves the tested values, with the original fixed and no additional varying data, needs at least $2^r$ distinct inputs for its marks, regardless of how they are grouped. An unrestricted parameter may carry the selector signs, clauses, attachment and proof data. Nothing here excludes finite rule sets with such data. A local node table, the minimum over regroupings of one proof and the set of minima over all proofs have separate quantifiers. Discovery is outside the claim.

## 4. A correction and a complete small comparison

[N29-20](2026-12-30-N29-20-spokes.md) considers positive units 1, 2, 3 with spokes $(1,2),(1,-3)$ or $(1,-2),(-1,3)$. Fix $L=1,D=2$ locally and complete the context by positive units. Signed renaming puts any compatible marked context in this form. The 675 small and 16 named comparisons agree with the submitted values. The scratch pass only recorded equality. Its stronger summary that both values were always one is false.

| Context domain | Both one | Both two | Different |
|---|---:|---:|---:|
| All subsets of the 16 compatible nonunits on 1, 4, 5 | 65,536 | 0 | 0 |
| One or two nonunits together using 1, 4, 5, 6 | 1,281 | 102 | 0 |
| Named attachments | 16 | 0 | 0 |

For instance $(-4,5,6),(-1,4,-5,6)$ needs two on both sides. The 1,383 cases break into 303 orbits under fresh permutations. For 277 orbits we check a one-table tree on each side on all partial inputs. For the other 26 we use [the signature obstruction](../../experiments/results/cnf-opus-dec29-morning-review/) on both sides. At a fixed arity, total nonconflicting inputs and empty-input force counts must agree. Enumerating all binary splits and legal exposures gives no root on these 52 tests. The general upper bound gives two. This leaves 43 versus 45 local classes open.

**Why the two-fresh check is exhaustive.** There are nine binary and seven ternary records after normalization. Without ternaries the [width argument](2026-12-30-midnight-review.md#a-necessary-width-condition-for-the-two-spoke-question) applies to all 512 subsets. Otherwise use the 176 and 85 intervals of masks in the [certificate file](../../experiments/results/cnf-opus-dec30-morning-review/trees.json). A base tree already has both occupied leaf widths. To add an extra clause, locate an internal node exposing its support, with none of those positions hidden at any descendant containing them. On empty propagation there, either the clause is satisfied or a surviving residual clause is contained in it.

Insert a single-clause leaf at that node, keeping the previous exposure at the new join. Every previous descendant that now shares a variable exposes it. Exterior subtrees already had the same variables opposite them, and ancestor supports stay fixed. For any partial input, run the old empty implications first, or detect conflict. After those implications, a satisfied clause does nothing and a superset cannot force or conflict before its subset does. This works also at ancestors with more records. Thus each insertion preserves the table and all insertions can be made independently. The [checker](../../experiments/results/cnf-opus-dec30-morning-review/spokes.py) validates base and fully expanded trees, verifies these local conditions and unions the mask intervals explicitly. Both unions cover all 65,536 masks, including the binary-only part. This is a finite statement about two fresh positions.

## 5. Audit and replay

The submitted [P30-01](2026-12-30-P30-01-windows.md), [P30-02](2026-12-30-P30-02-charge.md) and [P30-06](2026-12-30-P30-06-order.md) outputs reproduced byte for byte, as did the midnight sizes, dawn order and pinned comparisons, and evening counts. The window proof, the earlier isolated charge argument and the ordering proof stand. Use the anchor count as a **lower bound** since further conflicts are possible.

One qualification to P30-02, Section 4, concerns the constant for the *old* recurrence. The two displayed inequalities alone do not imply $q'\le4(D+1)q^2$. For $L=r=1,D=1024,n=2^{130},q=m=1040$ they hold, yet the old ceiling is 14,190,392,128 against 4,434,560,000. This is a numerical counterexample to that intermediate estimate under the stated inequalities, without claiming this $q$ is reached by the old sequence. For fixed caps, $q\ge m$ and $q<n$, the old bound $R(q)$ is $O_D(mq^2)$, which gives the needed $q'=O_D(q^2)$.

Run from the repository root with assertions enabled and compare stdout to [paths.json](../../experiments/results/cnf-opus-dec30-morning-review/paths.json) and [spokes.json](../../experiments/results/cnf-opus-dec30-morning-review/spokes.json).

~~~sh
python3 -B -m experiments.results.cnf-opus-dec30-morning-review.paths
python3 -B -m experiments.results.cnf-opus-dec30-morning-review.spokes
~~~

The [path controls](../../experiments/results/cnf-opus-dec30-morning-review/paths.py) check five size choices including nonpowers of two, the previous square, Gray faces through seven selectors, 7,460 miniature exposures, 23,156 block inclusions, 56,328 potential inequalities and binary path masses through 512. They test ingredients separately. Sections 1–3 supply the quantifiers over trees and sizes.
