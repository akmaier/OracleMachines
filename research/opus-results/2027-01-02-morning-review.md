# January 2, 2027 · 08:00 review · When every exposed table must be a clause

**First unproved implication.** Keep the signed nonunits, caps, visibility rule and boundary sign fixed. Does equality of optimal spectra for every compatible pinned model attachment imply equality of both [profile closures](2027-01-01-noon-review.md#1-what-we-compare)?

**Lemma proved here.** For singleton leaves and binary joins, suppose that removing the guard leaves a connected private core and the private model units with a core row force the true guard. Under strict visibility, every sufficiently long true-guard test occupying all widths gives score two unless the exterior is precisely an all-false private chain **and** the core has the clausal layout characterized below. These two conditions also suffice. Thus for this class of completions one long chain carries all the information available from arbitrarily many such long tests. Under local visibility the very same chain gives one on every sufficiently small core relative to the width, even without the forcing or connectivity assumptions.

In particular the [January 1 afternoon family](2027-01-01-afternoon-review.md) has exponentially many different closures. Neither the sparse tests there nor arbitrarily long dense guarded tests under strict visibility beyond the bound here separate any of them. The intervening lengths and unrestricted implication remain open.

## 1. Which completed records admit a clausal layout?

Work with a connected signed collection of normalized nonunits on $n\ge2$ positions. Connect positions occurring in a common row. Include the given model's unit at every position, merging duplicates. Orient by that model so true literals are positive. Each tree node exposes the positions shared with outside records and possibly others in its support. Strict visibility requires any exposed parent coordinate to occur in a child exposure. One signed bijection compares conflicts and newly forced exposed literals on **all** partial inputs. Call a layout clausal if every positive arity has the single-clause table of that arity, including the forced singleton at arity one. An empty root is allowed.

**Theorem.** A clausal layout exists under either visibility rule exactly when all four conditions hold.

1. Each nonunit has exactly one true literal. Call its position the head.
2. For each position $y$ let $S_y$ be the set of nonunits where $y$ occurs false. If this set is nonempty all those rows have one common head $h(y)$.
3. The arrows $y\to h(y)$ have no directed cycle.
4. The sets $S_y$ are laminar. Two must be disjoint or one must contain the other, allowing equality.

**Necessity for every grouping.** Every proper node has a nonempty shared set by connectivity, since the units also touch the nonunits. At a positive arity, hidden positions have their model units inside. On total exposed inputs substitute those units. Every row still active must span the exposure and have the same residual signs, since exactly one input conflicts. At least one row remains active. This also applies at arity one. At arity two or greater no exposed position has its unit inside.

Consider a join. An exposed position of a child can disappear only with its unit inside the parent. A hidden position returning locally would be forced, and could only return alone.

* Two children of arity at least two cannot lose a coordinate. Neither can supply an exposed unit, and a unit in the other child on that coordinate would have to be exposed there. Their residuals must coincide to span the union. Conversely equal residuals merge.
* Two forced singleton children must agree on their position. Otherwise both positions are shared outside the parent, forcing two exposed units. On agreement they merge, with empty exposure permitted at the root.
* A clause of arity at least two joined to a forced singleton must contain its position. Otherwise the singleton is shared above the join while the clause positions must remain exposed. The singleton position has to disappear and every other clause position remains. The literal removed must be false. Satisfying the residual would leave the remaining coordinates free, impossible even for one coordinate. The sibling can supply no other constraint on them because it exposes only its singleton.

These statements include the case of exposure regained locally. In the first two cases a reintroduced forced coordinate cannot coexist with the required shared set. In the third case the other clause positions already occupy the exposure. Hence each nonunit loses only false literals until a single true literal remains. All occurrences of a false position $y$ disappear at one join, because disappearing requires its unit and all incident rows inside, and a hidden position never returns in these reductions. They merge to one residual first and thus have a common head. If that head itself occurs false elsewhere, its removal must be later. This rules out cycles. If $y,z$ occur false together and $y$ disappears first, all rows losing $y$ must still contain $z$, giving $S_y\subseteq S_z$.

**Sufficiency.** Forgetting arrow directions leaves a connected graph because each row joins its positions to its head. With outdegree at most one and no cycle there is exactly one sink. Process positions in decreasing distance to the sink, ordering siblings by increasing $|S_y|$ and breaking ties arbitrarily. Every row headed by $y$ has become a singleton, so merge those with its unit. All rows in $S_y$ now have the same residual. Indeed another surviving false position $z$ in one of them has the same head and therefore the same depth. A strictly smaller intersecting set was processed earlier. Laminarity gives $S_y\subseteq S_z$, so $z$ occurs in all these residuals. Merge the identical residuals, join the forced $y$ and hide $y$. Finish by merging the equal singletons at the sink. Every removal is strict because all occurrences of its position were present. Applying the forced units first proves equality for partial inputs as well as total ones.

**Sharp bound.** The same fixed signed rows have at most $n$ clausal completions. If a changed position was false in a row of the old model it becomes the new true literal, so the old head must change too. Follow arrows to the old sink. Any change flips that sink and it now occurs false, so it cannot be the new sink. This proves injectivity into positions. A single width-$n$ clause attains the bound by choosing any one true literal. This bounds completed assignments with at least one such layout. It does not bound the number of layouts or require every score-one layout to be clausal.

## 2. A strict threshold for arbitrary exterior signs and supports

Take a core with positive guard $x$, $p\ge1$ private positions and $R$ records touching private positions, including their units. The graph on private positions alone is connected, with a singleton allowed. Some core row has $x$ as its only true literal. In particular a block hiding all private positions with that row inside forces $x$. Attach any rows on $x$ and $m$ fresh positions, all containing positive $x$, occupying every width from two to $W=m+1$. Use strict visibility. Define
$$
 B=2pR+2(2p-1),\qquad m>B+p.
$$

**Theorem.** The optimum is one exactly when the core satisfies Section 1 and the exterior nonunits are precisely one chain
$$
 (x\lor l_1\lor\cdots\lor l_i),\quad 1\le i\le m,
$$
where the literals $l_i$ are on distinct fresh positions and are false in the completed model. Otherwise the optimum is two.

**Proof.** The unit-first tree bounds the optimum by two. Suppose one suffices. Every low node, of exposure at most $W$, must be clausal whenever its arity is positive, by the singleton leaves. Fix a widest exterior leaf. Count fresh units as arriving on its path when the sibling containing them is joined. By [the exception argument](2027-01-02-midnight-review.md#3-a-bounded-number-of-exceptions-with-an-arbitrary-core), at most $B$ units arrive from high siblings or in steps starting or ending high. Here high means exposure above $W$. This is a count of the actual marked arrivals in any successful grouping. A bound on the minimum number of columns one might delete would not suffice.

While fresh units remain outstanding, a low node on this path must expose an outstanding position, unforced since all its rows contain the true guard. Thus it must have a spanning clause on that position, requiring $x$ exposed and unforced. No private core position can be exposed with it, since no spanning row could contain both. Nor can any record touching a private position be inside. Hiding one private position includes every incident record. By connectivity and the absence of exposed private positions this includes the entire private core and would force $x$.

A high node off the path has a private position and an exterior row. Without the latter, at a minimal high descendant each low child with a fresh unit exposes only that unit because the widest row is outside. The union of child exposures then has size at most $p+2\le W$, contradicting strictness. Every ancestor up to the sibling root must stay high. A low ancestor there would expose $x$ and a fresh position shared with the widest row. It would have to hide the whole private core, again forcing $x$.

Consider the first path step with a high sibling or high result. Its previous node is low and contains all fresh positions in its support. A high exposure contains at least $W-p$ fresh positions. Each must already be exposed at that previous node. For a high sibling this follows from sharing. For a high result it follows from strictness, since a position provided by the sibling is also shared. At most one exposed fresh unit could have arrived at a low node. Thus at least $m-p>B$ fresh units are outstanding before the step. The result contains a private core record. Consequently it and all its ancestors must remain high while any unit is outstanding. Every one of those outstanding arrivals would count toward $B$, a contradiction. This also excludes an initial high step after all arrivals. No high node exists.

Section 1 now applies to the whole tree. Each exterior private literal is false because $x$ is true. Every pair of fresh occurrence sets intersects at the widest row, so they are totally ordered by inclusion. All widths occur, forcing one nested row per width after duplicate removal. The core inherits all four conditions by restriction. Conversely a chain adds fresh positions pointing to $x$ with nested sets disjoint from all old false occurrence sets. No new cycle is possible, and Section 1 constructs a strict layout. This proves both directions.

**When the private units do not force the guard.** For the negative chain alone, suppose each core nonunit already has a true private literal and core widths are at most $W$. Join the widest exterior clause to all private units one at a time with full exposure. Each arity above $W$ is used once in this growth. Append every core nonunit with full exposure unchanged. The private units satisfy them. Hide all the core positions except $x$ when removing the first false exterior literal, peel the chain, and finish with the guard unit. This strict tree has score one. Thus on a connected private core with an incident guard, the all-negative case at long lengths is classified for both guard possibilities.

## 3. Local visibility can reuse the hidden positions

Let $p$ be the number of core positions other than $x$. For an integer $r\ge1$, require $p\ge r+1$, $m\ge2r$ and core widths at most $W=m+1$. Include the chain rows $(x\lor z_1\lor\cdots\lor z_i)$ for $r+1\le i\le m$. The outer $z_{r+1},\ldots,z_m$ have negative units. The first $r$ signs are arbitrary and the remaining exterior nonunits may be **any** positively guarded rows on the first $r$ positions. There is no connectivity assumption.

**Theorem.** Every such model has local optimum one. In particular with at least two private core positions the first chain sign can vary freely at every length $m\ge2$ when the remaining signs are negative and the width condition holds.

**Proof.** Peel the outer units starting at the widest row, hiding each position and adding the next matching row when its width is at least $r+2$. The remaining table is the clause on $x,z_1,\ldots,z_r$. For $j=1,\ldots,p$ append the $j$th private core unit and expose the entire support except for the last $\min(j-1,r)$ outer positions. All omitted units are internal. At arity
$$
 W+j-\min(j-1,r)
$$
the table is that same clause plus independent forced positions. Repeated arities therefore agree by one signed bijection on each full table. Add the guard unit and expose all but $r-1$ outer positions. This gives the next unused arity $W+p-r+1$. Append all remaining core and exterior clauses there, satisfied by the core units or guard. Join the first $r-1$ fresh units separately, exposing one more hidden outer position per step. Each uses a new arity and the final one reaches full exposure. Finish with the last unit at an empty root. The return of a previously hidden position is precisely where this construction uses local visibility.

## 4. Proof and original classes

**The afternoon family.** After removing $x$ the path connects all private positions including $b$. The row $(x\lor\neg a_1\lor\neg a_2)$ forces $x$ under the designated positive units. The row $(a_1\lor b)$ has two true literals. Thus **every** true-guard test in Section 2 gives strict score two for all $2^f$ completed keys and all $3^f$ original patterns. Combined with the earlier sparse tests this still leaves all their [distinct closures](2027-01-01-afternoon-review.md#1-observation-and-core) indistinguishable. For the all-negative chain, [Opus's splice](2027-01-02-P01-02-negative.md) gives strict one through $m=2G-2$. The interval $2G-1\le m\le B+p$ is open. Locally the splice or Section 3 gives one at **every length**. This also holds locally when just $z_1$ is positive, using the earlier sparse construction if $W<G$ or $m=1$.

**An overlap at every size.** Use $(x\lor a),(a\lor b)$ and $(b\lor c_i)$ for $1\le i\le k$, $k\ge0$. Fix $x,b$ positive. For $k=1$ this is the four-position path. Attach the all-negative chain with $m>B+p$. For positive $a$ the private units satisfy all core rows. For negative $a$ the guard is forced and $a$ occurs false with two different heads. Thus strict score one reads exactly positive $a$, regardless of all $c_i$. Locally all score one.

Each strict class has $2^k$ disjoint completed keys. On the $3^{k+1}$ signed or free original patterns the spectra $\{1\}$, $\{1,2\}$ and $\{2\}$ each occur $3^k$ times. The middle class is exactly the projection overlap. Across originals there are $4^{k+1}$ incidences and $7^{k+1}$ ordered pairs sharing a completion, including the diagonal, by multiplying the independent per-position counts. The strict minimum merges free with positive $a$, the maximum merges free with negative $a$. Neither reads $c$ on the four-position path. At any length with $a$ positive the negative chain already has strict score one for both signs of $c$, so this class of tests cannot provide the missing strict orientation in Q02-02.

**Clausal layouts at every size.** Let $M$ be the model keys on any fixed connected signed nonunits, $L$ those admitting a clausal layout and $O=M\setminus L$. These are classes of completed assignments by existence of one layout. Distinct layouts for a key may differ. Let $D_0(U)$ count the original pin patterns meeting $U$. For a nonempty subfamily $V$ let $u(V)$ count coordinates unanimous in $V$. Then
$$
 D_0(U)=\sum_{\varnothing\ne V\subseteq U}(-1)^{|V|+1}2^{u(V)}
$$
by inclusion-exclusion. Each unanimous bit may be pinned or left free, and every other bit must be free. The four counts for UNSAT, only $L$, both and only $O$ are
$$
 3^n-D_0(M),\quad D_0(M)-D_0(O),\quad
 D_0(L)+D_0(O)-D_0(M),\quad D_0(M)-D_0(L).
$$
For one positive clause $L$ consists of the $n$ one-true keys. At most one positive pin permits one of them, provided some position can be true. The four counts become $1,2n,(n+2)2^{n-1}-1-2n,3^n-(n+2)2^{n-1}$. These describe a clausal layout property. Nonclausal trees may also score one if there is an unused arity.

**Scope.** The [general partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) by verdict and optimum still covers completed assignments and accepted addition-only RUP refutations at every size, retaining empty premises and omitting the terminal empty proof line. Projection covers all CNFs and overlaps exactly at multiple attained scores. Keeping the verdict and the full score set restores disjointness. A substituted matching profile preserves that layout's score. Collective inclusion permits a new matching completion for each challenge. Individual inclusion requires one completion throughout. The actual rows, masks, wiring, units, signed maps and histories are data. The strict exclusion above ranges over every grouping and choice of those masks, but restricts the tests. It gives no unrestricted impossibility result or statement about discovering proofs.

## 5. Verification

* [Opus P01-02](2027-01-02-P01-02-negative.md) is verified. In the splice the additional hidden units reduce the entire chain to a guarded unit already present. The chosen afternoon construction with $r=G$ places every nonroot internal node above width $2G-1$. The numerical example with core row $(1,2)$ includes the third isolated position. In the all-isolated example the submitted layout hides the $x$ leaf. The added join can return its original empty mask because $x$ is isolated in that core. The theorem as stated uses an exposed leaf.
* [Audit and explicit upper trees](../../experiments/results/cnf-opus-jan02-morning-review/audit.py) check all 137 base scores, 1,233 attached local scores and 156 particular splices. Of these splices 102 work locally and 30 strictly. The score checks use 964 trees on 1,783,344 partial inputs and 406 exclusions on 302,218 nonempty subsets over all binary splits and allowed masks. Section 3 supplies 548 of the trees. Six additional constructions at $r=2,3$ cover 909,690 partial inputs.
* [Clausal criterion](../../experiments/results/cnf-opus-jan02-morning-review/clausal.py) agreed with independent split and mask enumeration on 5,662 connected cases. These are all oriented sets through three nonunits at $n=2$, four at $n=3$ and three single-head nonunits at $n=4$. A total count of $2^j-1$ at positive arity $j$ forces a single residual clause after internal units. Thus local failure of this count test excludes a clausal layout and every strict success is checked separately. Both mask rules were enumerated independently of the criterion and gave identical results. The 304 positives and one additional five-position example give 305 strict trees on 28,001 partial inputs. The latter checks that depth precedes occurrence count in the ordering.
* [Root and projection checks](../../experiments/results/cnf-opus-jan02-morning-review/roots.py) cover 6,165 connected signed row sets at two and three positions through four nonunits, the single clause through $n=10$, and 28 strict upper trees on 744,040 partial inputs. The [external watch](../pequalnp-watch.md) records the source review.

~~~sh
for check in audit clausal roots
do
  python3 -B -m experiments.results.cnf-opus-jan02-morning-review."$check"
done
~~~
