# December 30, 2026 · Afternoon review · What does returning a hidden position buy?

**First open implication.** Does equality of responses on every attachment imply equality of the completed families at each boundary sign? We still have no unrestricted answer. On the [morning family](2026-12-30-morning-review.md), the first question for the proposed long clause is how many **isolated** fresh positions suffice to make a rank give one. No linear upper bound on the amount of core weight carried per fresh position can work locally.

**Theorem.** Fix the leaf cap $L$, join cap $D$, selector count $r$ and an order of the $2^r$ marks. For every sufficiently large core size $n$ and each rank $i$, the first number of isolated units giving one is
$$
 \Theta(u_i/(m\log n))\quad\text{locally},\qquad
 \Theta(u_i/m)\quad\text{strictly}.
$$
The ratio is of order $\log n$. This realizes the logarithm in [P30-11](2026-12-30-P30-11-log.md) on completed records. [Section 4](#4-many-overlapping-clauses) excludes many simultaneous nonunits from separating the Gray edge and square. [Section 5](#5-binary-clauses-and-positive-stars) gives infinitely many distinguishable positive stars even at singleton leaves and binary joins.

## 1. Definitions and lower bounds

Use the [signed original](2026-12-29-afternoon-review.md#3-an-unbounded-family-on-one-signed-original) with the [morning suffix sizes](2026-12-30-morning-review.md#1-statement-and-inherited-construction). Write $X$ for the $n$ core positions, $x=x_1$ for the shared one, $m=8\lceil\log_2 n\rceil$, $A=(D-1)m$, $T_i=u_i-r-L$, $q_i=\lceil u_i/(m-1)\rceil$. At fixed parameters $\log u_i\sim\log n$, and $T_{i+1}=D B(q_i)$ with
$$B(v)=(2v-1)Dm+(A+3)v(1+\lfloor\log_2 v\rfloor)$$
for positive $v$. All logarithms below are binary.

The completion adds the model units to the normalized original and merges duplicates. The observation $b$ minimizes the largest number of distinct tables at one arity over every allowed tree and exposure. A table reports conflicts and new exposed forces by unit propagation on all partial inputs, up to one signed bijection. Each node exposes every position shared with exterior records. Only local exposure permits a hidden position to return. A completed model gives one or two. Use $I$ for the total fresh literal occurrences in the attachment including units. For lower bounds we use $I\le n$. As in the morning proof, under a putative one-table tree any node with weight $w$ (number of core units) in $(m,T_i]$ has arity above $n$.

**Strict charge lemma.** In a subtree of weight at most $T_i$, retain the nodes weighing more than $m$. For $I>0$ the weight is at most
$$
 H(I)=(2I-1)Dm+4AI+1,\qquad H(0)=m.
$$
This works under any weight ceiling $\le n-m$ for which the same high-arity requirement holds throughout the subtree.

Charge the weight of each retained node less the sum of its retained children's weights. A retained terminal needs a fresh occurrence. Terminals and nodes with multiple retained children therefore cost at most $(2I-1)Dm$. Each remaining node has one retained child and costs at most $A$. For a positive charge there are four possible events.

1. An omitted sibling supplies a fresh occurrence. There are at most $I$ such nodes.
2. A core position enters the support. Assign each entry to a retained terminal below the child where that position is absent. On a given terminal's ancestor chain the position enters at most once. At the terminal the number absent is less than the fresh support size. This gives at most $I$ entries in total.
3. An exposed position drops. Strict visibility and absence of exterior occurrences make each drop permanent. Disjoint drops cannot be of the same position, since each would have had an exterior use. There are at most $I$ fresh drops and at most $I$ core drops, because the top still exposes more than $n$ positions.
4. Without any of these events the exposure is unchanged. Every newly added core unit was visible in the child because its own record was outside. A new force would increase the empty-input force count at unchanged arity. Only $x$ can have been forced in advance, since every core nonunit contains positive $x$ and the completion gives $x$ true. There is only one such unit.

This proves the bound, including any repeated fresh positions, without the path sum. A lowest crossing of $T_i$ is impossible if $D H(I)\le T_i$. Thus strict exposure requires $I=\Omega(u_i/m)$.

**Local charge lemma.** A bound valid under either rule for positive $I$ is
$$
 J(I)=(2I-1)Dm+(A+3)(I+\lceil I\,\operatorname{bitlength}(I)/2\rceil),\qquad J(0)=m .
$$
Apply the [morning path calculation](2026-12-30-morning-review.md#charging-paths) to *all* fresh occurrences. Its offset is the number of absent core positions minus the number of unforced fresh positions. Along each path the total fall of the offset is at most twice its top occurrence count, so unary charges are at most $A+3$ times that count. At a branching choose a child of maximum occurrence count. For child counts summing to $a$ with proportions $p_j$, the unchosen sum is $a(1-\max p_j)\le a H_2(p)/2$ by the [entropy inequality](2026-12-30-noon-review.md#2-a-path-bound-that-counts-the-extra-clause-only-once). Telescope against $v\log v/2$, using $a$ at most the parent count. The sum of path tops is at most $I+I\log I/2$. This gives $J$ and the local necessity $I=\Omega(u_i/(m\log n))$.

## 2. A completed tree attaining the logarithm

Fix $u=u_i$. For a power of two $Q\ge8$ let
$$
 W(Q)=\tfrac12Q\log Q-Q.
$$
Take the least such $Q$ with $Q+mW(Q)\ge u$. Put $b_0=\lfloor(u-Q)/W(Q)\rfloor$ and $R=u-Q-b_0W(Q)$. Minimality and $W(Q/2)/W(Q)\to1/2$ give $Q=\Theta(u/(m\log n))$, $1\le b_0\le m$, $Q\le u-r$ for large $n$. We use exactly
$$
 P_i=Q+\lceil R/(m-1)\rceil=O(Q)
$$
isolated positions, since $R<W(Q)$ and $m\ge8\log Q$.

**Base.** Choose $Q$ distinct nonselectors of the suffix. For each chosen $z$ take the full variant of this rank's anchor that flips just $z$. Join it to the pair of units on $z$ and a separate isolated position. The variant is satisfied. At arity $n+1$ the only response is that of two forced and $n-1$ free positions. This is the reason for choosing the single flips instead of arbitrary full clauses. The units are disjoint between branches. The full clauses have common support $X$.

**Doubling.** A group with $h$ markers exposes all of $X$ and its $h$ markers. Join two equal groups exposing $X$ and only $h+1$ of their $2h$ markers. At each successive offset $h+2,\ldots,2h$ join $b_0$ unused suffix units as one fully exposed block and return one hidden marker. Omit the very last such step of the entire construction. Only isolated markers are hidden. The number of block steps is
$$
 \sum_{h=1,2,4,\ldots,Q/2} (Q/(2h))(h-1)-1=W(Q).
$$
Every level uses its own interval of offsets $(h,2h]$. At the same offset every group has the same number of core units by induction. All full records used in it are satisfied, so the table is exactly a set of forced positions with the remainder free. Matching the forces with signs and then the free positions is one bijection for all partial inputs. Every low block has arity at most $m$ and is fully forced.

**Finish.** The top exposes $n+Q-1$ positions. Join the unused anchor returning the final marker at the unused arity $n+Q$. Add the $R$ remaining suffix units in pieces of at most $m-1$ with one new marker per piece. Each join uses a new arity. All suffix units are now bound. Attach the other full and ordinary clauses singly, which are satisfied. Each longer prefix clause is satisfied or has the anchor's residual $E_{n-u}$. Attach $E_{n-u}$ exposing its prefix only and [descend](2026-12-29-afternoon-review.md#4-lower-and-upper-bounds-over-the-permitted-trees) to $E_{m+1}$. Binding positions 2 through $m+1$ gives the forced $x$. Finish with its unit. All arities above $m$ on the descent have one single-clause table. Extra isolated units can join at empty exposure.

This proves the local upper bound. The strict one follows from the earlier $q_i$-block tree. Together with Section 1 this proves the theorem. Even before attaching the anchor, the doubling tree binds $u-R=\Theta(u)$ units at cost $Q$, with $R=O(u/m)$. A weight ceiling $T_i$ can be respected by dropping one more final block if needed, or stopping at a half. These are actual high-arity trees. A linear bound on local charges in units of $m I$ fails.

## 3. What remains of one long clause?

Use the [noon localization](2026-12-30-noon-review.md#5-only-one-polarity-and-an-intermediate-range-remain). For a possible prefix violation from a single clause, write $C=(x,-v_1,\ldots,-v_f)$, $q$ for all fresh positions and $p=q-f$ for isolated ones. If the earlier rank $i$ gives two and a later one gives one, the noon inequalities still hold. In addition,

* **Local.** Necessarily $p<P_i$. The separate clause arm of the noon proof works unchanged alongside Section 2. For $d=f+1>m$ descend to width $m+1$ before joining the remaining $m$ units and exposing only $x$. Hold $x$ at the completed core root. In this range $d>m$ follows from the noon estimate $f>3q/4$ and $q=\Omega(n/\log^2 n)$. The new ceiling on $p$ is smaller by a factor of order $\log n$.
* **Strict.** Necessarily $D H(q+f)>n-m-1$. Otherwise a middle node at arity at most $n$ exists by Section 1 with the extended ceiling. As at noon it can contain neither the clause nor its units, so the isolated-unit obstruction forces $p>\lfloor5q_i/4\rfloor$ and the earlier rank gives one. In particular $q=\Omega(n/m)$, one logarithm stronger than the previous lower endpoint.

The proof does not cover all trees with no such middle node. Neither statement produces a separator.

## 4. Many overlapping clauses

**Local theorem.** For any fixed $\epsilon>0$ with $\epsilon<1$, consider contexts with $p$ isolated fresh positions, $s$ other fresh positions and $t$ fresh occurrences in nonunits. Suppose
$$
 I=p+s+t\le(2-\epsilon)p
$$
and no two widths of the attachment in $[2,m]$ are consecutive. Every compatible completed context gives a prefix of ones followed by twos in rank order, with either part possibly empty. This holds uniformly in the numbers of clauses and variables and with arbitrary intersections and signs. It also holds for any fixed bound on the number of binary clauses, **without** an isolation assumption.

For the upper construction put $a_i=\lceil u_i/(m-2)\rceil+m+1$. Suppose $p\ge a_i$ and all widths are at most $n$. Let $g$ be the greatest available width at most $m$, so $g=m$ or $m-1$. Split the suffix into pieces of $g-1$ core units, padding the last if necessary with isolates. Give each piece one additional isolated marker. To build each block of $g$ units start with its marker and add units singly. At a forbidden size hide just the marker, returning it at the next size. This visits only allowed fully forced tables because no two forbidden sizes are consecutive. The last size $g$ is allowed. Join these blocks to the anchor at consecutive high arities. Finish as before down to $E_{g+1}$, taking one extra descent step if $g=m-1$. Use an additional marker for the final $g$ core units on 2 through $g+1$, hiding it also at the final join of that block. The core ends exposing forced $x$. The bound $a_i$ covers the ceiling, the last padding and this extra marker.

Join every unused isolate keeping $x$ exposed. If there are nonunits, join the first touched fresh unit and expose **all positions so far**. Local returns make this legal. The arity $n+p+1$ is above every previous arity. Add the remaining touched units singly and then all nonunits, now satisfied, closing at empty exposure. New leaves of arity above $m$ through $n$ agree with single-clause leaves. For widths exceeding $n$, $s\ge n$ and $p>s$. Instead combine the isolates at empty exposure and join a first core unit returning all isolates. This jumps above $\max(n,s+1)$, the greatest possible width. Finish with all other units and then all nonunits.

If $p<a_i$ then $I<(2-\epsilon)a_i$. Since $a_i/q_i\to1$, $J(I)/B(q_i)$ is bounded above asymptotically by $1-\epsilon/2$. Every later rank therefore gives two by the lowest crossing. With a fixed number of binary clauses $s+t=O(1)$, so the same comparison holds and no width exceeds $n$. This proves the prefix property.

## 5. Binary clauses and positive stars

**Strict binary joins and singleton leaves.** The [P30-13 audit](2026-12-30-P30-13-noon.md) correctly points out that the noon strict count did not allow a retained terminal supplied only by the extra clause. Use $6q+m+5$ for one binary. More generally with $t'$ binary clauses use
$$
 S(q,t')=6q+(m+6)t'+1 .
$$
For one clause the more precise count below gives $6q+m+5$. Assume at least one binary, $T_i+q+1<n$ and weight at most $T_i$. Retain nodes with a core nonunit and at least two core units. They have high arity. An omitted child weighs at most one unless it contains a new clause, in which case allow $m$ extra as at noon. If there are $f'$ fresh occurrences in the new clauses, disjoint terminals number at most $q+t'$, costing at most $2(q+t')$ before the extra allowances. There are at most $t'$ exceptional omitted children. Other unary siblings containing fresh units contribute at most $q$. Absent-position entries cost at most $q+f'$ by terminal assignment, preforced $x$ at most one and drops at most $2q$. Sum to $6q+(m+2)t'+f'+1$, with $f'\le2t'$. The displayed bound has slack.

For any fixed number of binary clauses, or even $1\le t'\le q/128$, assume no clause $(x,-a)$ shares $a$ with another clause. Then the prefix property holds. At rank $i$, $q\ge4(u_i+1)$ suffices. For fixed $t'$ only a bounded number of positions are touched, and in the growing case $q-2t'\ge3(u_i+1)$. Choose $3(u_i+1)$ isolated positions for the [strict full-record construction](2026-12-30-noon-review.md#strict-singleton-leaves-and-binary-joins). Extend just the first triple with the fresh units of all clauses having a true fresh literal, one by one, then attach those satisfied clauses. Its extended offsets are unique above three, and every subsequent join and drop in the chain shifts by the same amount. Combine each $(x,-a)$ separately with its own unit exposing only forced $x$ and join at the end. Conversely at $q<4(u_i+1)$ we have $2 S(q,t')<T_{i+1}$ for large $n$, since $T_{i+1}/u_i\sim2\log q_i$, $m\sim8\log q_i$. The lowest crossing excludes one at every later rank.

**Pair census.** [P30-15](2026-12-30-P30-15-pairs.md) covered three fresh names. A pair can use four. The three omitted orbits are two disjoint fresh edges, with zero, one or two mixed-sign edges. Thus there are 35 orbits, all covered locally and 30 by the strict construction. The five linked strict cases remain open. The local proof above uses an actual return of a private position, without adding a second copy of its unit.

**Positive stars.** Let $S_s$ contain the units on $x,y_1,\ldots,y_s$ and the $s$ clauses $(x,y_j)$. Under **every** fixed pair of caps, including $L=1,D=2$, and either visibility rule, infinitely many sizes have different responses under attachment. Use as context the pinned morning completion of rank $i$. For $2s\le q_{i-1}$ the morning lower bound gives two since $I=2s$. For $s=3(u_i+1)$ assign the arms in triples to the distinct full records in the strict construction. At the end of each triple attach its three star clauses. Each is satisfied by its own fresh unit, so the exposed table is unchanged. A dropped position has no exterior use. At arity two the single-clause leaves agree with the final binary residual. This gives one.

Given any finite list of sizes choose $n$ so large that all of them are in the lower interval and then append the displayed larger size. This constructs arbitrarily many pairwise distinguishable stars, using compatible pinned contexts. The extension in [N29-07](2026-12-30-N29-07-star.md) would need to keep $x$ exposed up the old tree while the new clause is exterior. Its proposed first join hides $x$. No monotonicity in star size is used here. The result excludes every finite context-independent star label without size data. An integer arm count remains a sufficient variable parameter for the stars.

## 6. Union, overlap and checks

The [verdict and spectrum partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still applies at every size. A supplied proof belongs to exactly one minimum class. Projecting each such class to originals covers them, with overlaps exactly at multiple spectra. Classifying instead by the whole set of attained minima and verdict makes the original classes disjoint. The proofs above concern the minimum over *all* regroupings of each completed model. They do not identify a common tree. For each compatible context completion a prefix column on a face has exactly the values of its two extrema. Union over all compatible completions preserves this equality. Incompatible signs yield the empty set. Isolated columns still separate unequal extrema. Thus for the covered prefix tests the Gray cube gives $2^r$ distinct marked profiles, $4^r$ incidences on $3^r$ originals and $2^r+r2^{r-1}$ disjoint response classes on originals. For the square these numbers are 4, 16, 9 and 8. The 635 of 648 small comparisons stand.

**Refutations.** [N29-08](2026-12-30-N29-08-spectra.md) gives a valid new mixed witness even if one must end at the first propagation conflict. For $D\ge3$ truncating any accepted addition-only RUP proof at first conflict and appending the empty line proves coverage. If premises already conflict the only record set is the premises, including any empty premise. The earlier opposite-unit and full-cube examples retain singleton spectra. For the new witness, positive $y_j$ leave precisely the four incompatible binary sign choices on $x,z$ at the level of truth assignments, with no initial propagation conflict. Every full clause passes RUP since falsifying it fixes all variables inconsistently with the premises. Adding all of them still leaves both $x,z$ open. Either directly or after those additions the unit $x$ passes RUP and triggers conflict. The short tree uses unique join arities 4, 5 and 2 then empty conflicting roots, with single-clause leaves at 1 and 3. The long proof forces two by the full-cube argument for sufficiently large sizes. Thus all three spectra occur under this stopping rule as well. This does not extend the substitution result to refutations.

**Reproduction.** Run each command twice and compare stdout to the corresponding [JSON](../../experiments/results/cnf-opus-dec30-afternoon-review/).

~~~sh
python3 -B -m experiments.results.cnf-opus-dec30-afternoon-review.growth
python3 -B -m experiments.results.cnf-opus-dec30-afternoon-review.trees
python3 -B -m experiments.results.cnf-opus-dec30-afternoon-review.restricted
~~~

Nine parameter sets cover 48 rank checks, 36 already separated by the explicit strict bound at the local construction size. For $n=2^{180}$ with singleton leaves, binary joins and two selectors all four separate. These numbers compare sufficient bounds, not exact first counts. Reduced examples gave 300 legal trees and eight forbidden strict returns across 42,236 checked nodes including controls. They use smaller signed families without the lower-bound multiplicities. The RUP replay checks both prefixes for 3 through 8 positive $y$ units. The scripts for P30-08, 11, 13, 14, 15 and N29-08 reproduced their archived JSON twice. P30-14's exposure observation holds for its specified single clause. The proof in P30-10 supplies no all-context conclusion and the 236 additions have not been independently recounted here. All claims about impossibility allow arbitrary groupings within the stated caps and concern only the specified observations. The signed marked records, incidences, boundary wiring and proof history may be retained as variable data.
