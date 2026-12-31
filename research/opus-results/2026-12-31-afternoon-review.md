# December 31, 2026 · Afternoon review · What changes when two clauses exchange slots?

**First implication, refuted.** Fix the signed nonunits, one shared variable $x$, a leaf cap $L\ge1$, a join cap $d\ge2$ and either visibility rule. Suppose two originals give identical sets of minimum table counts under every compatible pinned model attachment, separately by boundary sign. Must their two [noon closures](2026-12-31-noon-review.md#1-what-the-matching-criterion-determines) agree? **No.** Even the union of attainable tree profiles can agree while the collective closure $C$ differs. The single-type downward closure $D$ agrees in this example. Its necessity remains open.

The distinction comes from one legal operation. The [morning matching theorem](2026-12-31-morning-review.md#1-exact-criterion-for-preserving-every-layout) keeps the nonunit in each slot fixed. The minimum allows two nonunits with identical support to trade slots. The proof below preserves the tree, every mask, the support of each slot and the signed table class at each node. A profile here forgets the identity of the signed record in each slot.

## 1. A local exchange with a uniform guarantee

Write $P=p_1\vee p_2\vee p_3$. Use the three clauses
$$
 A=P\vee r,\qquad B=P\vee\neg r,\qquad J=P\vee r\vee w .
$$
Start with the three positive $p$ units and positive $r$. No other records mention the four private positions $p_1,p_2,p_3,r$. Other records may use $w$ arbitrarily. Consider only compatible completed models.

**Lemma.** On every legal tree with every exposure, one can either reverse a single $p$ unit, or reverse $r$ and exchange the slots of $A$ and $B$, preserving the entire profile. The choice may depend on the tree.

**Proof.** For each of $A,B,J$ ascend from its leaf to the first node containing a $p$ unit. This includes ties inside a leaf. A selected true unit at that node remains present at all ancestors.

1. If some node contains $J$ and the $r$ unit but no $p$ unit, protect $J$ with $r$. Protect $A,B$ at their first meetings with $p$ units. At most two $p$ units have been used.
2. Otherwise, if some node contains $J$ and one of $A,B$ but no $p$ unit, the two clauses have the same first meeting with a $p$ unit. Protect both there with the same unit and protect the remaining clause at its own first meeting.
3. In either case reverse an unused $p_i$. At any node containing its unit, every affected clause present is already satisfied by a retained unit inside. For $J$ protected by $r$, this follows from nesting of the two nodes containing $J$. Process retained units first. A contradiction with an input gives conflict on both sides. Otherwise remove the satisfied clauses for propagation, retaining the coordinate set. Only the changed unit can still use $p_i$. Its sign flip transports the table. At nodes without this unit use the identity.
4. In all remaining trees reverse the $r$ unit and exchange $A,B$. At a node without $J$ the new records are exactly the old ones under a sign flip of $r$. At a node with $J$ but no $p$ unit, none of $A,B,(r)$ is present, so use the identity. At a node with $J$ and a $p$ unit all three clauses present there are satisfied whenever that unit is respected. Process it first and apply the $r$ flip after removing the satisfied clauses.

Each map works on all partial inputs at the node, including an internal change of coordinates for hidden variables. The argument fixes $w$ and all exterior variables. Equal supports preserve every shared-position requirement and every parent-child inclusion. All changed completions still satisfy the clauses. $\square$

**Why slots matter.** In a binary layout pair $A,B,J$ with distinct $p$ units, keeping $r$ outside. To obstruct the $r$ change too, join $B$ with $(r)$ first, then its assigned $p$ unit. Use full exposures inside the branches. At the $B,(r)$ node reversing only $r$ changes the number of successful total inputs from seven to eight. Reversing any one protected $p$ instead loses successful inputs in its branch. Thus these three $p$ alternatives and the $r$ alternative together cannot cover even this one fixed layout. The exchange avoids the obstruction.

[Exhaustive check](../../experiments/results/cnf-opus-dec31-afternoon-review/exchange.py). On the seven slots there are 127 nonempty subsets. The checker verifies each allowed move at each such node on all partial inputs of its support, giving 71,490 comparisons. Intersect the move masks over each of the 10,395 unordered binary trees with seven distinct leaves. Every intersection is nonempty. For 126 trees the exchange is the sole move admitted by these sufficient tests. This count makes no claim about arbitrary other moves. Extra records restrict a tree to a laminar collection of subsets of the seven slots. Refining such a collection to a binary tree can only add tests. The proof handles outside records and both visibility rules directly.

## 2. Two actual originals

Take four arms $i=1,\ldots,4$ with the seven positions $p_{i1},p_{i2},p_{i3},r_i,h_{i1},h_{i2},w_i$ each. Including $x$ gives 29 positions. Each arm uses $A_i,B_i,J_i$ and
$$
 H_i=x\vee h_{i1}\vee h_{i2}\vee w_i .
$$
Require exactly one $w_i$ by their positive disjunction and the six negative binary pairs. There are 23 nonunits in both originals. Pin $p_{i1},p_{i2},h_{i1}$ positive throughout, then pin $p_{13}$ negative, $r_2$ negative and $h_{32}$ positive. Call this $G$. In $F$ also pin $w_4$ negative. Leave $x$ free.

Every setting of the remaining nine free private bits works with each allowed choice of the marked arm (the one with true $w$). At each sign, $G$ has $4\cdot2^9=2048$ models and $F$ has $3\cdot2^9=1536$.

**Exact types.** Record the triple $(p,r,h)$ on each arm, with the two counts of positive units and the truth bit on $r$. Take the marked triple first and the other three as a multiset. The binary pairs identify the markers and their orientations. The width-five clauses identify the attached groups. In each, $r$ alone among the four nonmarkers occurs with both signs. The $p$ positions have only positive occurrences. The clause using $x$ and this marker identifies its $h$ pair. These invariants force the key, and arbitrary arm permutations and within-group permutations realize every identification in it. The origin of each unit is retained separately from the completed table observation.

In a key from $G$ the physical slots 1, 2 and 3 need distinct arms with $p=2$, $r=0$ and $h=2$, respectively. Arm 4 has no requirement. $F$ requires the marked arm to occupy one of the first three slots. Therefore a key of $G$ lies outside $F$ **exactly** when its marked triple is $(3,1,1)$. If any requirement holds, exchange the marked arm from slot 4 with the arm in a slot it qualifies for. Conversely this triple meets none. The three blanks of an extra key already meet the three requirements in some order. They can be kept for any change of the marked triple, with an appropriate reassignment of physical slots.

The [enumeration](../../experiments/results/cnf-opus-dec31-afternoon-review/exchange.json) gives 622 keys in $F$ and 673 in $G$ at either sign. Here is a direct count of the 51 extras. Regard each blank as the subset of the three requirements it meets. All must be nonempty, giving $\binom{9}{3}=84$ multisets. A distinct assignment fails precisely if two blanks are the same singleton or the union misses a requirement, by the three-set marriage condition. The first removes $3\cdot7=21$ multisets. The second removes $3\binom{5}{3}-3=27$. Both apply in $3\cdot5=15$ cases, since the third blank must miss at least one of the two other requirements. This leaves $84-21-27+15=51$. The checker compares all role placements with the literal enumeration of both originals.

## 3. Comparison with every pinned attachment

Use $F,G$ also for their families at the chosen boundary value. Take any $t\in G\setminus F$. Keep the blanks fixed.

* **Least score.** By Section 1 every tree for $t$ transports to a tree on a member of $F$. The new marked triple is $(2,1,1)$ or $(3,0,1)$. Reassign whole arms to physical slots when needed. This renaming fixes the boundary. In particular $\min b_F\le b_t$ after every compatible pinned attachment. The union of attainable profiles agrees since $F\subset G$.
* **Greatest score.** Change the marked triple to $(3,1,2)$, a member of $F$. Both true $h$ units occur together only in $H$. Retain the first to meet $H$ and reverse the other to reach $t$. This works on every tree without exchanging clauses. Thus $b_t\le\max b_F$ and $t\in D(F)$. In particular $D(G)=D(F)$ even in the full ambient universe.
* **Complete score sets.** The minimum for each completed model is one or two by the unit-first tree. A nonempty subset of those values is determined by its endpoints. This proves equality of the sets of minima. The two arguments can use different members of $F$. Equality is pointwise in each pinned attachment. Every context completion with the wrong boundary value contributes nothing. Taking unions gives the claim for arbitrary original model contexts and signed wiring.
* **Failure of collective closure.** Match all three $p$ positions of the marked arm to $A,B,J$ separately. In any aligned target the marked arm stays marked, since the marker positions have both signs and cannot reverse under the matching criterion. Neither can $r$. Increasing $h$ needs a reversal of a unit false on $H$, also ineligible. The matching blocks every decrease of $p$. No allowed placement reaches $F$, irrespective of the other arms. Hence $t\in C(G)\setminus C(F)$. Equivalently the abstract binary score taking two on $C(F)$ and one elsewhere separates the least scores, while no actual attachment does.

The checker also restricts both closures to the 960 keys in the box $p\in\{2,3\}, r\in\{0,1\}, h\in\{1,2\}$. Within the box a matching can protect all true $p$ units simultaneously in every arm. Conversely each requested reduction $h=2\to1$ always has a spare unit. Thus only these $h$ reductions matter for both calculations. The restricted collective closures have sizes 622 and 673, and the two restricted downward closures both have size 788. No size is claimed for a closure beyond the box.

## 4. Every size, unions and overlaps

For $n\ge29$ put $k=\lfloor n/29\rfloor$ copies on distinct hubs starting with the named $x$. Join the hubs consecutively by positive binary clauses and extend the path by $n-29k$ fresh variables. Pin all other hubs and tail variables true. Both signs of $x$ work. The binary component of $x$ is the rooted path, including the singleton case. It fixes every hub. The marker cliques lie in separate binary components. Each hub's four $H_i$ clauses locate its copy. Thus the key is the ordered tuple of the copy keys.

The exchange proof works in one copy at a time with all other records present. At each sign, all $2^k$ choices of original give the same responses and the same $D$. They have pairwise distinct $C$. At a coordinate allowing $G$ on one side and only $F$ on the other, choose any extra key. The three-edge matching of Section 3 on just that coordinate prohibits transfer to the second family. The products give **exponentially many distinct collective closures in one actual response class**, even at fixed signed nonunits.

| Quantity per boundary sign | Count |
|---|---:|
| Original/model pairs on one original with $j$ copies of $G$ | $1536^{k-j}2048^j$ |
| Completed types on it | $622^{k-j}673^j$ |
| Union and intersection of type families over all choices | $673^k$ and $622^k$ |
| Sum of original/type incidences | $1295^k$ |
| Intersection of two families with $a$ common $G$ coordinates | $622^{k-a}673^a$ |
| Common labelled models of those two originals | $1536^{k-a}2048^a$ |

The proof tags of distinct signs are disjoint. On the $2^k$ original choices every pair of types from the union occurs together on the all-$G$ original, including opposite signs when the model is allowed to vary. More precisely, a type needs a $G$ at every coordinate with an extra key. For two types whose two sets of required coordinates have union of size $b$, their projections intersect on exactly $2^{k-b}$ originals. All these counts concern a particular family of satisfiable originals. They place no lower bound on data needed for unrestricted response equivalence.

At all sizes, including smaller ones, the [count theorem](2026-12-29-dawn-review.md#6-which-partitions-are-complete) tags each accepted proof by verdict and its unique minimum. Every finite original has either a model or an accepted refutation. Different verdicts never overlap. Projected minima of the same verdict overlap exactly on originals whose spectrum contains both. The possible nonempty spectra across sizes are the three nonempty subsets of $\{1,2\}$ for models and for addition-only RUP with join cap at least three. Binary RUP has $\{1\},\{2\},\{1,2\},\{2,3\},\{1,2,3\}$. Verdict and whole spectrum partition the originals. A single chosen proof can discard other minima. This observation leaves actual signs, original pins, assignments, alignments, tree choices, proof roles and script history in variable data. In particular a swapped model clause gives no license to permute lines of a refutation, discard an empty premise or move the terminal proof line.

## 5. Why the number of score values matters

[U31-01](2026-12-31-U31-01-closures.md) found that all 1,324 distinct family pairs merged by the binary classification in its census separate with three abstract values. There is a general explanation. Let $C$ be any extensive, monotone, idempotent closure on a finite type universe with $C(\varnothing)=\varnothing$. Allow every score $f$ in an ordered chain with at least three values satisfying
$$
 t\in C(S)\quad\Longrightarrow\quad f(t)\ge\min f(S)\qquad(S\ne\varnothing).
$$
The largest family with the same score sets as $B$ under every such test is
$$
 H(B)=\{t:t\in C(B\cap C(\{t\}))\}.
$$

Indeed every $s\in C(\{t\})$ has $f(s)\ge f(t)$. Membership in $H(B)$ forces equality at some such $s\in B$, so adding all of $H(B)$ does nothing to the image. Conversely, for $t\notin H(B)$ put $U=C(\{t\})$, $V=C(B\cap U)$. Assign three increasing values off $U$, on $U\setminus V$, and on $V$ respectively. Both upper sets are closed and $V\subseteq U$, which verifies every inequality. The middle value occurs on $t$ and nowhere in $B$. Therefore any equivalent family is contained in $H(B)$.

For the matching relation, every nontrivial single transfer strictly decreases the number of nonunit occurrences agreeing with the mark. Thus each source in $C(\{t\})$ other than $t$ has strictly more agreements than $t$. Even a collective transfer from $t$ into these sources is impossible, by the empty matching. So $H(B)=B$ for this abstract language. The [check](../../experiments/results/cnf-opus-dec31-afternoon-review/thresholds.py) covers all 2,271 closure systems on four labelled points fixing the empty set, including ones with no such strict statistic. This result is conditional on the score inequalities and availability of every test. It does not show that accepted RUP scripts can realize the middle-value test.

## 6. The smallest open finite comparison

[U31-04](2026-12-31-U31-04-detect.md) left a lower-end comparison at one private position. Take singleton leaves and binary joins, orient the shared unit positive and name its index 1. Orient the private unit positive at 2. The two types $B=(1,2)$ and $I=(1,-2)$ differ in whether the private unit satisfies the binary clause. Add positive units on all listed positions. The following entries are minima in order $(B,I)$.

| Context nonunits | Visibility | Scores |
|---|---|---|
| None, boundary unit only | either | $(2,1)$ |
| $(1,3,4),(1,-3,-4,-5,-6)$ | local | $(1,2)$ |
| $(1,3,4,5),(1,-6)$ | strict | $(1,2)$ |

The last row uses the earlier S context. To reflect the sign, negate position 1 throughout, including its context occurrences. The [trees and exclusions](../../experiments/results/cnf-opus-dec31-afternoon-review/binary.json) verify both signs. The two cuts distinguish the three nonempty families $\{B\},\{I\},\{B,I\}$ from their least scores alone, and also from their greatest scores alone. Both closures are the family itself here. On any fixed core with one private variable these are the only possible competing types. If both private values work then all nonunits have true boundary literal, and zero or both possible clauses leave only one type by private renaming. Empty fibres are detected by the absence of an answer. This settles the endpoint questions at one private variable for these caps. It strengthens the [earlier classification by whole responses](2026-12-29-noon-review.md).

## 7. Review and reproduction

* The three submissions [U31-01](2026-12-31-U31-01-closures.md), [U31-02](2026-12-31-U31-02-arms.md) and [U31-03](2026-12-31-U31-03-products.md) reproduced twice, byte for byte. They cover 1,486 small closure cases, the 160-key noon box and 7,096 checks on two copies, respectively. Section 5 supplies the general abstract explanation for the three-value census.
* [T31-05](2026-12-31-T31-05-layout.md) and the main [U31-04](2026-12-31-U31-04-detect.md) tables were checked with an independent calculation of each score using their input generators. In T31-05 the 137 contexts at each sign give 45 local and 52 strict separations for two private positions. Both strict upper trees for the disconnected separator are included in [the replay](../../experiments/results/cnf-opus-dec31-afternoon-review/audit.json). In U31-04 the reported unresolved counts hold for the stated tests. Different counts at opposite signs reflect a suite that is not closed under boundary reflection. The separate wider negative survey is unnecessary for Section 6 and was not replayed.
* These two audits checked 754 explicit trees on 617,020 partial inputs. They excluded 422 cases by comparing the number of successful total inputs and exposed forces on empty input over every split and legal mask on 102,850 subsets in total. The [new endpoint certificates](../../experiments/results/cnf-opus-dec31-afternoon-review/binary.py) separately cover the opposite cuts. These small decisions concern only the specified completed record sets.

Run from the root with assertions enabled and compare stdout with the corresponding JSON in the [result directory](../../experiments/results/cnf-opus-dec31-afternoon-review/).

~~~sh
python3 -B -m experiments.results.cnf-opus-dec31-afternoon-review.exchange
python3 -B -m experiments.results.cnf-opus-dec31-afternoon-review.thresholds
python3 -B -m experiments.results.cnf-opus-dec31-afternoon-review.binary
python3 -B -m experiments.results.cnf-opus-dec31-afternoon-review.audit
~~~

**First remaining implication.** Does equality of the response sets under all pinned model attachments force the single-type downward closures $D$ to agree? Recovering $D$ from the greatest score alone would suffice. An abstract separation by itself cannot establish this. For refutations the bridge from abstract tests to accepted scripts remains open.
