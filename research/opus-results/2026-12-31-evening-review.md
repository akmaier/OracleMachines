# December 31, 2026 · Evening review · A private unit can move to another slot

**Implication under test.** Fix the signed nonunits, a named boundary $x$, caps and visibility. If two original CNFs give the same sets of minimum model scores against every compatible pinned model attachment, separately by boundary sign, must their [single-type downward closures](2026-12-31-noon-review.md#1-what-the-matching-criterion-determines) $D$ agree?

**No.** On 22 variables, two originals have 23 and 27 completed types per sign. Both $D$ and the collective closure $C$ differ. Even their unions of attainable tree profiles agree. All nonunits have different supports. The [afternoon clause exchange](2026-12-31-afternoon-review.md) alone cannot explain this example. Section 3 gives an exact finite test for the enlarged promise of keeping each slot's variable set under a common alignment.

## 1. One target on every tree

Use the [record conventions](2026-12-29-dawn-review.md#1-observation-and-claims). Complete a supplied model with its units, merging duplicates. A type is a completed record set up to signed private renaming fixing $x$. Keep original pins and the actual assignment separately. Attachments share only $x$, with the same sign. The minimum $b$ over groupings and exposures counts the largest number of distinct propagation tables at any one arity. Tables return conflict or newly forced exposed literals on each partial input. One signed bijection must work on **all** inputs of a node. Different nodes may use different maps. Every model scores 1 or 2 by joining its units first.

Write $t\to S$ for the [fixed-slot transfer](2026-12-31-morning-review.md#1-exact-criterion-for-preserving-every-layout) that fixes signed nonunits after alignment and allows private units to change signs. Write $t\Rightarrow S$ for the following relaxation. For every pinned attachment and legal layout of $t$, some placement of a member of $S$ preserves

* the entire tree and the **unsigned support of every record slot**, under a single unsigned bijection of private positions fixing $x$,
* the exposure masks under that bijection, and the signed table class at each node.

Keep all exterior records in place and count the merged $x$ unit in the core. The signed records must together be a genuine target completion. An aligned slot can have different signs, and the placement may depend on the layout. Call the preserved data a profile. This relation composes by composing alignments and table maps. Both transfers imply $b_t(K)\ge\min_{s\in S} b_s(K)$ for any particular context $K$, by transporting a minimizing tree. Use any leaf cap $L\ge1$, join cap $d\ge2$ and either visibility rule.

**Unit exchange lemma.** Let $a,b,p$ be private to the two nonunits
$$
 A=(a\vee b\vee p\vee R),\qquad B=(a\vee b\vee\neg p\vee S).
$$
The tails are arbitrary outside these positions. Start with all three units positive. The source transfers by $\Rightarrow$ into the one type with one of $a,b$ negative and $p$ still positive. Interchanging $a,b$ identifies the two choices. The fixed-slot transfer fails when these are the only possible reversals.

**Proof.** At the lowest node containing $B$ and at least one of the two common units, name one present unit $a$. If the first node containing $A$ and one of the three units includes $a$ or $p$, reverse $b$ in place. Whenever the $b$ unit occurs with either row, a retained true unit already satisfies that row. Propagate it first. Either both inputs conflict or the row can be ignored, with the original coordinates retained. Flip $b$ at nodes containing its unit and use identity elsewhere.

Otherwise $A$ first meets $b$ alone. Every node containing $A$ and the $p$ unit contains $b$'s unit. A node containing $B$ without the $a$ unit has neither the $b$ unit nor $A$. Indeed if both rows were together before either common unit, their first common-unit meeting would coincide, contradicting the choices.

Put the positive $p$ unit in the old $b$ slot and the negative $b$ unit in the old $p$ slot. Align the target by interchanging $b,p$ globally. This fixes the support of every slot. In aligned coordinates $A$ stays unchanged, $B$ becomes $(a\vee\neg b\vee p\vee S)$ and the units are $a,b,\neg p$.

* With $B$ but no $a$ unit, flip $b,p$. Neither $A$ nor the $b$ unit interferes.
* With $B$ and the $a$ unit, propagate $a$ first. Both rows present are satisfied. Flip $p$ exactly when its unit is present.
* Without $B$, only the $p$ unit can have changed. If present, flip $p$. If $A$ is also present the retained $b$ unit already satisfies it.

All these maps fix the tails and exterior, and restrict to the corresponding masks. Propagating a retained unit first also works when hidden. The proof includes ties within leaves and arbitrary fan-in. In the fixed-slot order the matching $A\mapsto a,B\mapsto b$ protects both eligible units. The mixed $p$ cannot be reversed. $\square$

With more than two common true private positions, the morning matching rule removes one at a time until two remain. The lemma gives the last step to one. The converse fails even **after** minimizing. Take tails $\neg x$ on both rows, pin $x$ positive and attach $(\neg x\vee z)$ with $z$ positive. For $L=1,d=2$, the high type has score 2 and the low type has score 1 under both rules. The [certificate](../../experiments/results/cnf-opus-dec31-evening-review/units.json) excludes every local one-table tree on the high side by incompatible necessary signatures over all 255 nonempty subsets, and verifies a strict tree on the low side on 757 partial inputs.

For this fixed core allow each of the three private positions to be pinned either way or free. Six labelled models occur. Swapping the rows by flipping $p$ and permuting $a,b$ leaves exactly the low and high types. The 27 original pin patterns have 3 empty model fibres, 12 low only, 3 high only and 9 with both. Of the 48 original/model incidences 32 are low and 16 high. The projections of the two types overlap on 9 originals, and 240 of the 276 unordered pairs of satisfiable originals share a type. The three empty fibres have both common units negative. No SAT score is assigned to them.

## 2. Two complete families with different closures

Use three arms with private positions $(a_i,b_i,p_i,c_i,d_i,q_i,w_i)$ and one shared $x$. Require exactly one $w_i$ by three negative binary clauses and one positive ternary. Add these four rows per arm, suppressing the index.
$$
 (a,b,p,w),\quad (a,b,-p),\quad (c,d,q,w,x),\quad (c,d,-q,x).
$$
Commas denote disjunction. Pin $a,c,p,q$ positively in each arm, also $b_1$ positively and $d_2$ negatively. This is $G$. Add $\neg w_3$ to obtain $F$. Leave $x$ free.

**Full enumeration.** Per sign of $x$ there are four free bits after choosing the marked arm with $w_i$ true. Hence $F,G$ have 32 and 48 models. Write each arm state as $(\alpha,\gamma)$ counting true common positions in $(a,b)$ and $(c,d)$. Each count is 1 or 2. The type key consists of the marked state and an unordered pair of blank states. Indeed the negative binary triangle fixes the markers and their signs. The width-five row and the width-four row away from $x$ identify the two groups attached to each marker. The second row of each group is forced by incidence. Opposite signs distinguish $p,q$ from the common pairs and the rows fix their orientation. Conversely simultaneous arm permutations and independent swaps within common pairs realize all equal keys.

There are $4\binom{5}{2}=40$ ambient keys. Membership in $G$ requires two distinct arms serving $\alpha=2$ in slot 1 and $\gamma=1$ in slot 2. For $F$ the marked arm must serve one of them. A marked arm satisfying either condition can exchange with its corresponding representative if previously in slot 3. Thus the four extra keys of $G$ have marked state $(1,2)$ and two feasible blanks. In two-digit notation the blank multisets are
$$
 \{11,21\},\quad\{11,22\},\quad\{21,21\},\quad\{21,22\}.
$$
Direct counting gives 23 keys in $F$, 27 in $G$.

**Both endpoints.** For each extra key $t$ keep both blanks. Marking $(2,2)$ gives a type $u$ in $F$, marking $(1,1)$ a type $v$ in $F$. The lemma on the first and then the second group gives
$$
 u\Rightarrow\{t\},\qquad t\Rightarrow\{v\},
 \qquad b_u(K)\ge b_t(K)\ge b_v(K).
$$
The values are binary, so $t$ adds no score. The second transfer covers every profile of $t$ in $F$. The opposite inclusions follow from $F\subset G$ on completions. This proves equality for all pinned model contexts, hence also for unions over compatible completions of an attachment. Incompatible signs contribute nothing.

**Both fixed-slot closures differ.** Recall $C(E)=\{t:t\to E\}$ and $D(E)=\{t:\exists s\in E,\ s\to\{t\}\}$. In each arm match every true common unit to a distinct row of its own group. All such matches coexist. Other private positions are false common units or have mixed signs. The morning criterion now permits only the unchanged placement for this matching. Thus on the 40 keys the restrictions of $C,D$ to this box both recover the actual family. In particular every extra is missing from both closures of $F$. All 16 nonunits have distinct supports, so a permutation of signed nonunits on equal supports alone adds no freedom.

## 3. A finite test for the enlarged transfer

**Theorem.** For a fixed finite core with named $x$ and sign, $t\Rightarrow E$ holds if and only if the following finite test succeeds. For every rooted binary tree with the individual core slots as leaves, find **one** support-preserving placement from $E$ for which the full-support propagation tables at **every** node, including the root, agree up to a signed bijection fixing $x$ with its sign whenever present. The bijection may depend on the node. This criterion is independent of the two caps and the choice of visibility.

**Sufficiency.** In an attached tree delete the exterior slots, contract unary chains and refine tied leaves and larger joins to binary trees. Every nonempty set of core slots that occurred below an old node still occurs at a node. Use the resulting single placement. At an old node extend its core table map by identity on exterior positions. Unit propagation on a union with just $x$ shared is obtained by iterating the two full closures, exchanging the value at $x$ until stable or conflicting. Each step is forced and a stable result is closed under every row. Thus the extended map preserves the full table. Nodes with no core slots are unchanged.

Each hidden coordinate has its model unit inside the node since otherwise that coordinate would be shared with the exterior. It is forced from empty input on both sides. Any two coordinates forced from empty input can exchange under a signed transposition matching their forced values. Indeed propagate the empty-input closure first. An inconsistent input conflicts, and on a consistent input both values are already fixed. All nodes here are satisfiable. Compose the full map with such target transpositions to take the hidden set to the prescribed hidden set. Leave the hidden inputs unset and discard hidden outputs. This gives the needed exposed map, which may now move $x$. All masks stay legal, including the strict parent condition.

**Necessity.** Fix one test tree. Orient $x$ true and let $n$ count the core positions including $x$. At each leaf touching $x$ put a separate packet of $2n$ fresh clones $z$ with both clauses for $z\leftrightarrow x$, and $n$ fresh guards $y$ with $\neg x\vee y$. Expand that leaf by binary joins with its packet records. Keep all the new positive units in a separate sibling tree above the entire expansion, joining at a final empty-mask root. The merged $x$ unit stays in its core slot. This is a compatible pinned attachment. Use full exposures inside both subtrees. This layout is legal even for singleton leaves, binary joins and strict visibility.

Any profile replacement supplies one placement. Look at a node corresponding to an original test node containing $x$. It now has $k\ge1$ packets, $2kn$ clones and $kn$ guards. Its table isomorphism need not initially respect these roles.

1. The clones and $x$ are freely exchangeable in the full table. Any assigned member fixes them all by propagation and conflicting assignments fail. When none is assigned the core and guards can force them only together. Guards also permute freely among themselves.
2. Some clone maps to a clone since $2kn>kn+n-1$. Precompose and postcompose with exchanges to send $x$ to $x$. Its sign must be positive. The singleton true input succeeds and forces at least $3kn$ fresh outputs. The false input conflicts or forces at most $2kn+n-1$ outputs since guards remain free.
3. Align the remaining clone images to the actual clone set while fixing $x$. Each image exchanges with $x$ by a signed transposition obtained by conjugating a source exchange. Each actual clone exchanges with $x$ as well. Two such transpositions through $x$ generate a signed exchange between the two other positions fixing everything else, by conjugation. Exchange each misplaced image with a missing clone. Now some guard image is an actual guard since $kn>n-1$. Use it as the common position for the same argument on guards. All operations here concern symmetries of a node table, without changing the placement.
4. Leave the fresh inputs unset and drop their outputs. The fresh rows then propagate only from $x$ and feed back no new force. The resulting signed map of core tables fixes $x$ positively. Nodes without $x$ had no packet in the first place.

This proves necessity on all nodes at once. The proof gives a finite test for **profile preservation**. It puts no efficiency bound on the enumeration and does not require the test tree to minimize the score. $\square$

The [decoration check](../../experiments/results/cnf-opus-dec31-evening-review/boundary.json) takes all 29 full-support two-position subblocks compatible with the supplied positive marks and the single one-position block. Across 190,350 decorated partial inputs it checks the projection, clone symmetry and orientation. The 29 blocks give six unrooted and nine rooted classes. An invariant of the decorated tables separates all nine, including 12 pairs missed without the root. This check is independent of the proof for arbitrary $n$.

## 4. Exact order on the 40 keys

A type transfers by $\Rightarrow$ into a set of keys exactly when some member weakly decreases both counts in every arm under a marker-preserving arm permutation. Sufficiency follows by composition of the unit exchanges. For necessity use **one** layout against all candidates, with full exposures below the root.

* Pair each marker unit with a distinct incident negative edge around the triangle. A true unit gives one successful total assignment on that pair and a false unit gives two. The marked arm must be respected.
* In each group whose count is 1 make a subtree on both rows and just the negative common unit. These subtrees and the three pairs are slot-disjoint. Join the unused slots above them. In the first group the negative unit leaves five successful total inputs out of eight respecting that unit, since the two exclusions are disjoint by the opposite signs on $p$. In the second group it leaves 13 of 16. In a count-2 target the unit slot could refer to a common position, giving 8 or 16 successes, or to the mixed position, giving 6 or 7, or 14 or 15, respectively. All exceed the source counts.
* Unsigned incidence forces these groups even before using the signs. The triangle identifies the markers, the rows touching each marker identify its groups by width and incidence with $x$, and only the three positions internal to each group have its pair of occurrences. A signed table map preserves the number of successes on total inputs.

Consequently even a collective choice in this box requires an individual weak decrease. There are 387 ordered comparable pairs including identities. Replacing $\to$ by $\Rightarrow$ in $C,D$ gives $C_*,D_*$. Restricted to the box these closures have size 34 each on both originals. The sandwich in Section 2 and transitivity give equality of the respective enlarged closures also outside the box, with sizes there unspecified.

## 5. Union, overlap and the remaining implication

For every $n\ge22$ use $k=\lfloor n/22\rfloor$ copies of Section 2 with distinct hubs, starting at named $x$. Link consecutive hubs by positive binary clauses. Pin all later hubs and the $n-22k$ isolated tail positions true. The binary path from the named root is separate from the marker triangles and fixes the hubs in order. The width-five rows locate their arms. Tails can permute only with tails. Thus the keys multiply, and any fixed-slot change within the product box is still blocked by the simultaneous matching. The fixed path and tail units agree on all keys. For each boundary sign the $2^k$ choices of original have distinct $C$ and distinct $D$, all in one response class. The transfers in each copy extend by identity on the other copies.

* An original with $j$ copies of $G$ has $32^{k-j}48^j$ models and $23^{k-j}27^j$ types. The model union, common intersection and total incidences are $48^k,32^k,80^k$. For types they are $27^k,23^k,50^k$.
* Two originals with $h$ common $G$ positions share $23^{k-h}27^h$ types and $32^{k-h}48^h$ labelled models. Two types in the union jointly requiring $G$ at $r$ coordinates occur together on $2^{k-r}$ originals. All these counts are per sign.

At **every** finite size, use the [general count classification](2026-12-29-dawn-review.md#6-which-partitions-are-complete). A completed proof has one verdict and one minimum. Its local labels may be numerous. The projection of a minimum to originals contains precisely the originals attaining it, so two projections intersect exactly where both occur. Tagging an original by verdict and its **entire spectrum** gives a disjoint cover. Across sizes the spectra for models and for addition-only RUP with joins allowing three children are $\{1\},\{2\},\{1,2\}$. Binary RUP also admits $\{2,3\},\{1,2,3\}$. Individual sizes may realize fewer. Preserve premises, derivation roles and history, including the distinction between an empty premise and the final proof line. Section 3 uses model units essentially. No such transfer for refutations follows here.

**Remaining implication.** Equal $C_*,D_*$ suffice for identical model spectra by the [binary endpoint argument](2026-12-31-noon-review.md#1-what-the-matching-criterion-determines). Do equal actual spectra under all attachments force those enlarged closures to agree? A profile test can single out a tree even when reoptimization never selects it. No universal finite-label impossibility follows. Incidence, placement, masks, boundary, actual assignment, and the per-tree choice of representative all remain variable data.

## 6. Independent checks and Opus review

Run each module twice from the repository root and compare stdout to the adjacent JSON.

~~~sh
python3 -B -m experiments.results.cnf-opus-dec31-evening-review.units
python3 -B -m experiments.results.cnf-opus-dec31-evening-review.boundary
python3 -B -m experiments.results.cnf-opus-dec31-evening-review.replay
~~~

[Unit checks](../../experiments/results/cnf-opus-dec31-evening-review/units.py) cover all 31 nonempty local blocks for each tail pair and all 105 unordered binary trees on the five records. Ten trees per pair require the exchange among the displayed maps. The enumeration checks both signs, all keys, the pin fibres, the one-unit obstructions and all pairs of three-copy originals.

The [independent score replay](../../experiments/results/cnf-opus-dec31-evening-review/replay.json) reproduced [U31-05](2026-12-31-U31-05-greatest.md) and [U31-06](2026-12-31-U31-06-incomparable.md) byte for byte with the afternoon checker. It checked 653 trees on 322,655 inputs and 449 exclusions on 63,367 subsets. The restricted suites really miss some differences. The conjectured one-position inequality in U31-05 fails by the [afternoon certificates](../../experiments/results/cnf-opus-dec31-afternoon-review/binary.json), replayed again here. The two-private comparisons remain bounded observations.
