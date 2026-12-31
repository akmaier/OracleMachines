# January 1, 2027 · Midnight review · When a common variable alignment is too strong

**First implication.** Keep the signed nonunits, a named boundary $x$, the caps and visibility fixed. Does equality of the spectra of completed models under every compatible pinned attachment force equality of both [profile closures](2026-12-31-evening-review.md#3-a-finite-test-for-the-enlarged-transfer) $C_*,D_*$?

**No.** Two originals on 28 variables have 23 and 27 completed types per sign. Both closures differ. Their responses agree under every such attachment for all $L\ge1,d\ge2$ under both visibility conventions. The key distinction is between preserving the variables in every slot under one common permutation and preserving the **numbers** of variables on the two sides of each tree cut. The latter suffices here. A separate pair of accepted refutations shows exactly where the argument uses the model hypothesis.

## 1. What a model tree needs from its masks

Use the [record conventions](2026-12-29-dawn-review.md#1-observation-and-claims). For a supplied model add its units, merging duplicates. A type is a completed set up to signed private renaming fixing $x$. Keep original pins, roles and the actual assignment separately. Attachments share only $x$ and must agree on its value. A table reports conflict or newly forced exposed literals under unit propagation on each partial input. One signed bijection of exposed positions works on every input at a node. Nodes may use different maps. A tree costs the maximum number of distinct table classes at any arity. Its optimum $b$ over groupings and masks is 1 or 2 for a model, by joining the units first.

**Lemma (mask counts).** For two placements on the same tree suppose at every node

1. the full tables are signed-isomorphic, and
2. the number of variables internal to that node is the same.

An internal variable occurs inside and nowhere outside. Then the second placement can match any legal first exposure by arity and table class at every node, also under strict visibility.

**Proof.** Write $V_v$ for the support of the node, $W_v$ for the support of its complement, $N$ for the total number of positions occurring, and $h_v$ for the number hidden. The number internal is $N-|W_v|$. A list of hidden counts is feasible locally exactly when
$$
 0\le h_v\le N-|W_v|.
$$
Under strict visibility add at every join the inequality
$$
 h_v\ \ge\ \sum_{u\text{ child of }v} h_u.
$$
Indeed, a hidden child position is internal there, so it occurs in no sibling. Strict visibility prevents it from reappearing at the parent. Conversely construct the masks upwards by keeping all child-hidden positions hidden and adding any remaining quota from the internal positions. This works also at tied leaves. Equal full tables give equal $|V_v|$, hence equal exposed arities.

Every internal position has its own model unit inside. More generally, coordinates forced on empty input are interchangeable up to signed transpositions matching their forced values. Propagate those values first. Conflicting inputs fail and all consistent inputs then have the same residual problem regardless of which forced values were given. Thus postcompose a full table map with such exchanges to take its image of the source hidden set to the chosen target hidden set. Leave the hidden inputs unset and drop hidden outputs. This gives one map on all partial inputs of the exposed table. $\square$

**A finite sufficient relation.** Write $t\leadsto E$ when for every binary tree with single core records at the leaves, one placement of some member of $E$ on those leaves satisfies the two conditions above and preserves the presence of $x$ on each side of each cut. Require the full maps to fix $x$ with its sign wherever present, and keep the merged boundary unit in its slot. All records of the target completion must occur exactly once. Allow a different placement for a different tree. The criterion is finite for a fixed finite core. It composes by using the intermediate placement as the next source.

For any attached tree, project to the core, contract unary chains and refine tied leaves and larger joins to binary trees. Every old nonempty core subset at a node persists. For an empty core subset nothing changes. The counts for a union with exterior slots follow by adding support sizes and subtracting one precisely when both supports include $x$, separately on either side of the cut. For the full table extend the rooted core map by the identity. Propagation on the union alternates the two closures exchanging forces at $x$ until conflict or stability. All propagated values are necessary and the stable result is closed under all rows. Apply the lemma. Thus $t\leadsto E$ implies
$$
 b_t(K)\ge\min_{e\in E} b_e(K)
$$
for every compatible pinned completion $K$. It also transports every attainable tree of arities and table classes. The older $\Rightarrow$ relation implies $\leadsto$ by its [finite test](2026-12-31-evening-review.md#3-a-finite-test-for-the-enlarged-transfer). The converse fails below.

## 2. Three rows and four private units

Take four private positions $h,a,b,c$. For each spoke $i\in\{a,b,c\}$ form a row $R_i$ containing $h$ and the other two spokes, all positive. Append the same arbitrary disjunction on outside variables to every row. No other nonunit contains any of the four private positions. Start with all four units positive (high). The target has $h$ and two spokes positive, one spoke negative (low). Spoke symmetry identifies the three choices. Both are models locally for any values on the tail.

**Lemma (exchange).** High transfers to the single low type by $\leadsto$ in every surrounding core. When the four positions must align by their incidences, the high-to-low transfer by $\Rightarrow$ fails.

**Proof.** Work in the projection to the seven slots, refined to a binary tree. Every original node still has the same subset of these slots. A row blocks reversal of spoke $i$ in place if some node contains the row and its incident $i$ unit but no other positive private unit of the row. Each row blocks at most one spoke by nesting. If a spoke is unblocked, reverse it. Wherever its unit and an affected row occur together a retained true unit already satisfies the row. Propagate that retained unit first, then flip the changed unit's sign at nodes containing it.

Otherwise each row blocks a different spoke. Let $R_{j(i)}$ block $i$. The permutation $j$ has no fixed point and is therefore a three-cycle. A node containing a row and **any** of its incident private units must contain its blocked unit, by nesting with a blocking witness.

Exclude two sets of spokes.

* Exclude $i$ if some rooted subtree has just $R_i,R_{j(i)}$ among the rows. At most one pair can occur, since two different pairs overlap without nesting and the three-cycle uses each pair once.
* Exclude $i$ if one side of an edge cut contains the $h$ unit and just $R_i$ among the rows. At most one such index exists. Two different such cuts would cross, with $h$, the two isolated rows and the third row in the four intersections.

Pick a remaining $i$. **No side of any cut with just $R_i$ contains exactly one of the $h,i$ units.** The $h$ case was excluded. For the $i$ case the side must be a rooted subtree, since otherwise its complement would contain $h$ and $R_{j(i)}$ without their required $i$ unit. A blocking witness for $R_{j(i)}$ must then contain this subtree. Write $k$ for the third spoke. The witness lacks $h,k$ units. It also lacks the $j(i)$ unit, since $R_i$ would then require its blocked unit $k$. The third row $R_k$ cannot be present alongside $i$ without its blocked unit $j(i)$. Hence the witness contains exactly the excluded pair, a contradiction.

Put the positive $h$ unit into the old $i$ slot and the negative $i$ unit into the old $h$ slot. On a side with no rows this preserves support size. With at least two rows all four positions occur. With one row only $R_i$ can distinguish presence of these units in the support count, and the cut property handles it. Thus **both** side counts are preserved at every node, including in the full tree with other records.

Check the full tables. With neither unit, nothing changes. With both, $h$ satisfies all rows present. With only $h$ originally, every present row has its blocked spoke present and this is not $i$. With only $i$ originally, all incident rows are satisfied. If $R_i$ were present and unprotected, the only private unit there would be $i$. A single row is ruled out by the cut property. Any additional row must block $i$, forcing precisely the excluded pair. So in both one-unit cases every present row is satisfied on both sides by the private units. Process them first and match the forced positions by their values, pairing the remaining free private positions arbitrarily. All outside coordinates, including the tail, are fixed. The same maps work for every partial input. The mask lemma finishes the transport.

For the obstruction, pair the three spoke units cyclically with three distinct incident rows as separate subtrees. Use full exposures there. Under one global support alignment the centre has three row occurrences and each spoke two. Whichever spoke turns negative, its paired row of width $r$ now has $2^{r-1}-1$ successful total inputs in that subtree instead of $2^{r-1}$. No signed table map can repair the count. $\square$

[Exhaustive replay](../../experiments/results/cnf-opus-jan01-midnight-review/triangle.py) checks all 10,395 unordered rooted binary trees on the seven slots. On 102 trees none of the three direct reversals passes the retained-unit test. The cut argument always supplies a swap there. For each of three tail lengths the checker verifies 636 admissible block maps including the empty block, with 488,988 partial inputs in total. The all-tails claim rests on the argument above.

## 3. Complete original fibres

Use three arms. Each arm has a marker $w$ and two disjoint copies of the four private positions in Section 2. Append $w$ to all three rows of the first group and $w\vee x$ to all three rows of the second. Require exactly one marker true by the positive marker triple and three negative pairs. There are 28 positions including $x$ and 22 nonunits.

In every group pin its centre and two chosen spokes positive. In physical arm 1 also pin the remaining spoke of the first group positive. In arm 2 pin the remaining spoke of the second group negative. This is $G$. Add $\neg w_3$ to obtain $F$. Leave $x$ free.

**Keys.** An arm state counts the positive spokes in its two groups, each 2 or 3. Record the marked state and the unordered pair of blank states. These are exact signed types over this box. The binary triangle fixes markers and their signs. Width four versus five distinguishes the groups, and the marker in each row locates the arm. Incidence distinguishes the centre from the three spokes. All group occurrences are positive. Conversely arm permutations and independent spoke permutations realize each equality. This argument also fixes the possible unsigned alignments apart from the sign of the selected units and the marker choice.

For each sign the four unpinned spoke bits give 32 models of $F$ and 48 of $G$. In the 40-key box, $G$ requires two distinct representatives, one with first count 3, another with second count 2. In $F$ the marked arm must be able to take one of these roles. If eligible, it can replace that role's holder when starting in arm 3. The [counts](../../experiments/results/cnf-opus-jan01-midnight-review/arms.json) give 23 and 27 keys. The extras have marked state 23 and blank pairs
$$
 \{22,32\},\quad\{22,33\},\quad\{32,32\},\quad\{32,33\}.
$$
Here 23 abbreviates $(2,3)$. For clarity the pairs require both roles in distinct blanks. In particular **22 and 33** can serve them in reverse order.

**Cross-check.** Subtract one from every digit and the four pairs agree with the [evening data](../../experiments/results/cnf-opus-dec31-evening-review/units.json). The December 31 evening prose and draft had transcribed $\{11,22\}$ as $\{21,12\}$. In the older notation a blank 12 can serve neither role. The displayed pair has been corrected in both places. The underlying data, counts and argument are unchanged.

**Endpoints.** For each extra $t$, use the same blanks and marked states 33 and 22 to obtain $u,v$ in $F$. The first and second groups respectively give
$$
 u\leadsto\{t\},\qquad t\leadsto\{v\},
 \qquad b_u(K)\ge b_t(K)\ge b_v(K).
$$
Align arm representatives before applying the lemma. The unit pins define which types occur and merge into the completion. Each transported tree uses a placement of a genuine target type. Only two values are possible, so no extra score occurs in $G$. Each tree of arities and table classes from an extra is also attained in $F$ through $v$. The opposite inclusions follow from inclusion of completed families. This proves equality for every compatible pinned model attachment and for arbitrary unions over compatible completions. A sign mismatch contributes the empty set.

**Both older closures differ.** Recall $C_*(E)=\{t:t\Rightarrow E\}$ and $D_*(E)=\{t:\exists e\in E,\ e\Rightarrow\{t\}\}$. Build one binary tree with the spoke-row pairs of Section 2 simultaneously in all six groups. Also pair each marker unit with a distinct incident negative edge in a cycle. These subtrees use disjoint slots. Give them full exposures and join all remaining slots above them. This is legal under both rules. True and false markers give one and two successful total inputs respectively. In a group the three counts are either all $2^{r-1}$ or one is smaller by one. Thus any global support alignment preserving this tree preserves the marked key and both blank states up to permutation. This excludes every different key in the box at once. The restrictions of both older closures to the box recover the families themselves. Each extra is missing from both closures of $F$.

## 4. Every size, union and overlap

For $n\ge28$ take $k=\lfloor n/28\rfloor$ copies and link the hubs by positive binary clauses along a path from named $x$. Pin the later hubs and isolated tail positions true. The path is distinguished from the marker triangles and fixes the copies in order. The width-five rows locate their arms. The simultaneous obstruction still applies. The exchanges operate within individual groups and fix all external positions. This gives $2^k$ different $C_*$ and $2^k$ different $D_*$ with one response for every such $n$.

* On completed records each model has exactly one key. An original choosing $j$ copies of $G$ has $32^{k-j}48^j$ models and $23^{k-j}27^j$ keys per sign.
* Over originals the key union, common intersection and total incidence counts are $27^k,23^k,50^k$. For labelled models they are $48^k,32^k,80^k$. Two originals with $s$ common $G$ positions share $27^s23^{k-s}$ keys. For two keys jointly requiring $G$ in $r$ positions, their projections intersect on $2^{k-r}$ originals. The [product check](../../experiments/results/cnf-opus-jan01-midnight-review/arms.py) covers all 64 ordered three-copy original pairs and 531,441 ordered two-copy key pairs.
* At every finite size the [general count partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still applies. Tag individual proofs by verdict and minimum. Their projections intersect exactly where both minima occur. Tagging an original by verdict and its entire spectrum gives a disjoint cover. Across sizes model spectra and addition-only RUP spectra with joins allowing three children are $\{1\},\{2\},\{1,2\}$. Binary RUP also admits $\{2,3\},\{1,2,3\}$. A particular size may realize fewer.

## 5. Why the proof uses model units

Consider the single original with premises
$$
 (a,b), (a,c), (b,c), (d), (b), (c),\quad
 (\pm z,\pm y)\ \text{in all four sign combinations}.
$$
Commas denote disjunction. Compare scripts adding $(a,d)$ or $(b,d)$, then $(z)$, then the empty line. The first addition follows by $d$. Assuming $\neg z$ forces both signs of $y$, and adding $z$ finally forces the contradiction. The bare empty line fails the initial RUP check. Preserve all premises and the order and roles of the additions. The final empty line is outside the tree.

Join $(a,b)$ to the differing addition and join $(a,c)$ to $(b,c)$. Combine these two pairs at node $B$, then join $(d)$, $(b)$, $(c)$ successively. Join the four signed pairs and the derived unit separately and combine at the root. Both sides of every cut have the same support sizes. Full tables agree at every node. Through $B$ one can exchange $a,b$ where the addition occurs. From the join with $(d)$ upwards the addition is already satisfied. The [replay](../../experiments/results/cnf-opus-jan01-midnight-review/hidden.py) checks 23 full tables on 1,227 pairs of partial inputs.

At $B$ the exterior shares exactly $b,c,d$. The only legal mask of size three hides $a$. It extends strictly by exposing all positions below and keeping $a$ hidden above. The first block leaves just $(b,c)$ visible on total inputs to this mask. The second requires both $(b,c)$ and $(b,d)$. The success counts are **six versus five**. The full map moves an unforced hidden coordinate to a shared one. This refutes the mask-count step for the given placement on actual accepted scripts. It says nothing about alternative trees or equality of the two optimized values.

## 6. Review and remaining gap

[U31-07](2026-12-31-U31-07-width4.md) has 14 compatible columns. The [independent replay](../../experiments/results/cnf-opus-jan01-midnight-review/strict.json) checked all 49 entries, including 23 strict witnesses on 28,235 partial inputs after dropping optional root exposures, and 26 all-grouping exclusions on 10,726 subsets. Only the lowest cut occurs per sign. [U31-08](2026-12-31-U31-08-three.md) reproduced the abstract ternary comparison on 1,486 cases. Its relative closed-set tests concern scores satisfying the collective inequalities. The submitted work leaves actual scripts open.

[W31-01](2026-12-31-W31-01-trade.md), [W31-02](2026-12-31-W31-02-arms.md) and [W31-03](2026-12-31-W31-03-packets.md) agree with the December 31 evening proof. The first replay identifies globally sign-equivalent placements before expanding the killed sets back to their original indices. All 72 cases and the saved output agree. The second independently confirms the 384 signed automorphisms. The third checks necessity through 13 sampled three-position blocks as well as the full two-position test. Its general conclusion uses the packet argument.

Run from the root, comparing the first four outputs to the adjacent JSON. The fifth checks the saved W31-01 output in a temporary directory.

~~~sh
python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.triangle
python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.arms
python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.hidden
python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.strict
python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.trade
~~~

**Remaining implication.** Define $C_\# ,D_\#$ by replacing $\Rightarrow$ with $\leadsto$ in the two definitions. Their equality suffices for identical model spectra by the [binary endpoint argument](2026-12-31-noon-review.md#1-what-the-matching-criterion-determines). Do all actual responses force equality of these two coarser closures? A cut count or a prescribed tree may still be invisible after optimization. The finite criterion concerns supplied completions. Incidence, coordinates, masks, record roles, history and the tree-dependent placement remain variable data. No conclusion excludes every finite scheme with variable parameters.
