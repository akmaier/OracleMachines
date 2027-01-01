# January 1, 2027 · Noon review · Width needed to observe an optimum

**First unproved implication.** Keep the nonunit rows, caps, visibility rule and sign of the named boundary fixed. If every compatible pinned model attachment gives two families the same spectrum of optimal scores, must their two [profile closures](2027-01-01-morning-review.md#1-quantifiers-and-finite-tests) agree?

**Lemma proved here.** Restricting the attachments to clauses of width at most $\lfloor n/2\rfloor$ makes the implication false at every core size $n\ge8$, even on connected cores. There can be $3^{n-2}$ different answers for **each** closure and only one optimal response. A separate four-variable case proves the next width can matter. The unrestricted implication remains open.

## 1. What we compare

Use the [December 29 definitions](2026-12-29-dawn-review.md). Merge identical records, including the boundary unit. A completed model includes its unit at every position. Each tree node exposes all positions shared with its exterior and optionally others on its support. Strict visibility also requires each exposed parent position to be exposed by a child. A table reports conflicts and new exposed forces under unit propagation on all partial inputs. One signed bijection per node must work for all those inputs.

A profile retains tree shape, exposed arities and table classes. It forgets names, slots and record identities. Let $P_t(K)$ be the set of profiles of completion type $t$ with attachment $K$ sharing just $x$, and $P_E(K)$ the union over $E$. Use
$$
 C(E)=\{t:\forall K,\ P_t(K)\subseteq P_E(K)\},\qquad
 D(E)=\{t:\exists s\in E,\ \forall K,\ P_s(K)\subseteq P_t(K)\}.
$$
These closures refer to **unrestricted** profile comparisons throughout. In the first the matching member may change with the profile. In the second one member has to work throughout. Profile inclusion transports the same observed tree and thus an upper bound on the minimum $b$ of the maximum number of classes at any arity. Equality of $C$ preserves the least such score in a family, equality of $D$ the greatest. A model scores 1 or 2 by joining its units first. The converse is the question. Use any positive leaf cap and fan-in cap at least two unless specified.

## 2. Two disjoint clauses and crossed units

Let $A,B$ be disjoint clauses of the same width $g\ge2$ in a completed model with no wider row. Start two chains with $A$ and $B$. Append the units on $B$ one by one to the first, the units on $A$ to the second. Append all remaining units to the second. Suppose every other nonunit can be appended to one of these chains with its support already present and **one satisfying unit on that chain**.

**Claim.** The optimum is 1. Use binary joins, singleton leaves, full exposure below the root and no exposure at the root. At step $j$ through $g$ each chain has one width-$g$ clause and $j$ independent units outside it. A signed map matching the clause literals and the signed units separately preserves the full table of arity $g+j$. Only one chain uses the subsequent larger arities. Additional rows on either chain change neither arity nor table. On partial inputs apply the units first, so any disagreement already conflicts and otherwise the added rows are satisfied. Every single clause of a given width has the same class. The leaves therefore cause no collision at arities greater than $g$, and the root is the only nullary node. Strict visibility holds. The score cannot be smaller. $\square$

In particular, two fresh disjoint pinned clauses as wide as or wider than every old clause suffice for *any* completed model. Put all old units and old nonunits on the second chain.

**Even a complete profile test can have constant optimal score.** Take the [morning attachment](2027-01-01-morning-review.md#3-the-attachment-and-its-two-readings) with $M=N+1$ and $m$ core records. Add two disjoint clauses, each on $(5m-1)M+2$ fresh positive pins. Every completion now scores 1. Yet profile inclusion here still tests unrestricted profile inclusion. Above the entire designated morning tree add the two clauses and their units one by one, keeping the old root exposure empty and using legal exposures above it. In any matching tree singleton counts and widths keep both new clauses above the old tree. Every displaced new unit anywhere under the top second reading would be exposed there, since its clause lies outside, alongside the mandatory forced boundary. This contradicts the single visible force there. As in the morning proof, the anchor and probe widths fix their slots, every core unit lies below the reading, and recovery of the cut counts and rooted tables goes through unchanged. This says nothing about the optimum for the unaugmented test.

## 3. Connected cores at every size

Take $g\ge4$, $n=k+2\ge2g$. Pin $x,b$ positive. Leave each $a_i$, $1\le i\le k$, free or pin it to either sign. Keep these signed nonunits fixed.
$$
\begin{aligned}
 A&=(x\lor\neg a_1\lor\neg a_3\lor\cdots\lor\neg a_{2g-3}),\\
 B&=(b\lor a_2\lor a_4\lor\cdots\lor a_{2g-2}),\qquad H=(a_1\lor b),\\
 R_i&=(x\lor a_i)\quad(1\le i\le k),\\
 T_i&=(x\lor\neg a_i\lor\neg a_{i+1})\quad(1\le i<k).
\end{aligned}
$$
Every assignment to the private path works. For **every** compatible pinned exterior of clause width at most $g$, put $H$ on the $A$ chain using the unit of $b$. On the $B$ chain put all units outside $A,B$, all $R_i,T_i$ using the unit of $x$, and the attached rows using the units of $x$ and the exterior. Section 2 applies regardless of the exterior's size. Every nonempty family has spectrum $\{1\}$.

**One distinguishing placement per assignment.** Use the [morning finite test](2027-01-01-morning-review.md#1-quantifiers-and-finite-tests), necessary even when the target may reshuffle all records. Pair each $R_i$ with the unit of $a_i$. Start with the $x$ unit and pair 1, then append $H$ and the $b$ unit. For $i=2,\ldots,k$ append pair $i$ and then $T_{i-1}$. Finish with $A,B$.

1. Width and boundary presence force the $R$ slots and $H$. A nonincident unit in an $R$ pair would expose two shared private positions, both used outside, where only one fits. In particular $b$ also occurs outside. So the target pairs permute the vertices, consume their own units and leave the $b$ unit in place. A pair with positive private unit has two successful total inputs and a negative one has one. The sign follows the slot.
2. If the first target pair were at $a_j$ with $j\ne1$, appending $H$ would require $a_1,b,a_j$ simultaneously. All occur outside, including $a_j$ in a path triple. Only two private positions fit. Hence pair 1 uses $a_1$.
3. At each subsequent triple the source block forces every exposed coordinate from empty input. Any new path vertex in the target triple must be exposed since its unit is outside. It is unforced since $x$ already satisfies the triple and no earlier row used the vertex. Thus every selected triple is internal to the selected vertices. Inductively the preceding vertices form the initial path, and every edge within it has already been used. Only the next vertex with its preceding edge permits another internal edge.

This excludes all different assignments simultaneously even for the local test. In particular signed private renaming does not identify any two. For every $E$ in this family, $C(E)$ and $D(E)$ restricted to these types are both exactly $E$. This time the attachments used to **observe optimal scores** are width limited. The distinguishing placements use the full observation.

## 4. Union, overlap and the width boundary

For $k=n-2$ the $2^k$ completion keys partition the assignments. Each has a profile exclusive to it on the diagnostic attachment. Among $3^k$ original pin patterns there are $4^k$ original/model incidences. Two patterns share no completion for a conflicting pin and otherwise share $2^f$ for $f$ jointly free coordinates. Hence $7^k$ ordered pairs overlap including the diagonal. Two assignment keys at Hamming distance $h$ coexist on $2^{k-h}$ originals. These are counts of shared completions and their exclusive diagnostics. Other profiles can still be shared. All original patterns fall into the same bounded-width response class. The [checks](../../experiments/results/cnf-opus-jan01-noon-review/cross.py) cover $n=8,9,10$, every path order, and 19,602 partial-input comparisons on paired chains at $n=8$.

Taking $g=\lfloor n/2\rfloor$ gives the claimed necessary width for any universal recovery of unrestricted closures from scores. No number of narrower tests, even adaptive, helps. The bound applies to any encoding whose only input is that response function. It neither gives an upper bound nor excludes a finite rule with the actual signed rows, masks and placements as variable data.

**Two versus three.** Take singleton binary trees, $x=1,a=2,b=3,c=4$, pins $x,b$ positive and clauses $(x\lor a),(b\lor c),(a\lor b)$. Compare the two completions $(-a,c)$ and $(a,-c)$. All attachments through width two give 1 by Section 2. Pin $5,6$ positive. Adding $(x\lor5\lor6)$ locally or $(x\lor\neg5\lor\neg6)$ strictly gives **2 versus 1** in that order. Each lower certificate exhausts the 1,023 nonempty subsets of ten records, all binary splits and legal exposures, retaining necessary signatures of total successes and empty-input force counts. Internal positions have their own units, so hiding one removes exactly one force and leaves total successes unchanged. An empty root state rules out 1. The [replay](../../experiments/results/cnf-opus-jan01-noon-review/prefix.py) checks the two matching upper trees on full partial-input tables. This establishes sharpness for this pair only.

For arbitrary originals at every size the [prior classification](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still applies. Verdict and minimum partition completed models and accepted addition-only RUP refutations. Omit the terminal empty proof line and keep empty premises. Original projections cover and overlap exactly at multiple attained scores. Verdict and the full nonempty score set give a disjoint cover of originals. This coarser observation need not preserve composition. No claim concerns finding proofs.

## 5. A strict counterexample to J01-07

[Opus's two minima](2027-01-01-J01-07-hidden.md) are correct. A single explicit strict tree in [hidden.py](../../experiments/results/cnf-opus-jan01-noon-review/hidden.py) witnesses 1 for both scripts, also locally. Both scripts pass RUP, the bare empty line fails, and the original fixed node gives six versus five successes. The further claim about hypothesis H needs a correction. Mapping internal positions onto internal positions by some full-table isomorphism at each node suffices locally by hiding their images. Under strict visibility those images can disagree along an edge.

**Counterexample.** Use premises $C=(a\lor p),(b\lor q),(b\lor r)$, the pairs $(u\lor z),(u\lor\neg z)$ for $u=p,q,r$, and all four signed pairs on $z,y$. Derive $r,q,z,\bot$ on the source and $r,p,z,\bot$ on the target, as successive units and the empty line. Each is accepted by RUP and the bare empty line fails. Use the same slots with premise and derived roles fixed. Join the three rows of $C$ in their listed slots. Form parent $P$ by joining $C$ to the first two derived units grouped together. Join the remaining premises with the derived $z$ on a separate branch, then join the branches. Terminal lines stay in the checked histories only.

H holds everywhere. Use identity on identical subtrees, swap $p,q$ at the differing unit and the two-unit bundle, and also swap $a,b$ at $P$ since $r$ satisfies the third row. Both roots already conflict by propagation. At $C,P$ only $a,b$ are internal on both sides. Hide $a$ at both on the source, expose fully elsewhere below the root, and hide everything at the root.

| Node | Source hide $a$ | Source hide $b$ | Target hide $a$ | Target hide $b$ |
|---|---:|---:|---:|---:|
| $C$ | 10 | 12 | 10 | 12 |
| $P$ | 4 | 3 | 3 | 4 |

The entries count successful total exposed inputs. At $C$ hiding $a$ leaves the five models of the two $b$ rows times two choices of $p$. Hiding $b$ leaves three models of the $a$ row times four choices of $q,r$. At $P$ the units leave just one binary constraint and a free position. To realize the source the target must hide $a$ at $C$ and $b$ at $P$. The other child cannot supply $a$. Thus H fails as a sufficient condition for strict transport on a fixed placement. A sufficient strengthening is to select isomorphisms whose images of hidden sets are nested along the edges for each legal source mask. Different placements and the optimum of these new scripts remain separate questions.

## 6. Review and reproduction

* L01-01 and L01-02 reproduced byte for byte in separate directories. The two signs give the predicted force minima 2, 5 and 8 at $M=3$. For each sign and each of short, long and combined probes, 465 comparisons of 31 blocks yield ten classes with no discrepancy. Single-polarity sufficiency remains limited to that sample.
* L01-03 reproduced all 96 scores by an independent check. Six explicit upper trees and 90 exclusions leave 9 local and 13 strict pairs unresolved at $k=2$, and all 351 under either rule at $k=3$. Together with Section 4 the [certificates](../../experiments/results/cnf-opus-jan01-noon-review/prefix.json) check 48,804 subsets for 92 exclusions and 8,582 partial inputs for eight upper trees.
* The counterexample in Section 5 concerns consistency for one placement. It does not challenge J01-07's exact minima. The [watch](../pequalnp-watch.md) records the distinction between separate and simultaneous tests.

Run the following from the root and compare to the [saved outputs](../../experiments/results/cnf-opus-jan01-noon-review/).

~~~sh
for check in cross prefix hidden
do
  python3 -B -m experiments.results.cnf-opus-jan01-noon-review.$check
done
~~~
