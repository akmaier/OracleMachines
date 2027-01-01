# January 1, 2027 · Morning review · One attachment tests every layout

**First unproved implication.** Under fixed caps, visibility, signed core nonunits and boundary sign, does equality of every optimized model spectrum imply equality of the [two one-sided closures](2027-01-01-dawn-review.md#1-one-direction-of-substitution)?

**The narrower lemma proved here.** Under strict visibility, inclusion of the **observed tree profiles** after just one explicitly constructed attachment is equivalent to one-sided transfer. The profiles forget all variable names, record identities and designated exterior slots. A placement may depend on the source masks. No such freedom defeats this test. Under local visibility the corresponding exact criterion uses an interval of exposed arities. One individual tree separates the two criteria. The result isolates the information lost by retaining only the optimum.

## 1. Quantifiers and finite tests

Use [these conventions](2026-12-29-dawn-review.md#1-observation-and-claims). A completed model on $N$ positions contains the model units, merging duplicates. A type quotients signed private renaming fixing $x$. Compare types on the same core with $m$ records and the same value of $x$. Allow $L\ge1$ records per leaf and two through $d\ge2$ children per join. An exposed set contains the node's positions used outside it. Strict visibility also requires any position visible at a parent to be visible in a child. At a node one signed bijection compares the outcome of unit propagation on **all** partial inputs, including conflicts and newly forced exposed literals.

Let $P_t(K)$ be the set of whole tree shapes labelled at every node by exposed arity and table class after attaching a compatible pinned model $K$ sharing only $x$. Count the merged boundary unit once. A profile identifies neither $x$ nor any record, slot or role, and maps at different nodes may differ. The target may reshuffle *all* records. The actual wiring, assignments, pins and roles remain separate data. Put $P_E(K)=\bigcup_{e\in E}P_e(K)$.

At node $v$ of a core tree let $p_v$ count its private positions and $s_v$ those also occurring outside the node. Its possible private exposure sizes are $[s_v,p_v]$. In each test below, **for every binary singleton tree of $t$**, one placement of a member of $E$ must work simultaneously at all nodes. Require the $x$ unit slot and presence of $x$ on each side of every cut to agree. Compare rooted tables fixing $x$ positively wherever present.

* **Strict test.** Equal $p_v$, target $s'_v\le s_v$, and equal full rooted tables. This is precisely $t\leadsto_{\ge}E$ from the dawn review.
* **Local test.** Require $s'_v\le s_v\le p_v\le p'_v$. Match the full source table by a target table exposing $p_v$ private positions including every shared one, plus $x$ when present. The target may have additional internal positions hidden.

**Theorem.** For the specified visibility rule the following are equivalent.

1. The corresponding finite test holds.
2. $P_t(K)\subseteq P_E(K)$ for every compatible pinned attachment.
3. $P_t(K_*)\subseteq P_E(K_*)$ for the single attachment below.
4. For each binary singleton core tree, just its one specified decorated profile on $K_*$ occurs for some member of $E$.

The target member and placement may vary from tree to tree. Within one profile every node uses the same placement. The attachment depends only on $N,m$ and the boundary literal. The number of tested trees need not be small.

## 2. Why each test suffices

Under strict visibility use the [one-way capacity lemma](2027-01-01-dawn-review.md#1-one-direction-of-substitution). The number hidden at each join must be at least the sum hidden by the children. Larger capacities preserve all those inequalities. A model unit forces each internal position. Signed swaps among positions forced on empty input align the hidden sets without affecting the table. On each input propagate these units first, rejecting inconsistent inputs. A consistent input leaves the same residual problem with those forces applied.

Locally, start from the target exposure matching the full source. To expose only $a$ private positions of the source, hide a further $p_v-a$ forced positions on the target. At least $p_v-s'_v$ exposed private positions are internal there. Use the same signed swaps, leaving $x$ fixed, then omit hidden input and output coordinates. This works independently at each node.

Project an arbitrary attached layout onto core slots, contract unary chains and refine tied leaves and multiway joins to binary. Keep the merged unit with the core. Every nonempty old core block occurs in the refinement, perhaps used several times on restoring the tree. Empty core blocks need no change. Extend a rooted table map by identity on attached positions. Propagation on the two parts exchanges forces at $x$ until conflict or stability. No hidden private variable is needed for this exchange. Keep $x$ through combination and then restrict its observation as in the source. This proves 1 implies 2. The next two implications are immediate once the decorated profiles are constructed.

## 3. The attachment and its two readings

Write $\beta$ for the true signed literal on $x$ and $M=N+1$. A short probe is a clause on $\neg\beta$ and $M$ fresh positive variables. A long probe uses $\beta$ and $2M$ fresh positive variables. Use disjoint fresh groups called tags. Take $3m-1$ short and $m$ long probes, so there are $(5m-1)M$ tags. Add the positive clause on $x$ and all tags as an anchor. Pin all tags positive and $x$ to $\beta$. This is $K_*$. All probe widths exceed the core widths and the anchor is wider still.

Decorate a binary singleton core tree as follows.

* At each original leaf join its record first with a short probe and then with a long probe. The resulting block is the first reading of that leaf. At an original join combine the children's second readings to obtain the first reading of the parent.
* Immediately after every first reading, join one more short probe to obtain the second reading. There are $2m-1$ such joins. Above the last second reading append the anchor and all tag units singly.
* Expose all leaves fully. At each second reading hide exactly the private positions internal to the core block. Keep $x$ and all tags present exposed throughout both readings, as required by the anchor. Locally expose everything at the first reading. Strictly hide nothing **new** at any join other than a second reading, retaining all inherited hidden positions. Above the readings expose just the positions used outside the node.

This is a legal singleton binary tree for every cap pair. A match with the same shape has exactly as many leaves as records, so every target leaf is a singleton too. The proof does not prescribe where the target puts any record.

### Recovering the slots

All nonunits must expose their entire support as their corresponding units occur elsewhere. Source unit leaves are exposed, hence target unit leaves are exposed too. Leaf arity identifies the anchor, each probe category, the core nonunits by width and the unit slots.

At the first short probe meeting the source $x$ unit, all $M$ tags and $x$ are visible. The unit shortens the clause to its $M$ tags. A positive tag unit belonging to that probe instead satisfies the clause, giving $2^M$ successful total inputs instead of $2^M-1$. A nonincident unit either increases the arity or must be hidden, in which case there is no visible empty-input force. Hence the $x$ unit is fixed. At the top second reading only $x$ and the tags are exposed, with exactly one empty-input force, on $x$. The anchor makes these positions mandatory in the target. Any tag unit below this reading would contribute a second visible force. Thus all core units are in core slots.

For a core nonunit the arity of its join with the first probe detects whether the row already contains $x$. Its variables all have their units outside this pair. This recovers $x$ presence for every core block and complement.

### Recovering support sizes

At each second reading all shared private positions must fit. Hence $s'_v\le s_v$. Locally the first reading gives $p'_v\ge p_v$ and the target must expose $p_v$ private positions.

Strictly, let $\Delta$ be target minus source **full** support size in the decorated tree through the uppermost second reading. Matching arities imply that it is also the difference of hidden counts. It is zero at leaves. At every ordinary join the source hides just the inherited positions. The target must retain at least its inherited hidden positions, so $\Delta_{\rm parent}\ge\Delta_{\rm left}+\Delta_{\rm right}$. At a second reading $\Delta$ is unchanged because its probe adds exactly $M$ new positions on both sides. At the top it is zero since both placements use the whole support. Induction upwards and then downwards gives zero everywhere. Consequently $p'_v=p_v$.

## 4. Recovering a rooted table from an unnamed one

At a first reading there are at most $N$ visible nontag positions including $x$. An observed signed isomorphism might mix tags with core coordinates. The following cancellation argument is essential.

On target coordinates take the groups of images of source tags and the native target tag groups. Connect coordinates in a common group of either kind. Every group permits arbitrary permutations, signed after conjugating source permutations through the given map. Thus the available automorphisms induce every underlying permutation in each connected component, since edge transpositions generate these permutations. In a component the numbers of image tags and native tags are both multiples of $M$ and differ by at most $N<M$. They are equal. Postcompose by automorphisms to align the two tag unions. This does not require the individual clauses to align.

Leave all tag inputs unset. The probes add no forces because each has at least two fresh positions. Hence the remaining map is an isomorphism of the observed core tables, temporarily including a free $x$ if absent. To identify the signed boundary in that map, fix any consistent partial input on the visible nontags. Among extensions assigning only tags, measure the fewest assigned tags giving some **newly forced tag** without conflict.

| Value of $x$ after core propagation, including the input | Minimum |
|---|---:|
| $\beta$ true | $M-1$ |
| $\neg\beta$ true | $2M-1$ |
| unset | at least $3M-1$, possibly infinite |

In the first two cases only probes shortened by the known value can force a tag. Otherwise one entire group must first be set false to force a boundary value and then all but one position of an opposite group must be false. Forcing a boundary value may make core propagation conflict, which is why the last line is only a lower bound.

The measurement is invariant under the aligned signed bijection. Thus membership of each sign of $x$ in every consistent closure agrees with that of the corresponding sign of its image. If the image is different, transpose those literals respecting signs. Every consistent closure contains both or neither for each sign, so it is fixed by the swap. Each swapped input lies in the same closure, and monotonicity and idempotence in both directions give equality of closures. Conflicts follow by the involution. This gives a rooted isomorphism. If $x$ was absent, discard its temporary free coordinate.

In the local case the first reading now gives the required rooted table. Strictly, both sides at that reading may have inherited hidden private positions. They have the same number, all forced by their own units. To reconstruct the full table, adjoin those forced coordinates with signs aligned, reject contradictory inputs and output any omitted forces. Every consistent assignment of such coordinates gives the same visible closure as leaving them unset. This proves 4 implies 1.

In particular, choosing a placement after seeing the masks gives no further freedom **when every attached profile must be matched under strict visibility**. A simpler special case holds if full tables and full arities are required beforehand. The source vector hiding all internal positions at every node is legal even strictly, so matching just this vector already demands all the one-sided capacity inequalities.

## 5. Where the local allowance matters

Write $uv$ for the positive binary clause on $u,v$. On the private path with edges $ab,ac,bd$ take the following two orders, joining from the left.

* Source: $b,bd,\neg a,ab,ac,d,c$.
* Target: $d,bd,\neg c,ac,ab,b,a$.

The common named unit can be appended above this private tree. At each prefix the rows present are satisfied after unit propagation. Thus the table consists of forced coordinates and free coordinates. Starting at the second slot, the respective intervals and common free counts are

| Prefix | Source | Target | Free |
|---|---|---|---:|
| 2 | [2,2] | [1,2] | 1 |
| 3 | [3,3] | [2,3] | 1 |
| 4 | [2,3] | [2,4] | 1 |
| 5 | [2,4] | [2,4] | 1 |
| 6 | [1,4] | [1,4] | 0 |
| 7 | [0,4] | [0,4] | 0 |

All leaf classes agree. At prefix four the target can hide one extra force and restore it at five under local visibility. The [check](../../experiments/results/cnf-opus-jan01-morning-review/families.py) excludes every one of the $4!3!=144$ width-compatible placements for the strict test by support, shared size or the number forced on empty input. This separates the tests **on one prescribed tree**. In fact another tree blocks the local test as well. Start with $\neg a$, then $ab$, then $ac$. All three positions are forced. On the target only the $\neg c$ unit can start a two-force pair, using $ac$. No second positive row can then force a third position. Thus this example is no all-tree separation.

## 6. Union, overlap and the remaining implication

Fix the common core and sign. For the appropriate test let $C(E)$ consist of all $t$ passing into $E$ and $D(E)$ of all $t$ such that some $s\in E$ passes into $\{t\}$. By the theorem, $P_A(K_*)\subseteq P_B(K_*)$ iff $A\subseteq C(B)$. Equality of those two observed unions is exactly equality of $C$ by transitivity and reflexivity. The condition for $D$ refers to a **single** member transporting all its profiles. One must keep this quantifier separate from testing a union. Each test still transports a minimizing tree, so equality of both closures suffices for equality of all model spectra.

**Exponential distinctions on actual originals.** For every $n=k+1\ge1$ use positive unit $x$ and rows
$$
 (x\lor\neg a_1\lor\cdots\lor\neg a_{i-1}\lor a_i),\qquad 1\le i\le k.
$$
Each $a_i$ can be free or pinned either way. All $2^k$ assignments of the private variables occur. For any one completion pair each row with its last unit, keeping $x$ separate. Width fixes each row. A nonincident private unit is still used outside this pair, so even the local test forces an incident one. Induction by width forces exactly the last unit. On the full pair of width $r$, successful total inputs number $2^{r-1}$ versus $2^{r-1}-1$ according to its sign. This one tree excludes every different assignment simultaneously. Its decorated profile therefore belongs only to that completion among the $2^k$. For $k=0$ the single unit suffices.

The $3^k$ pin patterns have distinct profile unions, with $4^k$ original/model incidences. The intersection of two originals' assignment sets is empty for opposite pins and otherwise has $2^f$ members for $f$ jointly free positions. There are $7^k$ ordered pairs with nonempty intersection, counting the diagonal. Two assignments differing in $h$ positions occur together on exactly $2^{k-h}$ originals. These counts concern shared completions and their distinguishing profiles. Other profiles might also be shared. The [enumeration](../../experiments/results/cnf-opus-jan01-morning-review/families.json) checks through $n=7$. At least $\lceil 2^k/2\rceil$ of these distinguishable completions have the same unattached score. A fixed alphabet alone cannot determine all profiles. The variable core and proof data can carry the distinctions.

For arbitrary originals at every size the [score classification](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still applies. Verdict and minimum give a disjoint cover of completed models and accepted addition-only RUP refutations. Omit the terminal empty proof line and keep an empty premise. The projected classes cover originals and overlap exactly when different minima occur. Verdict and the full attained spectrum give a disjoint cover of originals. Across sizes the possible spectra are $\{1\},\{2\},\{1,2\}$ for models and for refutations when ternary joins are allowed. Binary refutations also allow $\{2,3\},\{1,2,3\}$. Individual sizes may realize fewer. The probe proof uses model units, so it makes no corresponding claim for unforced refutation positions.

**Remaining gap.** Can the failure of a specified profile inclusion be detected after *all* layouts except their minimum cost have been discarded? For the least endpoint the issue is whether different $C$ can give the same least score for every pinned attachment. For the greatest it is the corresponding question about $D$. For local visibility the original one-sided relation may also be stricter than the interval test over all trees. None of the counts implies impossibility for arbitrary schemes carrying variable data.

## 7. Independent checks and review

The [probe replay](../../experiments/results/cnf-opus-jan01-morning-review/probes.py) checks 128 small blocks, 188,160 tag-input classes under within-group permutations and 72 signed swaps. The unset minimum is attained in these two-variable cases. The [marker check](../../experiments/results/cnf-opus-jan01-morning-review/markers.py) tests 7,568 ordered choices of units in the two core slots, including misplaced tags. Only the intended choice for each of four signed cases survives. The general cancellation and all-tree conclusions use the proofs above.

[J01-06](2027-01-01-J01-06-strict.md) at commit 9a0e48cb1 is verified. The [replay](../../experiments/results/cnf-opus-jan01-morning-review/replay.py) covers all 98 decisions, 54 after reflecting the boundary sign. Each of 36 upper trees was checked on all partial inputs, 55,236 total. For 18 lower certificates the necessary signatures of total successes and empty-input force counts give no root state across 18,414 nonempty record subsets. Thus the four local separations are independently confirmed, including their high-side lower bounds. No strict separation occurred in the 22 strict pairs. The tested attachments bound that negative finding.

Reproduce from the repository root with Python's module option, for example

~~~sh
for check in markers probes families replay
do
  python3 -B -m experiments.results.cnf-opus-jan01-morning-review.$check
done
~~~

Compare each output with the corresponding [saved JSON](../../experiments/results/cnf-opus-jan01-morning-review/).
