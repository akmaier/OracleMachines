# January 1, 2027 · Dawn review · When extra hiding capacity does no harm

**First implication.** For fixed signed nonunits, named boundary $x$, leaf cap $L\ge1$, join cap $d\ge2$ and visibility rule, does equality of model spectra against every pinned attachment imply equality of both [exact cut closures](2027-01-01-midnight-review.md#1-what-a-model-tree-needs-from-its-masks) $C_\#,D_\#$?

**No.** The two originals below have 41 positions, 23 versus 27 completed types per sign, different closures of each kind, and identical spectra for every compatible attachment. One direction of the proof needs only an inequality on capacities. A second, single tree per type rules out *all* exact placements to any other type in the example.

## 1. One direction of substitution

Use the [record and table conventions](2026-12-29-dawn-review.md#1-observation-and-claims). A model completion adds all model units, merging duplicates. A type quotients signed private renamings fixing the named boundary. The original, its pins, the assignment, the record roles and the actual bijections remain data. At each node the table records propagation conflict or the newly forced exposed literals for every partial input. One signed map must work for all inputs at that node. Different nodes may use different maps. The score $b$ minimizes, over legal trees and exposures, the maximum number of distinct table classes at any one arity.

**Lemma (J01-04, fixed placement).** Suppose two placements on a tree of completed models have isomorphic full tables at every node. The target realizes every source vector of exposed arities, matching table classes at every node, iff its internal counts are at least the source counts at every node.

**Proof.** Write $V_v,W_v$ for support inside and outside node $v$, and $N$ for total support. Internal capacity is $I(v)=N-|W_v|$. For a reserved exterior boundary, count it in the exterior throughout. In the actual attached tree use the true complement, including at the root where the boundary may be hidden. The [mask lemma](2027-01-01-midnight-review.md#1-what-a-model-tree-needs-from-its-masks) gives exactly $0\le h_v\le I(v)$ hidden positions under local visibility. Strict visibility adds $h_v\ge\sum_{u\text{ child of }v}h_u$. Indeed the hidden sets of siblings are disjoint and must stay hidden, and one can fill the rest upwards from the internal positions. A deficit at $v$ precludes the source vector hiding all $I(v)$ internal positions there and the same positions at its ancestors, hiding nothing elsewhere.

Conversely, greater capacities allow all source counts. The full arities are equal. Each internal variable has its model unit inside. Coordinates forced on empty input can be interchanged with signed swaps matching their forced values. Propagate them first. An inconsistent input conflicts and a consistent input leaves exactly the same residual problem with these values set. Thus the image of the source hidden set can be moved to the selected target hidden set. Leave hidden inputs unset and discard hidden outputs to obtain the desired exposed table. This final comparison is of unrooted observed classes after attachment. $\square$

Write $t\leadsto_{\ge}E$ if on **each** binary tree with singleton records of $t$ there is **one** placement of a completion in $E$ using all its records once, with

* full tables signed-isomorphic at every node fixing $x$ positively wherever present,
* the merged boundary unit in its slot, and presence of $x$ preserved on each side of every cut,
* target $I(v)\ge I_{\rm source}(v)$ at every node, equivalently no larger outside support.

This is the midnight relation with only one change, relaxing equality in the last condition. It composes by using the intermediate placement as the next source. To attach a compatible pinned model $K$, retain the merged boundary unit with the core. Project any tree onto core slots, contract unary chains and refine tied leaves and multiway joins to binary. Each old nonempty core block survives. Empty ones require no substitution. Restore the exterior slots. Support sizes on each side add with the same correction for $x$, so the inequalities survive. The full maps extend by identity on attached variables. The two propagation closures alternately exchange forces at $x$ until conflict or stability, which gives the closure of the union. Apply the lemma to the restored tree, including its root. Hence
$$
 b_t(K)\ \ge\ \min_{s\in E} b_s(K).
$$
This compares existing completed records and tree observations. It gives no method of finding a witness.

Put $C_{\ge}(E)=\{t:t\leadsto_{\ge}E\}$ and $D_{\ge}(E)=\{t:\exists s\in E,\ s\leadsto_{\ge}\{t\}\}$ in the same ambient type space. The former preserves the minimum and the latter the maximum, by reflexivity and the inequality. A model scores 1 or 2 by joining its units first. Thus equality of both closures suffices for equality of spectra, with empty fibres treated separately. The implications below concern necessity.

## 2. Three spokes with individual pendant variables

Take private spokes $a_0,a_1,a_2$ and private positions $z_0,z_1,z_2$. The three rows are
$$
 R_i=\bigvee_{j\ne i}a_j\ \lor\ z_i\ \lor\ T,
$$
where $T$ is the same possibly empty disjunction on outside variables. The six own units and these rows are the only records using these positions. High means six positive units. Low reverses one spoke unit. Permuting the spokes and their corresponding pendants gives a single low type.

**Lemma (finite exchange).** High transfers to low by $\leadsto_{\ge}$ in any surrounding completed model. With empty tail and the nine records alone, exact internal counts can prevent this transfer.

**Proof of transfer.** Keep rows in place. A move permutes the six unit slots and chooses one negative spoke. For a slot subset $S$ require

1. equal private support size in $S$ and no greater target private support size in its complement,
2. each row present in $S$ either meets a positive private unit on both sides or meets no incident private unit on either side.

These conditions suffice. Propagate the units first. The untouched rows are identical, including their private positions. Fix their coordinates and all exterior positions, pair the equally many unit positions with their signs adjusted, and match the remaining free coordinates arbitrarily by equal support sizes. This works on every partial input, including those conflicting with units. The same conditions suffice after placing any exterior records back because private support is disjoint. Project any larger tree to the nine records as in Section 1.

Here is the complete finite test. Label the units $0,\ldots,5$ in spoke then pendant order, the rows $6,7,8$ in order. Their private bit masks are $14,21,35$. For $S$ let $G(S)$ be the set of moves satisfying the two tests there. For each nonempty $S$, count rooted unordered binary trees by their surviving move set. A singleton contributes once to $H_S(G(S))$. For each unordered nonempty split $A,B$ of $S$ and each pair of child entries add
$$
 H_A(U)H_B(V)\quad\text{to}\quad H_S(G(S)\cap U\cap V).
$$
Induction at the root counts each tree once and uses the same move for every node. The [executable proof](../../experiments/results/cnf-opus-jan01-dawn-review/exchange.py) applies this recurrence to all $6!\cdot3=2160$ moves. An independent set implementation enumerates each tree separately with the 19 listed moves only.

| Moves | Trees | Distinct surviving sets | Empty sets counted with multiplicity |
|---|---:|---:|---:|
| 2,160 | 2,027,025 | 70,604 | 0 |
| 19 | 2,027,025 | 5,551 | 0 |

The tree count is $15!!$. On 20,850 trees no direct flip with units left in place passes these sufficient tests. This statistic alone would give no exclusion for other placements.

**Exact obstruction.** Pair each spoke unit to a distinct incident row cyclically, then join the three pairs and add the pendant units above. Singletons force row versus unit by arity. Each pair has the row width $r$ as its support and zero internal variables. A nonincident unit increases the arity. A pendant paired to its own row becomes internal. Hence the three target pairs must use all three spokes, even allowing row permutations. One is negative. The successful total inputs to a positive pair number $2^{r-1}$, to a negative one $2^{r-1}-1$. This contradicts full table equality. $\square$

## 3. Two originals with the same responses

Use $x$ and a pinned positive $q$, with $(x,q)$. Three arms have markers $w_1,w_2,w_3$. Include their positive triple and three pairwise negative binaries, forcing exactly one marked arm. Add $(x,q,w_i)$ for each arm. Give each arm two disjoint copies of Section 2, tails $w_i$ and $w_i\lor x$ respectively. This gives $2+3(1+12)=41$ variables.

In $G$ pin every pendant and the first two spokes of each group positive. Pin the last spoke in the first group of arm 1 positive, and in the second group of arm 2 negative. Leave all other positions free. In $F$ add $\neg w_3$. These are restrictions of originals. Their added pins merge with the corresponding units on completion.

**Types and overlap.** Each arm has a two-digit state recording its two positive spoke counts. The key is the marked state and an unordered pair of blank states. These are exact signed types for each fixed sign of $x$. The binary at $x$ identifies $q$, the other binaries identify the markers, their signs are fixed by the tag rows, and widths four and five identify the two groups. Within a group a spoke occurs twice and a pendant once among the rows. All permitted spoke permutations extend to pendants. Conversely, permutations matching a key give an isomorphism.

Among the 40 keys, $G$ admits precisely those allowing distinct arms with first digit 3 and second digit 2 respectively. In $F$ the marked arm must also be one of these two chosen arms. Each sign gives 32 labelled models in $F$, 48 in $G$. Of the keys 23 occur in both, four in $G$ alone and 13 in neither. The four extras have marked state 23 and blank pairs
$$
 \{22,32\},\quad \{22,33\},\quad \{32,32\},\quad \{32,33\}.
$$
For each extra $t$, changing only its marked state to 33 gives $u\in F$ and changing it to 22 gives $v\in F$. Apply Section 2 first in group one and then in group two. For every attachment,
$$
 b_u(K)\ge b_t(K)\ge b_v(K).
$$
Both endpoints lie in $F$ and there are only two possible values. Thus all spectra agree. In fact both relaxed closures agree, by composition and the same two transfers. Taking the union over compatible completions of an unpinned attachment preserves equality.

**One simultaneous exclusion per key.** The following single binary tree forces every exact target placement to have the source key, with no global variable matching assumed.

* Reserve the $x$ unit. Pair $q$ to $(x,q)$ and each marker to its $(x,q,w_i)$. Width and boundary presence identify the leaf categories. Pair arity forces the other unit in each case because the $x$ and then $q$ slots are taken. A marker pair has four versus three successful total inputs for a positive versus negative marker.
* Make the three cyclic spoke pairs of Section 2 within each group. Marker and boundary units are exhausted. Exact internal counts force the three spoke units in each group once the rows align. Join each triple of pairs. Its support is 7 or 8. Two rows of one group already use five private positions. A further row of a different group adds three more, plus at least one marker. Three distinct groups use nine private positions. Thus each triple maps to just one group. Pair successes recover its digit.
* Join the two groups of an arm. Support 14 forces the same marker, since distinct markers would give 15. Add its marker pair. Support 15 now counts $q$ and forces that same marker again. Join the three arms and add the positive marker triple, with no increase of support. Attach all remaining records singly above. Any binary association within the stated joins works.

Each tree excludes every different key at once, which matters when a different member of the target family can be chosen for each tree. Consequently $C_\#$ and $D_\#$ restricted to these 40 types recover the actual families. Both closures differ although every optimized response agrees.

## 4. Every larger size

For $n\ge41$ take $k=\lfloor(n-2)/39\rfloor$ copies sharing only $x,q$ including just one copy of $(x,q)$. Pin any spare positions positive. Add the positive width-four row on $x$ and the first marker triple, and a positive width-six row on the two marker triples of every consecutive pair. These rows are satisfied in every completion. They order the copies without touching the private groups.

Complete the exclusion tree for each copy through its positive triple. Only the marker triple of the three assembled arms can add no support, so those arms belong to one copy. Join the first component to the unique width-four row containing $x$ without increasing support. Append each next component and then its link, again requiring no growth at the link. By induction the previous prefix edges are used and the only available link internal to the enlarged prefix joins its last vertex to the next copy. Thus the whole order is forced. Reserve $x$ and the single $q$ pair as before and append all spare records above. The same argument identifies ordered keys under signed isomorphisms.

The $2^k$ choices of $F,G$ therefore have $2^k$ different closures of each exact kind in one response class. Change extras one copy at a time for the response argument. For each sign a choice with $j$ copies of $G$ gives $23^{k-j}27^j$ keys and $32^{k-j}48^j$ models. The type union, common intersection and total incidences are $27^k,23^k,50^k$, respectively. For labelled models they are $48^k,32^k,80^k$. Two originals with $s$ common $G$ choices share $23^{k-s}27^s$ keys and $32^{k-s}48^s$ models. Two keys in the union requiring $G$ somewhere in their pair in $r$ coordinates coexist on $2^{k-r}$ originals. The [box check](../../experiments/results/cnf-opus-jan01-dawn-review/box.py) verifies both signs, the placement constraints, ordered prefixes through seven copies, 64 ordered original pairs and 531,441 ordered key pairs.

## 5. Scope and review

At every size the [completed-proof partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still uses verdict and optimum. Each proof has one minimum. Its projection to originals covers all CNFs and can overlap exactly when different proofs attain different minima. Tagging an original by verdict and its **entire** nonempty spectrum gives a disjoint cover. Across sizes the model spectra are $\{1\},\{2\},\{1,2\}$. Addition-only RUP has the same list when joins of arity three are allowed, and also $\{2,3\},\{1,2,3\}$ for binary joins. Individual sizes can realize fewer. These claims concern all completed proofs. A node label or a chosen layout is a different observation. The hidden-coordinate argument needs model units and does not settle [refutations with unforced positions](2027-01-01-midnight-review.md#5-why-the-proof-uses-model-units).

**Independent review through aca46406f.** W31-04 reproduced with sign-equivalent placements grouped, including 49 finite successes in 199 comparisons, 294 projection checks and 100 compositions. J01-01 through J01-04 reproduced byte for byte. J01-01 checks 17,900 trees and 20,152 table comparisons with units. Its deleted-unit control has 13,123 dependencies among 35,316 checks. J01-02 reproduces the seven-slot exchange on 10,395 trees per tail. J01-03 reproduces the 28-position families.

J01-04's lemma holds with the exterior convention in Section 1. Its initial finite comparison and J01-05 inherit a placement generator preserving slot supports under one alignment. This already forces equal capacities. The [independent replay](../../experiments/results/cnf-opus-jan01-dawn-review/language.py) matches full rooted tables up to node-specific signed maps on active coordinates. A subtree stores sets of possible target record subsets and completion indices. Joining uses disjoint subsets of the same target. Inclusion-minimal sets suffice since combining choices is monotone and every subtree extends to a whole tree. On the 100 J01-04 comparisons, 30 pass all three tests and 70 fail all three even unrestricted. The 672 J01-05 transfer comparisons agree with the older rule on that sample, and the complete output reproduces with independent score checks. Its one-private example was already [separated at both endpoints](2026-12-31-afternoon-review.md) for singleton leaves and binary joins, replayed here. The nine-record example shows why the sample agreement cannot be generalized.

**Remaining gap.** Does equality of all optimized pinned model spectra force equality of both $C_{\ge},D_{\ge}$? The capacity lemma is exact for a given placement transporting every arity vector. An optimum may use only some of those vectors, change the placement with the vector, or use another grouping entirely. No impossibility for arbitrary schemes with variable data follows.
