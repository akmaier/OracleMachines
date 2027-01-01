# January 2, 2027 · Midnight review · Two tests for the path and an obstruction from crossing supports

**First unproved implication.** Under fixed signed nonunits, caps, visibility rule and boundary sign, must equal optimal spectra under every compatible pinned attachment imply equal [profile closures](2027-01-01-noon-review.md#1-what-we-compare) $C,D$?

**Exact result for the four-position path.** For strict visibility, singleton leaves and binary joins, two width-three tests recover all nine original pin patterns. This is optimal in number of tests. For local visibility the same two tests recover none of the pins.

**General obstruction.** Let a core have $p$ private positions and $R$ completed records touching them. Attach arbitrary clauses on $x$ and $m$ fresh positions, each containing the true guard $x$, with every width from two to $m+1$ represented. A score of one requires a common order after at most
$$
 B=2pR+2\max(0,2p-1)
$$
exceptions. Substitute the model units of the exceptional positions. Every surviving row has a suffix of the order as private support and every remaining private literal is false in the model. This holds under both visibility rules with singleton leaves and binary joins. In particular, even if **all** private literals are false, sufficiently many crossings force two for every completion. Section 4 gives a probability bound with no independence assumption on the core's possible completions.

## 1. Two tests recover the original under strict visibility

Merge model units and duplicate records. At each tree node, expose at least the positions shared with outside records. Strict visibility also requires every position exposed by a parent to be exposed in a child. A table reports conflicts and new exposed forces by unit propagation on all partial inputs, up to a single signed bijection. The score minimizes the maximum number of table classes at any arity. All completed models have score at most two by joining the units first. A profile remembers the whole labelled tree. Matching a profile transports its score. In $C$ the matching completion can vary with each profile, whereas $D$ tests reverse inclusion using a single completion. Equal $C$ preserves the least optimum and equal $D$ the greatest.

Use [N01-03](2027-01-01-N01-03-patterns.md). The rows are $(x\lor a),(b\lor c),(a\lor b)$ with $x,b$ true. Each of $a,c$ is positive, negative or free. Use the same two fresh positive pins $z,w$ in each test, merging the boundary unit. The order of completions is $++,+-,-+,--$ on $(a,c)$.

| Added rows | Strict scores | Local scores |
|---|---|---|
| $A=(x\lor\neg z\lor\neg w)$ | 1, 1, 2, 2 | 1, 1, 1, 1 |
| $J=(\neg x\lor z)\land(x\lor z\lor w)$ | 2, 1, 2, 1 | 1, 1, 1, 1 |

Under strict visibility $A$ reads $a$ and $J$ reads $c$ with opposite orientation. A singleton spectrum gives the corresponding pin and $\{1,2\}$ means free. Every pin pattern gives a nonempty Cartesian product of the two allowed sign sets. Consequently equality of these two spectra implies identical model families and hence identical $C,D$. Each query has at most three nonempty spectra, so one query cannot distinguish nine originals. Even an adaptive strategy needs two in the worst case. This uses the product assumption. The diagonal and the other diagonal of the four completions have identical two projections.

Each of the four assignment keys has a different two-score vector. The nine originals cover these keys with 16 incidences. Among 81 ordered original pairs, 49 share a completion, including the diagonal. For each test separately three originals have both scores. The pair of tests separates every original even though the projections of individual score classes overlap.

**Independent check.** The [replay](../../experiments/results/cnf-opus-jan02-midnight-review/path.py) reconstructs all 56 submitted decisions and 32 more. It checks [57 explicit trees](../../experiments/results/cnf-opus-jan02-midnight-review/trees.json) on 137,085 partial inputs, including strict visibility for every strict success. The 31 exclusions use 66,529 nonempty subsets over all binary splits and legal masks. The necessary signatures count total successes and empty-input forces. Each hidden position has its own unit inside, so hiding it preserves total successes and removes one visible force. The checker only accepts an exclusion if no root state survives.

| Tests | Visibility | Least separated | Greatest separated | Both spectra considered | Unresolved of 36 |
|---|---|---:|---:|---:|---:|
| Seven submitted | Local | 20 | 26 | 32 | 4 |
| Seven submitted | Strict | 31 | 29 | 32 | 4 |
| Eleven verified | Local | 21 | 30 | 33 | 3 |
| Eleven verified | Strict | 35 | 35 | 36 | 0 |

For strict minima alone the remaining pair is $(+,-)$ versus $(+,*)$, and for maxima alone it is $(+,+)$ versus $(+,*)$, with $*$ free. Locally the three remaining patterns are $(+,-),(-,-),(*,-)$. These are limits of the selected tests. The larger afternoon construction was outside the N01-03 computation.

## 2. At every width without a core

First allow arbitrary signed nonunits on $n\ge2$ positions with all widths $2,\ldots,n$ present. Fix a completed model. **Score one is equivalent to exactly one row per width, forming the signed suffixes of one ordered list of literals, all false in the model except the last.** This statement does not require a guard.

To see necessity, every nonunit leaf exposes its whole support because its units occur elsewhere. Thus each arity from two through $n$ must have the single-clause table. It has no forces on empty input and exactly one conflicting total input. Arity one must have the forced unit table. At any node substitute the hidden variables' own units. Each row still active at an arity of at least two must span every exposed position with the same signs, since a shorter row would exclude more than one total input. At least one row remains active.

Follow a width-$n$ leaf upwards. Every sibling is fully exposed since that leaf is outside. A sibling with a unit must therefore be just that unit. The units arrive one at a time in some order. While at least two units remain outside, their positions must be exposed and every previously arrived unit hidden. Just before removing one such position, every row touching it must already be inside. Otherwise the new unit would have to remain exposed along with another outside position, violating the clause table.

The arriving unit must falsify its literal in the residual spanning clause. Satisfying it would leave all remaining positions free, impossible even when only one remains. Thus the residual is successively the suffix of the original full row, ending in the true singleton. Every additional row first enters before any of its positions' units, since earlier units have already been hidden and cannot occur outside. When it enters, its entire signed support must therefore equal the current residual. Normalization removes duplicates. The reverse construction peels the false units in order, hiding each immediately, merges each equal shorter clause and joins the last true unit at the empty root. On partial inputs, propagating each unit gives exactly the shorter clause. The construction is strict.

**Originals.** Fix the suffix rows and choose each original pin independently among two signs and free. Renaming signs makes the rows positive. The last binary clause implies all the others. Of the $3\cdot2^{n-2}$ models of the unpinned rows, exactly two have score one. All earlier bits are negative and exactly one of the final two is positive. Both keys fit $2^{n-2}$ common originals, where the final two bits are free and earlier bits negative or free.

| Projected class | Number of originals |
|---|---:|
| UNSAT, both final bits negative | $3^{n-2}$ |
| SAT with $\{1\}$ | $4$ |
| SAT with $\{1,2\}$ | $7\cdot2^{n-2}-4$ |
| SAT with $\{2\}$ | $8\cdot3^{n-2}-7\cdot2^{n-2}$ |

Each exceptional key fits $2^n$ originals. Inclusion-exclusion gives $7\cdot2^{n-2}$ admitting at least one. Only four force every earlier bit negative and exactly one final bit positive on all models, allowing the positive bit to be free if the other is pinned negative. The four counts sum to $3^n$. The UNSAT row groups all refutation scores together. The final binary clause and two negative pins admit the empty RUP line directly. This checks coverage without identifying every possible refutation of those originals.

## 3. A bounded number of exceptions with an arbitrary core

Let $W=m+1$ and fix a width-$W$ exterior row. It contains $x$ and all $m$ fresh positions. Assume score one. Call a node high when its exposed arity exceeds $W$ and low otherwise. Let $t$ count the fresh **unit leaves of either sign** below the node. A fresh position cannot be forced on empty input before its own unit appears, since every row containing it has the true guard $x$. Propagation on a subset is consistent with the completed model.

**High paths.** For $p\ge1$ a path has at most $2p-1$ distinct high-node values of $t$. Indeed let $N$ be the support size, $u$ the number of unforced exposed positions and $c$ the number of forced core positions including the guard if forced. All hidden positions have their units, so $u=N-t-c$. Along the path $c$ is nondecreasing. There are at most $p$ high arities and thus at most $p$ values of $u$ there. Split the high nodes into groups starting at the first and then at each new strict minimum of $u$. In each group the rise of $t$ is at most the rise of $N$. Sum one per group and the total growth of $N$, at most $p-1$ since $W+1\le N\le W+p$. This adapts the [evening argument](2027-01-01-evening-review.md#1-why-a-high-node-has-limited-room) to arbitrary supports. For $p=0$ there is no high node.

**Exceptional positions.** Follow the chosen width-$W$ leaf to the root. Within any sibling subtree every fresh position and $x$, if present, must be exposed since the chosen leaf is outside. A low node in a sibling with a fresh unit can therefore expose only that one forced position. It cannot contain an exterior nonunit. In each high sibling containing fresh units, mark minimal nodes holding at least two fresh units, or mark its root if there is just one. All marks are high and pairwise disjoint. Each needs a core position other than $x$ to reach arity above $W$. Therefore each costs a different one of the $R$ core records, even with arbitrarily many exterior rows. This replaces the earlier argument by nested widths.

A mark contains at most two fresh units by binarity. Any further unit in such a sibling first reaches a node with at least two fresh units by joining a subtree containing a mark. Charge that arrival to one descendant mark in the other child. Each charge strictly increases $t$ at a different high node on that mark's upward path, so there are at most $2p-2$ additional charges per mark. This accounts for at most $2pR$ positions.

Each remaining arrival comes singly from a low sibling. At most $\max(0,2p-1)$ such steps start high and at most that many end high since their respective counts are distinct. Declare these and all positions counted in the preceding paragraph exceptional. At most $B$ positions are exceptional.

**The surviving order.** Order all other positions by their unit arrivals. Each such arrival $z$ is low to low. Before the step, $z$ is exposed and unforced, ruling out arity one. An active spanning row contains $z$ and thus $x$. The guard cannot be hidden since that would satisfy the row. The exposure consists exactly of $x$ and the fresh positions with outstanding units. In particular no private core position is shared with the incoming sibling. The guard unit is still outside and cannot be in that sibling.

After the step $x$ is therefore still exposed. The position $z$ must be hidden because its unit is now inside. Consequently all exterior rows on $z$ were inside before the step, since the incoming sibling has no exterior row. The literal of $z$ in the active spanning row must be false in the model. Otherwise all active rows disappear and $x$ remains free. Indeed every earlier hidden unit is still present, and the incoming sibling can share only $z$ with the old node. A free $x$ with every other position set to its model value works with either sign, and so do all choices of the other outstanding fresh positions. Re-exposing a previously hidden unit would itself violate the clause table alongside $x$. Thus even at the last arrival the required table is impossible if $z$ satisfies the active row.

Substitute the exceptional units in all exterior rows. Take any surviving row with nonempty remaining private support. Before its first remaining unit arrives it is inside and active, since none of its exceptional literals is true. It must contain every later remaining position and the incoming literal is false. At each subsequent such step it stays active because all earlier literals in it were false. Its remaining private support is therefore a suffix, with every literal false. This proves the obstruction for **every** binary grouping and both visibility rules. No sufficiency for $p>0$ is claimed.

## 4. Consequences for testing the two closures

Let every private occurrence in an exterior be false under its pin. Substituting exceptions now simply deletes columns from the private supports. These supports must become linearly ordered by inclusion.

* **An explicit obstruction.** Use $m=3t$ positions numbered from one. For each $i=0,\ldots,t-1$ take the first $3i$ positions and append respectively $\{3i+3\},\{3i+1,3i+2\},\{3i+1,3i+2,3i+3\}$. Add $x$ to each row. This gives one row of each width. The first two supports in each triple force a deletion from that triple. Deleting its last position suffices in every triple, giving exact deletion cost $t$. Thus for $t>B$ all completions score two. There are no positive private hits to count.
* **A sampling bound.** For each $k=1,\ldots,m$ independently choose a uniform $k$-subset of private positions. Use it as the support of a guarded row of width $k+1$. For adjacent sizes $k,k+1$, let $i$ be the number of elements of the smaller set missing in the larger. Making them comparable requires at least $i$ deletions. Conditional on the smaller set the number of larger choices with $i\le B$ is $\sum_{i=0}^{\min(k,B)}\binom{k}{i}\binom{m-k}{i+1}$. Take $k=\lfloor m/4\rfloor+2j$ for $0\le j<\lfloor m/8\rfloor$ with $m\ge8$. The numerator is at most $(B+1)m^{2B+1}$ and $\binom{m}{k+1}\ge 2^{\lfloor m/4\rfloor}$, for instance by choosing one position from each of $k+1$ disjoint pairs. These tests use disjoint pairs of widths, so their events are independent. Hence
$$
 \Pr[\text{some core completion scores one}]
 \ \le\
 \min\{1,(B+1)m^{2B+1}2^{-\lfloor m/4\rfloor}\}^{\lfloor m/8\rfloor}.
$$
For fixed core this is $2^{-\Omega(m^2)}$. All completions share the same necessary support event, so the bound already covers them simultaneously. There is no assumption of independence between model scores. An adaptive or adversarial choice of supports need not obey the sampling model.

Apply this to the [afternoon family](2027-01-01-afternoon-review.md). All $3^f$ original pin patterns have distinct closures of each kind. Add every guarded attachment failing the exception test to the prior sparse tests. Each nonempty family still has exactly the same response, one on the sparse tests and two on the new ones. No encoding of those responses alone can recover either closure. The arbitrary attachment question, including near-nested supports and changes of guard sign, remains open. A rule carrying the signed rows, masks, wiring, assignments and histories as data can distinguish far more than these scores.

At every size the [general classification](2026-12-29-dawn-review.md#6-which-partitions-are-complete) partitions completed models and accepted addition-only RUP refutations by verdict and optimum. Keep empty premises and omit the terminal empty proof line. Projection covers all originals, with same-verdict overlaps precisely at multiple attained scores. Taking the entire score set restores disjointness. This analysis of completed proofs gives no general impossibility result or proof-discovery claim.

## 5. Checks

The [suffix audit](../../experiments/results/cnf-opus-jan02-midnight-review/suffix.py) orients all model units positive. For two through four positions it checks every signed choice of one satisfied row per width, also allowing a second row at one width on three positions. Of 8,067 examples, 32 have strict upper trees and 8,035 have local exclusions. Original projections are checked through eight positions. The crossing test checks all deletions of size $t-1$ through six triples, plus an explicit successful deletion. The adjacent-width counts are checked on 85,837 choices through 18 positions. The general exceptional-position argument is analytic. See the [external watch](../pequalnp-watch.md).

~~~sh
python3 -B -m experiments.results.cnf-opus-jan02-midnight-review.path
python3 -B -m experiments.results.cnf-opus-jan02-midnight-review.suffix
~~~
