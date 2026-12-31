# December 31, 2026 · Dawn review · Shared private positions

**First implication.** Fix the signed nonunits and the named boundary. If all model attachments give the same responses, must both originals have the same minimal and maximal completed types for the [midnight order](2026-12-31-midnight-review.md#5-what-can-be-substituted-and-what-remains)? **No.** Even on nine positions every type can be extremal in that order while an extra type is undetectable. For one ternary clause and the smallest caps the converse **does** hold. A new strict test settles the missing boundary sign.

## 1. Lowering a count shared by several clauses

Follow the [observation convention](2026-12-31-midnight-review.md#1-observation). Merge duplicate records after adding all model units. A completed type forgets the distinction between original and added units and allows signed private renaming fixing $x$. Preserve the actual original, the mark, and the role of each record separately. Fix either local or strict visibility, any leaf cap $L\ge1$ and join cap $D\ge2$. Every node exposes all positions with exterior uses, optionally more of its support. Strict visibility also requires each exposed parent position to be exposed in a child. We compare unit propagation tables under a signed bijection per node, uniform across its partial inputs. Write $b$ for the least possible maximum number of distinct classes at a single arity in a tree. For models $b\in\{1,2\}$ by the unit-first construction.

**Lemma.** Let $P$ consist of private positions occurring together in exactly the same $t\ge1$ nonunits and nowhere else except their own units. Each position has constant sign across those occurrences. Orient them positive. If $c$ of their units are positive and
$$
                         \min(c,t)\le d\le c ,
$$
then against any fixed compatible completed context sharing only $x$, **every** tree profile at $c$ occurs at $d$ with the other units fixed. In particular $b_d\le b_c$. A profile records shape, exposures up to renaming and the signed table class at each node. A single global map on table entries is not required.

**Proof.** The case $d=c$ needs no change. Fix an arbitrary old tree with all masks. From each of the $t$ clause leaves go up to the first block containing a positive unit in $P$, including the leaf itself. Keep one such unit at each meeting. There are at most $t$ distinct choices. Supplement them to $d$ and reverse all remaining positive units in $P$. The clauses still hold. Any prescribed set of $d$ positives is reached up to permutation inside $P$.

Consider a node containing a reversed unit. Every affected clause **inside that node** has already reached its first meeting there or below it. A retained true unit inside satisfies that clause. For both tables, process the retained units first. Contradictory inputs give conflict. Otherwise discard those satisfied clauses, keeping the coordinate set. Only the units themselves can still mention $P$. Flip the reversed units present inside, including hidden ones in the internal calculation. On the interface this induces a signed bijection on just the exposed members of that set. It carries conflict and every newly forced literal correctly on every partial input. Nodes with no reversed unit inside need no change. Supports, shared positions and parent-child exposure inclusions are unchanged throughout. The transported tree has the same score. Taking an optimal old tree gives the asserted direction. The choices can depend on the old tree. Repeat for disjoint groups, even if they share clauses. This proves the claim over all groupings. $\square$

**Which survivors are needed?** The sets of positive units present at first meetings are laminar, since they are projections of subtrees onto the same unit leaves. Their distinct inclusion-minimal nonempty members are disjoint. Hitting each once is optimal *for hitting these meetings*. This improves the sufficient count for that tree. It says nothing about necessity for semantic table equality.

* The bound $t$ is sharp for preserving a prescribed layout of unit slots. Take $t$ positive units on $P$ and $t$ clauses $x_i\vee\bigvee P$, each paired with a different unit of $P$ in disjoint binary joins. Keep all $x_i$ units outside these joins and expose the entire support there. Lowering the positive count changes at least one such table. For each changed join the number of conflicting partial inputs goes from $3^t$ to $3^t+2$. Assigning the paired position false or leaving it open under its new negative unit and setting every other position false gives the extra two. This obstruction does not quantify over rearrangements.
* Necessity without a layout hypothesis in [R31-06](2026-12-31-R31-06-shared.md) goes too far. With all positions exposed, take $(p\vee a\vee b),(a\vee b),(p)$ and put true $a,b$ units outside. Reversing $p$ works by flipping its interface, even though no other inside unit satisfies the first clause. The shorter clause already implies every propagation of the longer clause, possibly by reaching conflict sooner. The lemma also allows choosing *which* unit survives. A preselected unit may be its clause's only first meeting.

## 2. A collision of the old extremal descriptions

Let $P,Q$ be disjoint groups of four private positions each. For $H=P,Q$ use both clauses
$$
             x\vee\bigvee H,\qquad \neg x\vee\bigvee H .
$$
Each group has two occurrences. Leave $x$ free. In group order let $+$ and $-$ denote premise units and $*$ an unpinned position.

| Original | $P$ | $Q$ | Sorted counts at either sign |
|---|---|---|---|
| $F$ | `++**` | `+++-` | $23,33,34$ |
| $G$ | `++-*` | `+++*` | $23,24,33,34$ |

Each has four labelled models per sign. The sorted pair is a complete invariant. The two supports can be exchanged, within-group permutations are arbitrary and signed renaming preserves the number of literals agreeing with the supplied units on each support. Every private position occurs twice. Thus the midnight rule on positions occurring in only one nonunit makes **no** strict comparison here. Both old extremal sets equal the entire fibre, so both differ.

For any pinned compatible completion $K$ the lemma gives
$$
 b_{23}(K)\le b_{24}(K)\le b_{34}(K), \qquad
 b_{23}(K)\le b_{33}(K)\le b_{34}(K).
$$
Both originals contain both endpoints. Equal endpoint values force a constant column. Unequal endpoint values already exhaust the two possible model scores. Hence the response sets coincide. An incompatible sign contributes nothing. Taking unions over context completions proves equality under every original attachment, including flips of the shared position. In fact the **union of attainable tree profiles** also agrees, since every profile transports down to the common $23$. This stronger union statement alone would not prove equality of the sets of minima.

## 3. Coverage and overlap at each size

For every $n\ge9$ put $r=\lfloor n/9\rfloor$ copies on distinct hubs starting at $h_1=x$. Join consecutive hubs by positive binary clauses and continue the path with $n-9r$ new positions. Pin every path position except $x$ positive. These clauses hold at either sign of $x$. The binary path with its named end fixes each hub in order. With no binary edge there is only one hub. A tail endpoint with one nonunit occurrence supplies no strict lowering, as it is alone in that edge among positions with only one occurrence. All groups remain private and the incidence graph is connected.

At **each** sign the $2^r$ choices of original have distinct old extremal sets. Each original has $4^r$ labelled assignments. Its type set is the Cartesian product of the displayed factors, of size $3^{r-k}4^k$ for $k$ choices of $G$. The union has $4^r$ types, the common intersection $3^r$ and the total incidence count $7^r$. Two fibres intersect in $3^{r-j}4^j$ types where $j$ counts the coordinates choosing $G$ in both. Opposite signs are disjoint as completed types. All originals in this construction belong to **one** response class, by transport to the common lower and upper vectors. The formulas give the union and the overlap independently. They do not enumerate all originals of a size.

At every finite size, including smaller sizes, [the count partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still applies. Each completed proof has exactly one verdict and one minimum. The model range is 1–2 and the addition-only RUP range is 1–3 for binary joins or 1–2 for larger join caps. These are uniform bounds, with no assertion that every value occurs at each size. On original CNFs, projecting by existence covers all inputs by model existence and refutation completeness. Opposite verdicts cannot overlap. Two same-verdict count projections overlap exactly on originals attaining both. Pairing the verdict with the **set** of attained counts gives a disjoint exhaustive partition. Choosing one proof can discard other counts.

## 4. A complete small positive case

For singleton leaves and binary joins fix just $(x\vee a\vee b)$ and any consistent optional pins on the three positions. Orient any fixed signed version this way and translate the boundary sign. At fixed sign the possible counts of true private literals form an interval from the pinned positives to that count plus the free positions. Remove zero when $x$ is false. A boundary pin can disable a sign. The following tests include the boundary unit. All displayed fresh positions have positive units.

| Sign | Extra nonunits | Visibility | $c=0$ | $c=1$ | $c=2$ |
|---|---|---|---:|---:|---:|
| $-$ | none | both | inadmissible | 1 | 2 |
| $+$ | none | both | 1 | 2 | 2 |
| $+$ | $\neg x\vee z$ | local | 1 | 1 | 2 |
| $+$ | $\neg v\vee w,\ \neg x\vee u\vee v$ | strict | 1 | 1 | 2 |

At the negative sign the one test determines the subset. At the positive sign the first cut detects membership of zero and the second detects membership of two. A nonempty interval containing neither is $\{1\}$. With a single endpoint present the other test values detect the inclusion of one. Both endpoints force the full interval. Empty responses detect absence. Thus equality on **all** attachments is equivalent to equality of the two interval fibres, separately for either visibility rule. Sufficiency follows by signed isomorphism of equal types after completion. For the 27 pin choices there are 26 satisfiable originals and 56 labelled proofs, five signed types and 52 original/type incidences. The 14 distinct nonempty pairs have 55 unordered overlapping pairs out of 91. The remaining pin choice has no model.

[Tree certificates](../../experiments/results/cnf-opus-dec31-dawn-review/columns.py) give all upper witnesses using an empty root exposure. For exclusions the [signature check](../../experiments/results/cnf-opus-dec29-morning-review/contexts.py) enumerates all binary splits and legal masks. The number of satisfying total exposed inputs and the number of exposed forces from empty input must agree at equal arity for score one. Each hidden position has its unit inside, so these two invariants are computable on the whole block. A total exposed input leaves every position fixed. The necessary test has no root state in any excluded cell. The upper bound two then gives equality. A surviving state alone would be inconclusive.

## 5. Completed refutations

Adding premises preserves a supplied addition-only RUP script, since any conflict under the negated next line persists. Keep premise and derived roles, order and the terminal empty line separately even when the record set merges duplicates. An empty premise is a record. The terminal empty line is the final check.

Here is a restricted two-way substitution. Take an outside premise set $H$ and add the clauses of Section 2 with **all eight group units specified as premises**, at least two true per group. For every fixed script using only outside variables, it passes exactly when it passes on $H$ alone. At each line all temporary assumptions and earlier lines are outside the groups. Propagating the private units first satisfies all four extra clauses without forcing any outside variable. The remaining check is exactly the one on $H$. This also works after any outside premise attachment. For each accepted script the same first-meeting proof transports its record trees when the counts decrease within the range. If a line may use private positions, even repeating a positive unit can cease to be RUP after reversal. The [control](../../experiments/results/cnf-opus-dec31-dawn-review/refutations.py) uses the four signed binary clauses on two outside positions, which have no initial unit conflict. No unrestricted equivalence of refutation spectra follows.

## 6. Review record and remaining implication

* [R31-01](2026-12-31-R31-01-transport.md) and [R31-02](2026-12-31-R31-02-families.md) confirm the single-clause proof and products. [R31-03](2026-12-31-R31-03-counts.md) has the correct two comparisons. Its displayed last exposure of $x$ after hiding it is illegal strictly. The empty root fixes it. N29-14/18 concern widths at most two. The ternary case is separate. Section 4 supplies the missing strict column and corrects the claim about intervals.
* [R31-04](2026-12-31-R31-04-extrema.md) verified independently by the eight monotone binary cuts on the six pairs of positive counts. The 21 realizable fibres give 20 abstract classes. All four sampled actual columns are constant, verified by 24 explicit trees. [R31-05](2026-12-31-R31-05-small.md) gives a minimum of six private positions only for its disjoint supports of size at least two and its order certificate. Zero stays incomparable with positive counts in that order. The unrestricted minimum at the smallest caps remains between two and six.
* [R31-06](2026-12-31-R31-06-shared.md) supplies the sufficient idea, corrected in Section 1. [P30-26](2026-12-31-P30-26-residual.md) reproduces 144 of 588 local shapes. Selector positions recur elsewhere, so the single-clause transport does not establish a Gray comparison. A table need not identify individual residual clauses, as the redundant row shows.
* [R31-07](2026-12-31-R31-07-refutations.md) correctly preserves the script under premise extension. Its 33 contexts are restricted to one or two rows. Its 27 versus 134 split tests one versus greater than one on sampled scripts. Our independent verifier checked 161 originals against all 512 subsets of normalized clauses on $x,z$ including the empty clause, and 1,476 script and pin combinations for the restricted substitution.
* Seven submitted outputs (P30-26 and R31-01/02/03/05/06/07) reproduced twice byte for byte. R31-04 was checked directly above. Run the following from the root and compare stdout to the [three saved JSON files](../../experiments/results/cnf-opus-dec31-dawn-review/). The shared-column check covers 588,584 partial inputs on 6,248 interfaces, 165 meeting pairs and every size from 9 to 44. The proofs supply the uniform quantifiers.

~~~sh
python3 -B -m experiments.results.cnf-opus-dec31-dawn-review.columns
python3 -B -m experiments.results.cnf-opus-dec31-dawn-review.shared
python3 -B -m experiments.results.cnf-opus-dec31-dawn-review.refutations
~~~

**Remaining implication.** Enlarge the midnight order by all the shared-column steps of Section 1 and signed private isomorphisms. Keeping minima and maxima of each fibre in the new order is sufficient by the two-value argument. Does equality of responses under all actual attachments force equal new extrema? Distinguish mergers of individual completed types from mergers appearing only in sets. The variable signed structure, wiring, multiplicities and lists of retained types remain data. This refutes one necessity claim. It gives no universal impossibility result for schemes allowing arbitrary groupings and variable parameters.
