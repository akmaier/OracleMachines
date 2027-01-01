# January 1, 2027 · Evening review · Dense nested attachments and the number of children

**First unproved implication.** Keep the signed nonunits, caps, visibility rule and boundary sign fixed. Does equality of optimal model spectra against all compatible pinned attachments imply equality of the [two unrestricted profile closures](2027-01-01-noon-review.md#1-what-we-compare)?

**Lemma.** Use singleton leaves and binary joins. A completed core with $p\ge1$ private positions and positive boundary unit $x$ may have arbitrary rows. Attach a chain with $m$ fresh positions, one clause of each width from two to $W=m+1$,
$$
 C_i=(x\lor z_1\lor\cdots\lor z_i),\qquad 1\le i\le m,
$$
and arbitrary model units on the $z_i$. If more than $2p(p+3)$ of these units are positive, **every** core completion scores two, even with local visibility. For strictly positive attachments this covers all sufficiently long chains. With an arbitrary fixed sign on each position throughout the chain, count agreement with that sign instead.

In particular, for the [afternoon family](2027-01-01-afternoon-review.md) the restricted implication fails even after adding all these long dense tests to the sparse ones. Every nonempty family there returns $\{1\}$ on the sparse tests and $\{2\}$ on the long chains above the bound. There are still $3^f$ distinct answers for **each** profile closure. This says nothing yet about arbitrary dense tests.

## 1. Why a high node has limited room

Merge the boundary unit. Keep $x$ fixed when attaching, and keep the original pins and roles as data. Each grouping has a table at each node returning conflict or newly forced exposed literals on all partial inputs. Expose every position shared with another record outside the node. Strict visibility also requires every exposure at a parent to be available from a child. The optimum minimizes the maximum number of signed table classes at any arity. A model always scores at most two by joining its units first.

Assume one class per arity and $W\ge p+4$ (automatic in the lemma's contradiction). Call a node high when its exposed arity exceeds $W$. Every singleton nonunit exposes its entire support since the corresponding units occur elsewhere. Hence at arities $2,\ldots,W$ the required table is a single spanning clause, with exactly one conflicting total input and no forces on empty input. A hidden position has its own unit inside. On total exposed inputs plug those units into the rows. If the table is a single spanning clause, **every** row left unsatisfied by the hidden units must use the entire exposure and forbid the same input. Otherwise some row would exclude at least two inputs or the union would exclude different inputs.

Write $t$ for the number of positive chain unit leaves below a node, $N$ for its full support size and $u$ for the number of exposed positions unforced on empty input. A positive $z_i$ cannot be forced before its own unit appears. Its rows also contain true $x$, and propagation on a subcollection is consistent with the completed model. Thus the number of forced positions in the full support is $t+c$ where $c$ is nondecreasing on the way to the root. Hidden positions are forced, so
$$
 u=N-t-c.
$$
This identity holds even if exposures change arbitrarily between nodes.

**Path bound.** High nodes on any upward path have at most $2p-1$ distinct $t$ values. There are at most $p$ high arities and thus at most $p$ values of $u$. Read just the high nodes upwards. Start a group at each new strict minimum of $u$, including the first node. Within a group $u$ never falls below its initial value, so the increase of $t$ from first to last is at most the increase in $N$. The full support grows by at most $p-1$ between the first and last high nodes, since $W+1\le N\le W+p$. Summing one per group plus the within-group growth proves the bound.

## 2. Counting positive units off the widest clause's path

Follow the leaf $C_m$ to the root. Its sibling subtrees along this path partition all other leaves. Outside the path every chain unit present is exposed, since $C_m$ is outside. A low node with a chain unit therefore has arity one and cannot contain any chain clause. Here low includes arities zero and one.

Consider a sibling with at least two chain unit leaves of either sign. Every node in it containing at least two such units is high. Mark the minimal nodes with this property. Each contains exactly two chain units by binarity. Also mark a sibling root if it has exactly one chain unit and is high. All the marks are disjoint.

A mark has at most two chain units. Its entire support has size at most $p+2+j$ where $j$ is its largest chain clause width, using $j=1$ if it has none to allow for $x$. This uses nesting. Hence $j\ge W-p-1$, and $j\le W-1$. There are at most $p+1$ marks since there is just one record of each such width.

Charge to each mark its own positive units, at most two. In a sibling with at least two chain units, any positive unit not in a mark first enters a node with at least two chain units by joining a subtree that contains a mark. Charge it to one such descendant mark. At each such join the positive count strictly increases along the chosen mark's path. These high nodes give at most $2p-2$ additional charges per mark by the path bound, which already includes the mark itself. The total accounted for is at most $2p(p+1)$.

## 3. Counting the remaining steps

Each remaining positive unit comes from a low sibling of arity one. This sibling contains no other chain position, including $x$, and no chain row. At most $2p-1$ such steps can start high and at most $2p-1$ can end high, since their starting counts are distinct and their ending counts are distinct.

A low-to-low step of this kind cannot leave two or more chain units outside. Indeed, both nodes then expose at least two positions because $C_m$ is present. Every active row before the step spans the whole exposure, including the incoming positive position. All such rows are chain rows and are satisfied by the new unit. Previously hidden units are still present and previously satisfied rows stay satisfied. The sibling contributes no row on the remaining outside chain positions. No active row can span the new exposure. This contradicts the required single-clause table. The argument allows a previously hidden position to reappear locally, since the incoming step cannot remove its unit.

Only the last two unit arrivals can be exceptions. The extra count is at most $2(2p-1)+2=4p$. This proves $t\le2p(p+3)$ for score one and proves the lemma by contraposition. It excludes every binary grouping. $\square$

## 4. Exact spectra on a single chain and a change of cap

For $p=0$, with just the boundary unit and the chain, the binary optimum is one **iff all private units are negative**. For the upper tree start at $C_m$, append the negative unit of $z_m$ and hide that position. The residual is exactly $C_{m-1}$, or the unit $x$ at the last step. Join the matching shorter row if present, continue, and join the actual $x$ unit at the empty root. This is strict.

Conversely, no high node is possible. Each sibling on the widest clause's path that holds any unit contains only that unit, since the entire support is shared with $C_m$. Suppose a positive private unit arrives. The unit of $x$ cannot already be inside. It would satisfy all rows, leaving the incoming variable visible and free, impossible both at the forced singleton arity and at the occupied larger arities. Thus $x$ and the incoming variable are both exposed just before the step. The spanning-row argument from Section 3 satisfies all active rows at this step, leaving at least $x$ visible and free, again impossible. This proof includes the last private unit. The empty chain has just $x$ and score one.

**Three children suffice for every sign pattern.** Start with a subtree exposing exactly the forced unit $x$, initially the unit leaf. In each new chain work downwards from $C_m$. Join the current block, the unit of $z_i$ and $C_{i-1}$ in one step and drop $z_i$. The last step takes the incoming forced subtree in place of $C_0$. Either sign satisfies the longer clause or reduces it to the shorter one. The shorter clause gives exactly the desired table on every partial input. The output again exposes just the forced $x$. This iterates over arbitrarily many chains with disjoint private positions. All joins respect strict visibility. Thus any cap allowing three children gives one even after any such attachment, and the same holds when either side has no private positions. The binary lower bound does not extend to this cap.

## 5. Proof classes versus original classes

For $m$ private bits the $2^m$ completed keys are genuinely different under the [morning profile test](2027-01-01-morning-review.md#1-quantifiers-and-finite-tests) at either cap. Pair each $C_i$ with its own unit and reserve the $x$ slot. Width fixes each row. At the first wrong unit an unused later position is shared with another row and forces an extra private exposure. Thus incident units are fixed inductively. Positive and negative give $2^i$ versus $2^i-1$ successful total inputs. Each resulting diagnostic excludes all the other assignments simultaneously. Unrestricted collective closure $C$ allows a different match for each profile and individual closure $D$ requires one member's profiles throughout. Both restricted to these keys recover the given family. Matching a profile preserves a particular layout score. Equality of the closures suffices for equality of the least and greatest optima, respectively.

For binary singleton trees the all-negative key has score one and the other $2^m-1$ have score two. Both labels are disjoint on completed witnesses. The $3^m$ originals pin each bit positive, negative or free. Exactly one has spectrum $\{1\}$, exactly $3^m-2^m$ force a positive and have $\{2\}$, and $2^m-1$ have both. Thus the projected score classes overlap on exactly $2^m-1$ originals. With ternary joins all these originals have $\{1\}$ even under all the chain attachments of Section 4. The $4^m$ incidences of originals with assignment keys and $7^m$ intersecting ordered pairs of originals include the diagonal in the pair count. Opposite pins give no shared key and otherwise $u$ jointly free bits give $2^u$. These are counts of shared completions. Other profiles might also be shared.

At every size the [general classification](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still partitions completed models and accepted addition-only RUP refutations by verdict and optimum. Keep empty premises and omit the terminal empty proof line. Projection covers all originals, with overlap exactly at multiple scores. Verdict and the full nonempty score set partition originals. Variable signed rows, masks, assignments, placements and histories may carry distinctions a finite score alphabet loses. The proof excludes recovery from the specified responses alone under any encoding of those responses. It gives no unrestricted impossibility result or proof-discovery claim.

## 6. Independent checks and scope

[Chain replay](../../experiments/results/cnf-opus-jan01-evening-review/chains.py) checks all signs through five private positions. The 57 binary exclusions cover 72,111 nonempty subsets using necessary total-success and empty-input-force signatures over all binary splits and local masks. Five binary and 94 ternary upper trees, including two-chain cases, were checked strictly on 66,407 partial inputs. The general bound for a nonempty private core uses the path proof.

* [N01-02](2027-01-01-N01-02-dense.md) is verified on all 50 decisions. T1 and T2 on the nested widths two and three give one and two under both rules. However, the comparison to fresh disjoint supports changes the number of private units. Add just the missing isolated positive unit to the nested exterior. All eight decisions now equal the disjoint ones, including the loss of the local T1/T2 separation. The new comparison controls the number of positions and records. An unused singleton does not control incidence degrees. [Independent certificates](../../experiments/results/cnf-opus-jan01-evening-review/dense.py) cover 15 full trees, two singletons and 41 exclusions including the control.
* [N01-01](2027-01-01-N01-01-arities.md) reproduced byte for byte on 26,191 schedules. This checks arithmetic, with the full layouts separately verified in the afternoon.
* [K01-01](2027-01-01-K01-01-nine.md) is verified by [residual comparison](../../experiments/results/cnf-opus-jan01-evening-review/nine.py) on 483,552 accepted subset and move pairs per tail and the dawn enumeration of 2,027,025 trees. After applying units the untouched signed rows coincide, with equal numbers of unit and free positions. For the exact obstruction each marked pair requires an incident positive unit with an occurrence outside the pair. Only two such spokes are available for three pairs. No placement survives.

The [external watch](../pequalnp-watch.md) records the source checks. Reproduce the new [saved outputs](../../experiments/results/cnf-opus-jan01-evening-review/) from the repository root.

~~~sh
python3 -B -m experiments.results.cnf-opus-jan01-evening-review.chains
python3 -B -m experiments.results.cnf-opus-jan01-evening-review.dense
python3 -B -m experiments.results.cnf-opus-jan01-evening-review.nine
~~~
