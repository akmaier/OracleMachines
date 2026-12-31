# December 31, 2026 · Morning review · What a fixed proof layout can distinguish

**First implication, refuted.** Keep the signed nonunits fixed. Do identical responses under every attachment force the same minimal and maximal completed types under the [shared-column order](2026-12-31-dawn-review.md#1-lowering-a-count-shared-by-several-clauses)? No. Two 13-position originals have three versus four types, all extremal for that order. Their responses agree under every model attachment.

The key is to allow a different representative of a target type for each tree. A clause can protect one first arriving unit. When several clauses share positions, a **matching** describes exactly which positions they can protect simultaneously. This gives an exact implication for fixed layouts and a sufficient test for the coarser observation that minimizes over layouts.

## 1. Exact criterion for preserving every layout

Use the [record and interface conventions](2026-12-29-dawn-review.md#1-observation-and-claims). Add every unit of a supplied model and merge duplicates. Keep the original, record roles and actual assignment separately. Fix the named boundary $x$, its sign, the signed nonunits and the private positions. A target type includes all its placements on this same structure under signed private renaming fixing $x$. A **layout** specifies the entire tree, the record in each slot up to reversal of a private unit, and the exposure masks. Preserve the signed propagation table class at each node, with one bijection for all its partial inputs. Bijections can differ across nodes.

Orient the source units positive privately. Write $P$ for the private positions whose unit satisfies **every** nonunit occurrence of that position. Include isolates. Let $\mathcal T$ list sets of positions on which an allowed target placement changes the units. Keep all nonunits fixed after alignment. This can describe one target type or a collection. The quantified claim is that for **every** compatible pinned attachment and **every** legal source layout there **exists** a target placement preserving the layout and every table class. Attachments share only $x$. Cap pairs $L\ge1,D\ge2$ and either visibility rule are allowed.

**Matching theorem.** Make a bipartite graph between nonunits and their positions in $P$. For a matching $M$ write $V_P(M)$ for the matched positions. The quantified claim holds if and only if
$$
 \forall M\quad \exists T\in\mathcal T\quad
      T\subseteq P,\qquad T\cap V_P(M)=\varnothing .
$$
The empty matching is included. When this fails, **one** strictly legal binary layout of the unattached records rules out **every** target placement, already by counting successful total inputs.

**Sufficiency.** In an arbitrary source layout, for each clause incident with $P$ go up from its leaf to the first block containing a unit of one of its incident positions in $P$. Select one such unit, resolving ties arbitrarily. Several clauses may select the same unit. Keep one selecting clause for each distinct selected unit. The resulting edges are a matching, as no clause selected twice. Choose $T$ as in the criterion. Every selected unit survives.

At a node containing a reversed unit and a clause mentioning it, that clause's first meeting has occurred. A selected true unit inside satisfies it. Propagate those units first. Inputs contradicting them give conflict on both sides. Otherwise remove the satisfied clauses for propagation while keeping the coordinates. Each reversed unit present now has no other occurrence in the reduced block. Flip those coordinates internally, including hidden ones. Restrict the flips to the exposed coordinates for the table comparison. Reversed units outside the block induce no flip there. This carries all conflicts and new exposed forces correctly. Neither exterior use nor any parent-child exposure inclusion changes. The proof covers simultaneous changes, tied meetings inside one leaf, arbitrary regrouping of the source and arbitrary outside records on the shared boundary.

**Necessity.** Fix a matching meeting every $T$ contained in $P$. For every private position outside $P$ choose one clause in which its unit falsifies its literal. Assign the unit to that clause. Make a separate branch per clause, first joining it with its assigned false units, then with its matched positive unit if present. Complete the tree with the remaining units. Use binary joins, singleton leaves and full support exposures within these branches. Keep the boundary unit outside and use an empty root exposure. This is strictly legal.

* If a placement changes a unit outside $P$, inspect the end of its assigned false-unit block, before any matched unit arrives. Initially all those units falsify their literals. After reversal at least one satisfies the clause. With $k$ unassigned clause positions the number of successful total inputs rises from $2^k-1$ to $2^k$, even when several assigned units change.
* Otherwise some matched unit changes. In its branch all earlier false units are unchanged. The matched unit used to satisfy the clause and now falsifies its literal. The count on the remaining $k$ free positions drops from $2^k$ to $2^k-1$.

Only units inside the block constrain inputs there. A signed bijection preserves the total success count. The branches use disjoint record slots, so these obstructions coexist in a single tree. The empty family case is immediate. $\square$

**Consequences.** Write $B\preceq A$ for transfer from type $A$ to a single type $B$, allowing all its placements. Thus $b_B(K)\le b_A(K)$ for every pinned attachment $K$ by taking an optimum for $A$. The converse about optima is open. Representatives can be aligned before composing transfers. On isomorphism classes the relation is a partial order. A nontrivial transfer strictly decreases the number of nonunit literal occurrences agreeing with the units. Reversals of isolated units alone are signed isomorphisms. Mutual transfer of individual types is therefore exactly signed isomorphism. The [dawn rule](2026-12-31-dawn-review.md) follows since $t$ clauses can match at most $t$ positions in an identical group.

For a **set** of target types the criterion yields an existential choice for each tree. It need not select a single type that works for all trees. For example take
$$
 (x\vee a\vee b),\quad(a\vee b\vee c\vee d),\quad(\neg x\vee c\vee d)
$$
with all units positive. Use targets flipping one of $a,b$ or one of $c,d$. The two pairs are distinct orbits because the sign of $x$ is fixed. Each pair can be matched, while the four positions together cannot be matched to three clauses. Thus the union covers every layout although neither orbit does alone. These two target types are a collection of completed records. Optional pins realizing both would also allow the all-positive source. This example alone makes no claim about two different originals.

## 2. Two originals with unequal shared-column extrema

At hub $x$ use three pairs of private positions $A,B,C$. Take three clauses
$$
 x\vee\bigvee A\vee\bigvee B,\quad
 x\vee\bigvee B\vee\bigvee C,\quad
 x\vee\bigvee C\vee\bigvee A .
$$
Use a second copy with disjoint private positions at the same hub. In each copy call a mark level $i$ when $i=0,1,2$ private units are negative, on distinct pairs. Each clause retains at least two true private literals. Both signs of $x$ are allowed. The three pairs can be permuted and both positions within each exchanged. Among the displayed marks the level is a complete invariant. After removing the hub, the two connected components can only be preserved or exchanged. Hence a sorted level pair determines the completed type exactly.

Every private position occurs twice and each repeated column has size two. In the dawn order no positive count can be lowered here. All these types are both minimal and maximal. The matching theorem nevertheless gives two new steps.

* From level zero any of six positions can be reversed to reach level one. Only three can be matched.
* From level one any of the four positions on the two untouched pairs can be reversed to reach level two. Again only three can be matched.

No predetermined flip works for every layout, since its position can be matched. The target **type** in each step is fixed. The representative depends on the layout.

Write $I$ for the first copy and $J$ for the second. In each copy use the first positions of pairs $A,B$ as the only candidates for negative units. Pin every unmentioned position positive. Leave $x$ free.

| Original | $I$ | $J$ | Types per sign |
|---|---|---|---|
| $F$ | $A_1,B_1$ free | $A_1$ negative | $01,11,12$ |
| $G$ | $A_1$ free | $A_1$ negative, $B_1$ free | $01,02,11,12$ |

Each has four assignments per sign. Fix any compatible completed attachment $K$. Write $b_{ij}$ for the minimum of the completed type after attachment. By the two steps,
$$
 b_{12}\le b_{02}\le b_{01},\qquad b_{12}\le b_{11}\le b_{01}.
$$
Both originals contain both endpoints. Since model minima take only the values one and two, the set of answers is exactly $\{b_{12},b_{01}\}$ on both. This holds for every pinned $K$, so incompatible signs contribute nothing and taking unions proves equality for all original model contexts. Every profile also transports to the common $12$, giving equality of the unions of attainable profiles. The separate endpoint argument is needed for the spectra of minima.

## 3. Uniform scope, unions and overlaps

For every $n\ge13$ take $r=\lfloor n/13\rfloor$ copies of Section 2 on consecutive distinct hubs, starting with named $x$. Connect consecutive hubs by positive binary clauses and extend the path with $n-13r$ extra positions. Pin the path true except at $x$. The binary path fixes each hub by distance from $x$. When the path has no edge the named hub already fixes the only copy. A tail endpoint supplies no repeated column with surplus positions. These are connected originals of width at most five, on the same signed nonunits. The construction permits both boundary signs. At each sign separately:

| Quantity | Value |
|---|---:|
| Original choices and different dawn extremal descriptions | $2^r$ |
| Labelled models per original | $4^r$ |
| Types with $k$ copies of $G$ | $3^{r-k}4^k$ |
| Union of types | $4^r$ |
| Common intersection | $3^r$ |
| Incidences of originals and types | $7^r$ |
| Intersection for a pair choosing $G$ together at $j$ hubs | $3^{r-j}4^j$ |
| All-attachment response classes in this construction | 1 |

The counts follow by independent products, and the response follows from the common endpoint vectors. Opposite signs are disjoint at the marked level. The all-$G$ original alone has $4^r$ mutually inequivalent types for the **fixed-layout** criterion at each sign. A reusable description with $q$ tags and at most $s$ variable bits per record, including all accessible distinguishing side data, must satisfy
$$
                   q(2^{s+1}-1)\ \ge\ 4^r
$$
if sharing a description promises mutual layout substitution. Even allowing every grouping cannot remove the bad layout under that promise. This bound does not apply to a scheme allowed to discard the layout and optimize afresh. With unbounded data a single interpreter can retain the complete signed structure and marks.

For all sizes including those below 13, [the general count partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still covers every completed model and accepted addition-only RUP refutation. Tag by verdict and unique minimum. The uniform ranges are 1–2 on models, 1–3 on refutations for binary joins and 1–2 on refutations at higher join caps. These bounds need not all be attained at each size. On original CNFs, projection by existence covers the domain by model existence and refutation completeness. Opposite verdicts are disjoint. Two same-verdict projections overlap exactly when both counts occur on one original. Storing the verdict and the whole nonempty spectrum instead gives disjoint exhaustive original classes. One proof alone need not supply that spectrum.

## 4. A refutation can mention the changed positions

For an accepted addition-only RUP record retain normalized premises and derived records before the terminal empty proof line. An empty premise stays in the record set. Preserve premise and derived roles, duplicates in the history and order separately. Consider mutable private positions with a unique premise unit, no opposite unit and no derived unit on them. Keep all other records fixed. Use **all** nonunits, including derived clauses, when defining $P$ and matching. The layout argument in Section 1 applies unchanged to these slots, even in inconsistent blocks. Its necessity argument uses comparisons within the constructed branches, which can be joined to the rest afterwards.

For a transfer provided by the sufficient direction, each affected nonunit has a retained satisfying **premise** unit. Consequently the script remains RUP after reversal. To check a line mentioning a changed position, negating the whole line immediately contradicts such a retained unit. On any other line, process the retained premise units first, discarding the satisfied affected clauses of the prefix. The reversed units can then constrain only their own positions, which are absent from this line's assumptions. The result of that propagation check is identical. This includes the terminal empty line and persists under outside premise extensions. The same argument works back for each such retained choice.

The placement may depend on the layout. To compare minima for a single target proof one still needs all choices to represent that target. The argument does not identify the spectra over arbitrary alternative scripts. A countercontrol uses all four signed binary clauses on $x,y$ and units $p,\neg q$. The script $(p\vee q),(x),\Box$ passes. Reversing $p$ invalidates the first line. There is no retained unit satisfying $p\vee q$.

## 5. Checks and review decisions

Run twice from the repository root and compare stdout with the [saved JSON](../../experiments/results/cnf-opus-dec31-morning-review/).

~~~sh
python3 -B -m experiments.results.cnf-opus-dec31-morning-review.matching
python3 -B -m experiments.results.cnf-opus-dec31-morning-review.triangles
python3 -B -m experiments.results.cnf-opus-dec31-morning-review.audit
~~~

* **Matching.** On the three declared positions oriented by an all-positive supplied mark, enumerate zero to two compatible nonunits among 16 possibilities. For each of 137 cores test every nonempty family of alternative private marks. Independent recursion over all binary splits intersects the surviving target sets at child blocks and checks successful total-input counts. It agrees in all 468 comparisons, with 41 transfers and 427 obstructions. This finite invariant test alone would be insufficient to establish table equality. A separate exact propagation replay on the level-one triangle checks 18,656 block and exposure comparisons over 10,581,616 partial inputs at both signs.
* **Products.** All $6!$ private permutations give 48 support automorphisms in one copy. Orbit sizes are 1, 6 and 12. The checker verifies products and pair intersections for both signs at every size 13–64. In 3,248 RUP replays, 2,660 include a changed position on a derived line. The unguarded control fails as required.
* **[S31-01](2026-12-31-S31-01-shared.md).** The crossing-support and two-group block checks reproduce at both signs. The sharpness result concerns prescribed unit slots. The independent audit correctly withdraws unconditional necessity of one survivor per clause.
* **[S31-02](2026-12-31-S31-02-ternary.md).** The 14-class result stands. The 207 visits enumerate 183 distinct labelled contexts because unused positions add no unit in that script. The three-position loop includes the empty choice. For 98 contexts the necessary signature test rules out score one at private count one. For the other 85, explicit strictly legal trees attain one at count two, verified on 72,049 partial inputs. Thus none gives $(1,1,2)$. This establishes minimality only in the enumerated domain. The local control on the dawn strict context also gives $(1,1,1)$.
* **[P30-27](2026-12-31-P30-27-pairs.md).** Replayed the [positive-sign table](../../experiments/results/cnf-opus-dec31-midnight-review/fibres.py) and independently reflected the entire boundary for the 17 compatible negative-sign columns. Per sign 831 of 1,268 disjoint pairs are distinguished. The 437 remaining have one common profile in 405 cases and two profiles in 32. No unrestricted equivalence follows. The S31-01 submission and earlier independent replays reproduced twice. For S31-02 and P30-27 the new checks replace the long original enumerations.

**First remaining implication.** Under the order of single-type layout transfer, keeping both extremal sets remains sufficient by the two-value argument. Does agreement under every attachment force those extrema, or can the choice of a target **type** also depend on the source tree on two actual originals? The collective example in Section 1 concerns a selected collection only. An independent gap is whether a pair incomparable for fixed layouts becomes comparable after unrestricted minimization. Neither the finite verdict partition nor the layout lower bound settles that question.
