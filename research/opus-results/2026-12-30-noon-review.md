# December 30, 2026 · Noon review · One binary clause cannot separate the Gray edge

**Afternoon correction.** In Section 3 use $6q+m+5$ in place of $6q+m+2$ throughout the strict singleton calculation. A terminal may receive its only fresh positions from the clause. Allow $q+1$ terminals and $q+f$ absent entries, with $f\le2$. The [corrected proof and replay](2026-12-30-afternoon-review.md#5-binary-clauses-and-positive-stars) preserve the conclusion. The noon files record the original calculation.

**First open implication.** Does equality of the sets of responses under all attachments imply equality of the families of completed records at each boundary sign? In the [morning construction](2026-12-30-morning-review.md) the two endpoints $00,10$ are a proper subfamily of $00,01,11,10$. No number of isolated units distinguishes that edge from the full square.

**Theorem.** Adding **one arbitrary compatible binary clause** to any number of fresh units still cannot distinguish them. This holds under both visibility rules, at any fixed leaf and fan-in caps, on the morning family for every sufficiently large core size. More generally, at every fixed selector count, every such column on the marks is a prefix of ones followed by twos in the prescribed order, allowing either part to be empty. This closes both windows in [P30-12](2026-12-30-P30-12-binary.md).

The same conclusion holds for **every single clause with a true fresh literal**, with no bound on its width. Section 5 confines any one-clause counterexample to a specific range of long clauses whose only true literal is the shared $x$. None of these statements assumes that a separating attachment exists.

## 1. Setting and sizes

Use the [morning proof](2026-12-30-morning-review.md#1-statement-and-inherited-construction), including its suffix sizes and signed clauses. A completed witness adds every model unit to the normalized signed original, identifying duplicates. Gluing shares only $x=x_1$. Allow all regroupings into leaves of one through $L$ records and joins of two through $D$ children. Each interface is a subset of its support containing every position shared with exterior records. Strict visibility additionally requires every parent position to be exposed by at least one child. Local visibility permits a hidden position to return.

A table records conflict or the new exposed forces on every partial input under unit propagation on the block. Identify tables by one signed bijection. The observation $b$ minimizes over all legal trees the largest number of distinct tables at any one arity. Completed models have $b=1$ or $2$. An upper tree certifies one. A proof that no such tree exists certifies two. The statements below concern this observation on supplied proofs.

Fix $k=2^r$ marks in any prescribed order. On the $n$ core positions $X$, only the $r$ selectors just before $t=x_n$ vary. The unit on $x$ is positive. Use $\ell=\lceil\log_2 n\rceil$, $m=8\ell$, $A=(D-1)m$ and
$$
 B(p)=(2p-1)Dm+(A+3)p(1+\lfloor\log_2 p\rfloor),\qquad
 q_0=\left\lfloor n/[32(4D^2)^k\ell^{k+1}]\right\rfloor .
$$
For $1\le i\le k$ put $T_i=D B(q_{i-1})$, $u_i=T_i+r+L$ and $q_i=\lceil u_i/(m-1)\rceil$. Thus $u_k\le n/4$, $q_i=\Theta(n/\ell^{k+1-i})$, and all the $q_i$ tend to infinity. The extra clause has width $d\ge2$ and uses $f$ of the $q$ fresh positions, optionally also $x$. Normalize fresh signs so their units are positive. Compatibility is with this **particular** completion.

Recall the signed construction. Every nonunit contains $+x$. At each width from $m+1$ to $n-1$ there is a prefix chain $E_j=(x,-x_2,\ldots,-x_j)$ and ordinary clauses positive on $x,t$ with the prescribed incomparable supports. At full width the anchor of rank $i$ has every literal except $x$ false at that mark. Single flips on the nonselectors of its $u_i$-suffix and the other groups are as before. Once that suffix is bound, the anchor reduces to $E_{n-u_i}$, every other full clause and ordinary clause is satisfied, and each longer chain is satisfied or has the same residual.

Throughout a lower argument assume one table per arity. We use [occupancy and the anchor obstruction](2026-12-30-midnight-review.md#2-a-logarithmic-lower-bound-on-context-size). The lower arguments have at most $n$ new records, so every arity $m+1$ through $n$ forces nothing on empty input and conflicts on between one and $L$ total inputs. If $w$ counts the core units inside a node, every node with $m<w\le T_i$ must have arity above $n$. In fact the same holds for $1\le w\le T_i$ whenever the node contains a core nonunit. If a full clause is outside, the support of that core nonunit and the internal core units must all be exposed. Otherwise the $n-w$ exterior core units must be exposed and the anchor or hidden-$x$ argument applies. The visible anchor gives at least $1+u_i-r-w>L$ conflicting total inputs. The hidden case gives zero or a multiple of $2^{n-w}$.

## 2. A path bound that counts the extra clause only once

Write
$$
 R(q)=(2q+1)Dm+A+(A+3)\left(2q+\left\lceil q\,\operatorname{bitlength}(q)/2\right\rceil\right)
$$
with bit length zero at zero. In any subtree of weight at most $T_i$ the weight is at most $R(q)$. The same statement holds with a different weight ceiling $\le n-m$ whenever all nodes in the corresponding range above $m$ have arity above $n$.

Retain the nodes of weight above $m$. If none remain the bound is immediate. Otherwise charge each retained node its weight less its retained children's weights. At most $q+1$ disjoint terminals are possible, since each needs a fresh unit or the extra clause. Terminals and branching nodes together cost at most $(2q+1)Dm$.

For clarity, the path calculation in the [morning review](2026-12-30-morning-review.md#charging-paths) only needs a bound $S$ on the number of **distinct** fresh positions at the path top. Write the arity as $n+h$, the common empty-input force count as $F_h$, the number of absent core positions as $s$ and the number of unforced fresh positions in the support as $z$. Hidden positions have their units inside. Only the internal units and possibly one additional $x$ can be forced on the core, since every core nonunit contains $+x$ and compatibility prevents forcing $-x$. Therefore
$$
 y=w+s-z=F_h-h-\delta,\qquad \delta\in\{0,1\}.
$$
The path uses at most $S$ values of $h$. In the union of the integer intervals $[F_h-h-A,F_h-h]$ count the integers up to $y$. This potential pays the unary charges along edges of the path apart from the falls of $s-z$ moving upward. Those falls total at most $2S$ since $s$ only decreases and a forced position stays forced. A fresh position can first enter the support only once. This gives $(A+3)S$ for the unary charges whose child is on the path.

The retained nodes containing the single extra clause form one path, possibly empty. Charge this path with $S=q$. If its bottom has a unique retained child off the path, allow one extra $A$ for that edge. The remaining components have disjoint fresh units and no extra clause. In each, continue paths via a child with the largest fresh-unit count. Their path-top counts sum to at most
$$q+\tfrac12 q\log_2 q$$
for $q\ge1$. Indeed the component tops sum to at most $q$. Each additional path top is an unchosen child. With child counts $a_j$ summing to $a$ and $p_j=a_j/a$, the fraction on unchosen children is $1-\max p_j\le H_2(p)/2$, where $H_2$ is Shannon entropy in bits. For a largest part at least half, coarsen to it and its complement and use concavity of binary entropy. Otherwise $H_2(p)\ge-\log_2\max p_j\ge2(1-\max p_j)$. Thus the remaining costs telescope against $v\log_2 v/2$, using $a$ at most the parent count. Zero mass contributes zero. This proves $R(q)$ independently of the width of the one exceptional record.

At fixed caps $R(\lfloor5p/4\rfloor)/B(p)\to5/8$ along each $p=q_i$. In particular
$$q\le\lfloor5q_{i-1}/4\rfloor\quad\Longrightarrow\quad b_i=2.$$
Otherwise a lowest node above $T_i$ would have at most $D$ children each weighing at most $R(q)$, a contradiction. This additional margin matters even for a single binary clause.

## 3. Binary clauses under local and strict visibility

Use $F_j$ hereafter only for a fully forced table on $j$ positions. A single binary clause with both positions visible has a different table from $F_2$. Signed permutations identify all single-clause tables of the same width.

### Local upper tree and a boundary correction

For rank $i$, $q_i+f+1$ fresh units suffice. Reserve the $f$ clause positions and an isolated helper. Partition the suffix into $q_i$ blocks of 2 through $m-1$ core positions with $t$ in the first, possible for large $n$. In each block join its first unit with its fresh marker, hiding the marker, then add its second unit, exposing all three. Continue fully exposed. This uses $F_1,F_3,\ldots$ and avoids $F_2$. Join the blocks to the anchor in turn at arities $n+1,\ldots,n+q_i$. Attach the remaining records and descend as in [the earlier construction](2026-12-29-afternoon-review.md#4-lower-and-upper-bounds-over-the-permitted-trees). The unit block on 2 through $m+1$ uses the helper in the same way, hiding it again when the third core unit enters. At the end $x$ is forced.

**Correction to P30-12.** When the new clause uses $x$, the join with the actual unit on $x$ must still expose $x$. The claimed empty exposure there is illegal while an exterior clause contains $x$. Keeping $x$ costs only $F_1$. Join the new fresh unit, exposing $x$, that position and any private core position, then attach the clause at empty exposure. For a fresh-only clause the old core root can be empty. Join the first fresh unit exposing it, then the second exposing both and $x$, then the clause at empty exposure. Extra isolated units join at empty exposure.

Now $q_i+f+1\le\lfloor5q_i/4\rfloor$ for large $n$. If a later rank can give one, all earlier ranks already give one. This closes the two local windows, including every count next to $q_1$ and $q_3$.

### Strict upper trees when $D\ge3$ or $L\ge2$

For $D\ge3$ a ternary start constructs every required block without $F_2$. For a true fresh literal, use the clause positions as markers, keep them exposed and attach the satisfied clause before descending. If the clause is $(x,-a)$, join it separately to the fresh unit on $a$, exposing only the now forced $x$. Join that arm to the core at the end with $x$ still exposed below the join.

For $L\ge2$ a second option works even with binary joins. Put the new clause with a true fresh literal **in the anchor leaf**. Its arity is $n+f$, unique. Put the $f$ fresh units in the first block along with one new marker, starting the block joins at $n+f+1$. Limit core pieces to $m-3$ units. Low blocks can now use $F_2$ because there is no separate binary leaf. For $(x,-a)$ pack the clause with the unit on $a$, exposing $x$ as above. Both constructions need at most $\lceil u_i/(m-3)\rceil+2$ fresh positions, below the same cutoff for large $n$.

### Strict singleton leaves and binary joins

Here the binary leaf rules out $F_2$, and a pure unit block cannot grow past arity one under strict visibility. We give different lower and upper arguments.

**Lower.** For $q\le 3(u_{i-1}+1)+1$ and $i\ge2$, a subtree of weight at most $T_i$ has weight at most
$$S(q)=6q+m+2.$$
Retain nodes with weight at least two containing a core nonunit. They have arity above $n$ by Section 1. An omitted subtree weighs at most one unless it contains the extra clause. Indeed, without a core nonunit its core units are shared with exterior full clauses. If it consists only of units, a lowest exposure of size at least two would have exactly size two by strict binary joining, impossible. Even with the extra clause it weighs at most $m$, since its support is at most $T_i+q+1<n$ and occupancy forbids a larger fully exposed core weight.

If there are no retained nodes the claim follows. Otherwise at most $q$ disjoint retained terminals are possible. Their children contribute at most $2q$ units at one each. Branching nodes have no omitted children. Among **all** omitted children at most one contains the extra clause, costing at most $m$ additional units. Of the remaining unary siblings, at most $q$ contain fresh units. A positive contribution from any other sibling must be a lone core unit. A sibling with a core nonunit and positive weight would require arity above $n$ despite containing no fresh positions.

* At most $q$ lone units introduce previously absent positions. Assign each to a retained terminal below the edge. At each terminal at most its number of fresh positions can be absent, and the units have distinct names.
* At most one lone unit was already forced, namely $x$.
* Otherwise the unit was exposed by the retained child since the unit itself was outside. Strict visibility makes the parent exposure a subset of that child's. At unchanged arity the new force would change the common table. Thus some position drops. Once dropped it cannot reappear, since all its occurrences are already inside and strict visibility forbids a return. Across the whole retained subtree at most $q$ fresh positions and at most $q$ core positions drop, the latter because its top still exposes more than $n$ positions.

These contributions give $S(q)$. Since $2S(3(u_{i-1}+1)+1)<T_i$ for large $n$ by the growing logarithmic factor in $B$, the lowest crossing again precludes one.

**Upper.** At rank $i$ use $u_i+1$ distinct full records starting with its anchor. Give each three separate fresh units in succession, using the common tables at $n+1,n+2,n+3$. Each is one full clause with forced fresh coordinates, equivalent under a signed bijection. For a clause with a true fresh literal take its fresh units from the first triple and attach it there. It is already satisfied. For $(x,-a)$ reserve one extra fresh unit and form the separate arm forcing $x$.

Start with the first triple and its full record. For $j=1,\ldots,u_i$ join the next such subtree, then add suffix unit $j$, dropping one used fresh position. The two successive arities are
$$ n+2j+4,\qquad n+2j+3.$$
All are distinct and above $n+3$. No equality test within those arities is needed. The remaining full and ordinary records are now satisfied. Descend the residual prefix chain, this time continuing with single units all the way to $E_1$. The last binary residual is a single-clause table and agrees with the extra leaf. Nothing hidden returns. Thus $3(u_i+1)+1$ fresh positions suffice and the strict lower covers this entire amount at every later rank.

## 4. Wider clauses

Assume $d\ge3$. A fully exposed unit block can avoid $F_d$ at every size except $d$ itself. If the target exceeds $d$, build to $d-1$ and join a pair to reach $d+1$, then continue singly. This uses $F_2$, now available. Put
$$
 a_i=\lceil u_i/(m-2)\rceil+1,\qquad P=\lceil n/(m-2)\rceil+2 .
$$
For $q<P$ we have $d\le q+1<n$ at large $n$.

**A true fresh literal.** For $q\ge a_i$, divide the suffix into pieces of at most $m-2$ positions. Put one fresh marker into each and avoid block size $d$. Use pieces of $m-2$ core units unless $d=m-1$, in which case use $m-1$ core units. If the last piece has size $d-1$, split it into $1,d-2$. Thus $a_i$ markers suffice. Join the blocks at successive high arities and add all remaining fresh units singly at increasing arities. Now the clause is satisfied. Attach it and descend as before. If $d=m$, descend one extra step to $E_m$ and finish with the $m-1$ prefix units. Otherwise use the block of $m$ units, skipping $F_d$ internally if necessary. Single-clause tables of width $d$ agree. The construction is strict.

**Many fresh units.** For $q\ge P$ all marks give one even when the sole true literal is $x$. Start with one full leaf and use the same pieces on **all $n$ core units**, including $x$. Keep every position visible. When $d>n$, use pieces of at most $m-2$ and skip arity $d$ by taking two markers at the step that would reach it. If that step comes after the pieces, add a pair of fresh units there instead of one. A second marker is available since $n+q>d$ and the piece count leaves at least two spare markers. When $d\le n$ the previous block-size adjustment suffices. At the top all units are bound. Attach all remaining records singly since they are satisfied. Use empty exposure at the last join. There is only one table at each used arity.

## 5. Only one polarity and an intermediate range remain

Suppose $q<P$. For a true fresh literal, $a_i\le\lfloor5q_i/4\rfloor$ and Sections 2 and 4 suffice. Otherwise the only possible compatible clause is
$$
 C=(x,-v_1,\ldots,-v_f).
$$
Let $p=q-f$ count isolated positions. A separate arm for $C$ gives the upper tree once **$p\ge a_i$**. While more than $m$ negative literals remain, add their units singly and hide the consumed positions. The residual is a single clause of the next smaller width. Join the remaining at most $m$ units as a block, exposing only $x$. For $d\le m$ the block has just $d-1$ units. For $d>m$ the residuals stop at width $m+1$. Thus there is no clash with forced blocks. Join the forced $x$ to the main tree at the end.

**Localization lemma.** Suppose $D R(q)\le n-m-1$. Then one at rank $i$ requires $p>\lfloor5q_{i-1}/4\rfloor$.

Indeed in a one-table tree there must be a node with $m<w\le n-m-1$ and arity at most $n$. Otherwise the extended bound of Section 2 applied to the children of a lowest node above $n-m-1$ gives a contradiction. This node contains all full records, since an exterior full record would expose $w>m$ forced positions. Therefore it exposes all $n-w\ge m+1$ exterior core positions.

The node cannot contain $C$. A hidden $x$ would satisfy every nonunit, leaving zero conflicts on total exposed inputs. If $x$ is visible, no internal unit is visible. All unbound fresh positions of $C$ are exposed. Set $x$ false and those positions true. The others of $C$ have their positive units inside. This falsifies $C$ with at least $2^{n-w-1}>L$ choices for the other exterior core units. Consequently $C$ is outside. Every internal fresh unit of $C$ would be exposed, also impossible. The node therefore contains only isolated fresh units. Its weight exceeds $T_i$ by Section 1. Within it a lowest crossing of $T_i$ and Section 2 using $p$ instead of $q$ give the claimed bound.

Together the upper and lower bounds on $p$ enforce the same prefix property. Hence for $k\ge2$ an informative one-clause test on two faces with equal extrema requires **all** of
$$
 d\ge3,\quad C=(x,-v_1,\ldots,-v_f),\quad
 D R(q)>n-m-1,\quad q<P,\quad p<a_{k-1}.
$$
If the last inequality fails, all ranks through $k-1$ give one and the last rank alone cannot break the prefix. This is a necessary range. We have no example inside it. In particular these bounds cover any fixed width at all $q$ for all sufficiently large $n$. Indeed $R(4a_{k-1})/B(q_{k-1})\to2$ and $D B(q_{k-1})<u_k\le n/4$. Thus $q>4a_{k-1}$ for large $n$, $f>3q/4$ and $q=\Omega(n/\ell^2)$ from the condition on $R$. For $L=1,D=2,r=2,n=2^{180}$ the [integer checks](../../experiments/results/cnf-opus-dec30-noon-review/bounds.json) leave only $6.06\cdot10^{48}<q<1.07\cdot10^{51}$ and $p<7.49\cdot10^{43}$, rounded outwards.

## 6. Projection, scope and checks

Each earlier rank gives one whenever any later rank gives one under the covered tests. This was proved separately for every compatible mark of the context. The set on each face is therefore the set from its two extreme vertices. Taking unions over context completions preserves equality. Opposite boundary signs give the common empty answer. Conversely isolated-unit tests are still included and distinguish every pair of unequal extrema. These give exactly the same classes on originals as in the [order theorem](2026-12-30-dawn-review.md). In Gray order, $2^r+r2^{r-1}$ classes partition the $3^r$ faces. The $2^r$ distinct vertex profiles cover the marks, each in $2^r$ faces, for $4^r$ incidences. In the square there are four distinct vertex profiles, eight classes on nine originals and sixteen incidences. Equality on common extrema need not give a common proof tree.

The [unattached verdict and spectrum classification](2026-12-29-dawn-review.md) still covers every size. Each accepted model or addition-only RUP refutation has one minimum count. The projected classes of these counts can overlap on one original. Recording the whole set of attained counts makes the verdict and spectrum classes disjoint. The current argument uses model units, and gives no new refutation substitution theorem. Any grouping preserving all the isolated observations must distinguish the marks in its combined label and parameters. Signed records, incidence, units and proof history may be carried in variable data. Finite labels with unrestricted data remain possible. Neither the general implication nor impossibility for all such schemes follows.

**Opus review.** [P30-09](2026-12-30-P30-09-paths.md) and [P30-12](2026-12-30-P30-12-binary.md) reproduced byte for byte. The earlier path proof stands. The local upper tree in P30-12 needs the boundary correction in Section 3. The lower estimates above supersede its unresolved windows. Independently checked [P30-03](2026-12-30-P30-03-edge.md) and [P30-04](2026-12-30-P30-04-pairs.md) on 143 labelled columns. These are 139 distinct contexts and 79 orbits under fresh-variable swapping. On ten vertices the [certificates](../../experiments/results/cnf-opus-dec30-noon-review/column-trees.json) cover 790 cells. We replayed 298 upper trees on 293,216 partial inputs and found no possible root in 492 lower checks over 1,489,684 nonempty subsets under the necessary signatures. All submitted values agreed. The four pairs agree on every column. Square 16 gives 36 constant-one, 12 constant-two and 95 paired columns in the submitted labelling. The 635 of 648 within-square comparisons stand.

**Reproduction.** Run each module from the root with assertions enabled. Compare stdout to the corresponding JSON in the [check directory](../../experiments/results/cnf-opus-dec30-noon-review/).

~~~sh
python3 -B -m experiments.results.cnf-opus-dec30-noon-review.bounds
python3 -B -m experiments.results.cnf-opus-dec30-noon-review.trees
python3 -B -m experiments.results.cnf-opus-dec30-noon-review.columns
~~~

The integer checks cover nine parameter sets, all Gray faces through six selectors and the exact binary windows at $n=2^{180}$. The tree checks cover **288 reduced examples**, including all six binary sign and support choices on each of four marks in four constructions. They check all 31,070 nodes for exposure, record partition, visibility where applicable and equality of tables by sufficient signed residual identities. After the empty closure all hidden positions are forced. Removing satisfied and subsumed clauses then preserves propagation on every consistent partial input, and input opposing the closure already conflicts. A residual with at most one clause needs only visible force count, arity and residual width. With more clauses the check requires literal identity. An intentionally hidden boundary is rejected. These reduced examples check the constructions, without instantiating the enormous lower-bound families.
