# December 29, 2026 at 08:00 Berlin · When is the completion family necessary?

**First open implication.** Under binary joins and singleton leaves, suppose two satisfiable fragments sharing one named Boolean variable give the same set of minimum table counts after every attachment. Must their sets of completed records agree up to private signed renaming, separately at each boundary value?

**Result.** Yes under strict visibility if each fragment has at most one private variable. The context can be arbitrarily large. This gives exactly **28** response classes over the entire declared domain, and **26** on the 68 originals of [M29-06](2026-12-29-M29-06-sharp.md). Under local exposure the respective bounds are **26–28** and **24–26**. The only possible additional identification within a fixed boundary value is $BI$ with $IP$ in the notation below. The previous 16 classes on the 68 test contexts were a lower bound.

## 1. Quantifiers and a reduction valid at every size

Use the [dawn definitions](2026-12-29-dawn-review.md). Here $L=1,D=2$. Retain the original and the model until completion. The table observation then uses the normalized record set after adding model units and merging duplicates. A response is the set of attainable minima $b$ across all compatible model completions, with empty set for an incompatible gluing. A minimum is one or two. Joining all units before the nonunits gives the two-table upper bound under either exposure convention. Private variables of different fragments are disjoint. The interface $x$ may be flipped in the wiring.

Let $\mathcal F_\beta(F)$ be the set of completed record sets for models with $x=\beta$, taken modulo signed renamings fixing $x$. Multiplicity and the order of the records do not enter. For any compatible completed context $K$ with that boundary value write
$$
V_\beta(F,K)=\{b(M\cup K):[M]\in\mathcal F_\beta(F)\}.
$$

**Pinning lemma.** Equality of responses on every original context is equivalent to equality of $V_\beta$ for every $\beta$ and every single completed context $K$. This holds without a bound on either side's size.

*Proof.* Every such $K$ is itself an original with a unique model because all its model units are present. Its completion is unchanged, so the response on that original isolates $V_\beta$. In the other direction each model of a glued original restricts to compatible models and every compatible pair glues. Take the union of the corresponding sets over the context models. Signed wiring can be absorbed into the context before this argument. Renaming a private variable carries every grouping, exposure and signed table class with it, so the displayed expression is well defined. In particular equal families suffice. This argument concerns equality of **sets** on full fibres. Different responses of one chosen pair of models alone need not separate originals with further models. $\square$

## 2. A complete list at one private variable

Negate named coordinates as necessary to write the selected boundary unit as $x$ and the private unit as $y$. The same flip of $x$ is applied to the context. Let $X$ mean just the unit on $x$ and $U$ the two units. Relative to these positive units the only eligible binary clauses are
$$
 B=(x\vee y),\qquad I=(x\vee\neg y),\qquad P=(\neg x\vee y).
$$
A word such as $BI$ denotes $U$ with both indicated clauses. The eight subsets give eight different completed types including $U$. With $X$ these give nine singleton fibres. There is also the empty fibre and precisely one two-type fibre $\{B,I\}$.

Indeed, two private values in one fibre require both values to satisfy every binary clause at the fixed $x$. Every such clause must have its $x$ literal true there. With neither binary present the two values give the same type $U$. With both present they give the same $BI$. With just one present the fibre is $\{B,I\}$. Conversely every singleton is realized by taking the records themselves, and the two-type example by taking $x$ and $(x\vee y)$ alone.

Some pairs of fibres cannot coexist on one original. The exact count follows by enumerating the normalized subsets of the two or eight possible nonempty clauses on one or two declared variables, retaining every assignment that satisfies each original. These are $4+256=260$ original presentations including unused declared coordinates, of which 98 are satisfiable. Merging duplicate units after completion and flipping only the private variable gives 28 different families. Of these 18 have one singleton fibre and the other empty, six have two singleton fibres, two have one two-type fibre and the other empty, and two have fibre sizes one and two. The 68 earlier originals realize 26 of these families.

## 3. Separating tests

All test contexts contain the positive units of every indicated context variable. The following two initial tests are $X$ alone and $Z$ obtained by adding a fresh $z$ with $(x\vee z)$ to units $x,z$. Entries give the minimum for a single type, in order $X,Z$.

| Type | Local | Strict |
|---|---|---|
| $X$ | 1,2 | 1,2 |
| $U$ | 1,1 | 1,2 |
| $I,P$ | 1,1 | 1,1 |
| $B,BP$ | 2,2 | 2,2 |
| $BI,IP,BIP$ | 2,1 | 2,1 |

The empty fibre has empty responses. The two-type fibre returns $\{1,2\}$ in both columns, distinct from every singleton. This leaves only the ties in the table.

In the next tests let $x=1,y=2$ be variable **indices**. Each row lists the nonunit context records as signed indices. Include all positive context units on the listed variables except 2, which belongs only to the fragment.

| Test | Extra context clauses | Local counts | Strict counts |
|---|---|---|---|
| A | $(1,3,4)$ | $X:2,\ U:1,\ I:2,\ P:2$ | same |
| M | $(-1,3,4)$ | $U:1,\ I:1,\ P:2$ | $U:1,\ I:2,\ P:2$ |
| Q | $(1,3,4,5,6)$ | $B:2,\ BP:1,\ BI:1,\ IP:1,\ BIP:2$ | same |
| S | $(1,3,4,5),(1,-6)$ | $I:1,\ P:1$ | $I:2,\ P:1$ |
| R | $(1,-3,-4,-5),(-1,6)$ | $BI:1,\ IP:1$ | $BI:1,\ IP:2$ |

These rows answer the strict question. Distinct families differ at some boundary value. One of the seven tests pinned there distinguishes their fibres. The test contexts use at most five variables including $x$. Since equal families suffice even for unbounded contexts, **completion-family equality is exactly all-context equivalence** for this restricted domain. The corresponding finite partition of originals covers every declared size in the domain and is disjoint. For individual completed records the singleton rows already distinguish all nine types at a fixed boundary value.

Under local exposure only $BI$ versus $IP$ remains. For one boundary value both yield 2 on $X$, 1 on $Z$, 1 on Q and 1 on R. The two respective other-sign copies behave by symmetry. Collapsing just these candidates leaves 26 different signatures on the full declared domain and 24 on the previous census. A separating context for this pair would also separate its sign reversal. An all-context equality proof would establish the lower endpoints.

## 4. Checking every claimed minimum

**Positive certificates.** The [retained results](../../experiments/results/cnf-opus-dec29-morning-review/counts.json) give ten explicit trees for the new positive cases. The script checks leaf coverage without duplication, required exposure of every shared variable, the support bound, parent visibility for the strict witnesses, and the empty root. For each node it compares all partial-input responses after one signed bijection to the first table of that arity. Images in the JSON are in order of increasing source variable. These comparisons cover 12,178 partial inputs, counting all nodes of the ten trees.

For example, Q with $BP$ packages $B$ with units 4 then 3, and $P$ with units 6 then 5. Expose all throughout these two branches. The arity-three and arity-four tables match by a sign change on $x$ and a renaming of the added units. Join the branches at arity six and add the context clause there. The added clause is satisfied by the units. Add unit 1 exposing just 2, now forced by $P$, and then unit 2 at the empty root. For $BI$ use unit 2 first so $I$ forces 1. For $IP$ use unit 1 first. The same schedule works.

R illustrates the visibility issue. In the strict $BI$ tree, join $(-1,6)$ with unit 3 and $B$ with unit 4. Combine at exposure 12346. Add $(1,-3,-4,-5)$ at full exposure, then unit 2 at 12456. The two arity-five tables agree. The forced positions change from 3,4 to 2,4. The residual pair $(-1,6),(1,2)$ changes to $(-1,6),(1,-5)$. Add unit 6 at 125, join with the separate $I$ and unit 5 branch at exposure 1, then add unit 1 at the empty root. In the local $IP$ witness the first clause descends through 134, 13 and 1. After adding unit 2 the exposure returns to 12345. That return is forbidden by strict visibility. A failed tree alone would be insufficient to establish the strict lower bound.

**Negative certificates.** For a node on support $V$ and exposure $E$, every hidden position in $V\setminus E$ has its unit in that node. Otherwise it would be shared with the exterior. Therefore the following two numbers are necessary invariants of the table.

1. The number of nonconflicting total inputs is the number of satisfying total assignments on $V$. Each total exposed input fixes all remaining positions by the internal units and therefore either gives one such assignment or conflicts. The checker counts truth-table rows at these tiny sizes, removing the factor from unused positions.
2. The number of exposed forces on empty input is the full propagation count minus $|V|-|E|$.

For each nonempty subset of the fixed records, enumerate all binary splits and all permitted exposures. Keep states consisting of the exposed set and the union of the children's and node's pairs of numbers indexed by arity. Under local exposure the exposed set can be forgotten after the node. Under strict visibility check containment in the union of the child exposures. Reject disagreement at one arity. Each nonunit leaf must be fully exposed because its units are outside. At least one unit is shared. Thus the obligatory signatures at leaf width $j$ are $(2^j-1,0)$ for $j>1$ and $(1,1)$ for $j=1$.

Induction on a tree shows that every genuine one-table witness leaves a state at the root. Empty root-state sets therefore prove lower bounds over **all** groupings and exposures, even though these numbers need not characterize a table. The units-first bound gives equality at two. No positive conclusion uses numerical agreement alone. On R with $IP$, 167 nonempty subsets admit a strict state, but none spans the whole set. The local positive certificate shows exactly why the distinction matters.

**Reproduction.** Run `python3 -B -m experiments.results.cnf-opus-dec29-morning-review.contexts` from the repository root. [Code](../../experiments/results/cnf-opus-dec29-morning-review/contexts.py) checks the original 68 by 68 core independently under both rules, the entire declared domain, the initial exact tests and all stated entries. Two runs gave byte-identical JSON. [N29-01](2026-12-29-N29-01-families.md) arrived independently at `f191df960` with tests A and M, using the opposite sign convention on the private variable. Its original contexts omit the boundary unit, which the fragments already supply. The six cases on $U,I,P$ agree. I replayed its 124 contexts per group and exact trees to byte-identical JSON. A and M together raise the local lower bound from 16 to 20 on the original census. Q raises it to 24. S and R distinguish the remaining strict ties. The [queue](../../todo.md) preserves N29-02 in progress at `3c410c8c2`.

**Scope.** The pinning equivalence and the upper implication hold at every size. The necessity proof bounds the fragment, with no bound on context size. This leaves larger private parts open. Projection by existence can still overlap, as the $\{B,I\}$ fibre demonstrates. Family labels record all attainable types and discard multiplicity. These are observations of supplied completed models. The [dawn classification](2026-12-29-dawn-review.md) of minimum counts including refutations is unchanged.
