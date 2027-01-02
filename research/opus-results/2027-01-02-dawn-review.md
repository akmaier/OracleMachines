# January 2, 2027 · 04:00 review · Exact scores with one private core position

**First unproved implication.** Keep the signed nonunits, caps, visibility rule and boundary sign fixed. Does equality of optimal model spectra under every compatible pinned attachment force equality of both [profile closures](2027-01-01-noon-review.md#1-what-we-compare)?

**Lemma.** On the core $(x\lor a)$ with $x$ true and $a$ positive, negative or free, even *all* the dense tests below together give identical strict spectra for the three originals. Locally one test at any length $m\ge2$ distinguishes all three. The least local scores still cannot distinguish negative from free, and the greatest cannot distinguish positive from free. Both closures distinguish the originals. The theorem below characterizes every individual score in this domain.

These statements concern singleton leaves and binary joins. They do not refute necessity under unrestricted tests. In fact the [earlier two opposite tests](2026-12-31-afternoon-review.md#6-the-smallest-open-finite-comparison) settle the unrestricted one-position case affirmatively at either endpoint. At four positions the strict endpoint question and the local comparisons remain open.

## 1. The classification

Use completed models. Merge duplicate records and include the model units. Expose all positions shared with outside records at each node. A local mask may expose additional positions in its support. Strict visibility also requires every parent exposure to be available from a child. A table reports conflict or new exposed unit-propagation forces for each partial input. One signed bijection must work on the whole table. The optimum $b$ minimizes the largest number of different table classes at any arity. Joining units first gives $b\le2$.

Orient positions by their model units, all positive. A core on the guard $x$ and one private position $a$ has a **nonempty** subset $K$ of
$$
 P=(x\lor a),\qquad I=(x\lor\neg a),\qquad N=(\neg x\lor a).
$$
Attach rows on $x$ and $m\ge2$ fresh positions. Each exterior nonunit contains positive $x$. Every width from two to $W=m+1$ occurs. The rows can have arbitrary fresh signs and arbitrary multiplicities of each width after normalization.

**Necessary shape.** There is an order $v_1,\ldots,v_{m-1},z$ of the fresh positions and a literal $\ell$ on $z$. The rows of width at least three must be exactly
$$
 (x\lor\neg v_i\lor\cdots\lor\neg v_{m-1}\lor\ell),
 \qquad 1\le i\le m-1.
$$
The binaries must be a nonempty subset of $x\lor z,x\lor\neg z$. Call the end exact if the sole binary is $x\lor\ell$. For $m=2$ either choice of the position to remove first is allowed if it meets all requirements.

**Theorem.** Score one holds exactly on the following rows of the table, for some order above. All unlisted cases score two.

| End | Strict, permitted core sets | Local, permitted core sets |
|---|---|---|
| Exact, $\ell=\neg z$ | Nonempty subsets of $\{P,N\}$ and $\{I\}$ | All seven |
| Exact, $\ell=z$ | None | $\{I\}$ and $\{N\}$ |
| Opposite binary or both signs | None | $\{I\}$ |

In particular the [midnight bound](2027-01-02-midnight-review.md#3-a-bounded-number-of-exceptions-with-an-arbitrary-core) of 6 to 10 exceptional positions here falls to **zero strictly and at most one locally**. Substituting $z$ leaves only false private suffixes, even if a row reduces to the guard alone. One is necessary locally for an exact positive end. The case $K=\varnothing$ with an isolated $a$ is outside the theorem.

## 2. Why all alternative groupings reduce to a short end

Suppose $b=1$. At arities two through $W$ the class is fixed by the clause leaves. It has no forces on empty input and one conflicting total input. Thus after substituting hidden units each active row spans the exposure with the same signs, and at least one such row exists. A hidden variable has its unit inside. Arity one requires a forced literal. Call a node high when all $W+1$ positions are exposed and low otherwise. Comparable high nodes have **identical sets of successful total inputs**. These sets are nested and the class fixes their sizes. Thus a higher high node adds only consequences of any lower high node.

### Outside a widest row

Take any subtree with a width-$W$ exterior row outside. Every fresh position present and $x$ if present are exposed. A low node containing a fresh unit is that unit alone. It could not contain $x$ or another fresh position, and hiding $a$ would require all its incident records, including a binary on $x$.

A low block with an exterior clause and no high node below is a single exterior leaf. Indeed the fresh positions and $x$ are exposed, hence no exposed unit fits. The private core position cannot be exposed alongside a fresh position since no spanning row contains both. Nor can it first become hidden in such a mixed block. At the first mixing of the two kinds of records, all records touching $a$ would have to be in the core child. This child exposes $x$. It either exposes $a$ as well, impossible with the unit of $a$, or forces $x$ at arity one, impossible in the mixed block with a fresh position. With no core records, distinct normalized clauses cannot both equal the spanning row.

Any minimal high node in such a subtree joins one exterior leaf of width $W$ with a pure core child touching $a$. Indeed no low child can already mix a fresh position with $a$ without a high descendant. Neither can two fresh unit leaves supply $a,x$. Thus all $m\ge2$ fresh positions are in one exterior leaf. The core child is the unit of $a$, one core binary, or a block hiding $a$ and forcing $x$. To see this, if $a$ is exposed, all positions present in that child are exposed, hence only one record fits. If hidden, $x$ is exposed because it occurs in the exterior leaf. The forced-guard alternative is possible in principle locally, since $a$ can be exposed again.

This minimal high node has no fresh units and permits every setting of the fresh bits when $x,a$ are true. Neither it nor a high ancestor can include a fresh unit. We conclude that in **every sibling along the path from a widest row** any fresh unit is alone. Each unit arrives in a separate step. This argument so far allows repeated widest rows.

### There is only one widest row

Take the first meeting of two widest rows. Both children contain such a row with another outside, so neither has a fresh unit. A low meeting is impossible. All fresh positions are unforced and exposed because their units are outside. Both rows would have to remain active and equal. For a high meeting some child has a high descendant, counting the child itself. Otherwise both children are exterior leaves without $a$. A minimal high descendant as above must therefore imply the second widest row on total inputs. If the core child permits $x$ false, that is impossible. The two distinct signed full rows forbid different fresh assignments when $x$ is false. Otherwise the high block forces $x$.

A high block forcing $x$ with no fresh units cannot occur here. Every high ancestor still has no fresh unit. The first low ancestor must exist, since the total model includes the fresh units. At most one arrives at that step by the sibling argument. At least one fresh position remains exposed and unforced. This excludes arity one. If $x$ is exposed its force is impossible, and if hidden all rows on the fresh position are satisfied. Either way a spanning clause table is impossible.

### The order before the last fresh unit

Follow the unique widest leaf. There can be no high node off this path, since a minimal one would require another widest leaf. Each low node on the path with an outstanding fresh unit exposes exactly $x$ and all outstanding fresh positions. Indeed an outstanding position is unforced, so a spanning row containing it is required. This row includes $x$, which cannot be hidden since that would satisfy it. Already arrived units cannot be exposed. A low node of this kind with $a$ inside must therefore contain every record touching $a$.

Before any high node, no such low node can have touched $a$. At the first mixing, the sibling would have to contain all records on $a$, with $x$ exposed and forced as above. Similarly the first high node, if formed while units are still outstanding, must introduce $a$ from a core sibling. It cannot itself be a fresh arrival. All comparable high nodes have the same set of fresh units. Any additional one would exclude a setting with $x,a$ true and that position free.

Suppose a high node has at most $m-2$ fresh units. The first low node above the first high node still has a fresh position outstanding. It hides $a$, so it has the unit of $a$ and all of $K$. Its guard is unforced. Hence $I$ cannot occur. From the low node immediately below the first high node up to this return to low arity, every new exterior row at a high node is a consequence of that first high block. At $x$ false we may take $a$ true, satisfying the entire core there. The unit of $x$ is absent because the next low node cannot force it. Thus the active spanning clause just before the high block still forbids exactly one setting of the outstanding positions at $x$ false. No new exterior row can mention an earlier hidden position because it had to be internal at that low node. A new row on the outstanding positions must therefore coincide with that spanning clause. If the return to low arity brings a fresh unit, its literal must be false, or there would be no residual spanning clause. If the return adds a row instead, the same spanning requirement holds. No high node can recur after a further fresh arrival changes the unit set.

At every ordinary low-to-low arrival the incoming position must be hidden afterwards, since the guard unit remains outside. Hence all rows touching the position were already inside. Each active row spans with the same signs. The incoming literal must be false or the guard and remaining positions would be free. Even on the last arrival that would leave the guard free at arity one. This argument also applies when the high interval just discussed has returned to low arity. It follows that if any high node occurs with at least two units outstanding the exterior is an exact negative chain and $K\subseteq\{P,N\}$. Every row was present by its first incident arrival and at that time had to equal the signed residual.

In the remaining case the first $m-1$ fresh arrivals are low to low. They remove false literals, and by the same reasoning each row of width at least three must be the corresponding signed suffix. Any binary must use the final position $z$. Just after the penultimate arrival the path exposes $x,z$ with residual $x\lor\ell$, has no record on $a$ and has consumed all the larger rows. No binary could enter sooner since its two positions would not span an exposure of size at least three.

## 3. Finite end check and lifts

Replace that whole prefix by the width-three clause $(x\lor\ell\lor\neg d)$ joined to the positive unit of a new position $d$, exposing just $x,z$. This gives the two-fresh-position case. All outside records are unchanged. Any low ancestor exposing an earlier eliminated position could expose only that one forced position. Replace it by $d$. A high ancestor exposes everything. Removing $m-2$ already forced coordinates from every such table preserves equality of classes. Indeed one can align any two sets of that many forced positions by signed swaps. An input violating a force conflicts and otherwise the remaining response is obtained by propagating those forces first. The replacement thus preserves the high comparison and the low comparisons. The new high arity four cannot collide with an old low class because low ancestors use at most $x,a,z$ or a single forced coordinate. Under strict visibility the eliminated positions can never reappear. The prefix replacement respects both mask rules.

There are seven core sets, two choices of $\ell$ and three nonempty binary sets. The [42-case check](../../experiments/results/cnf-opus-jan02-dawn-review/audit.py) gives precisely the table in Section 1. In particular it excludes score one for every omitted end by checking all binary splits and allowed masks. In each nonempty subset retain the number of successful total inputs and the number of exposed forces on empty input. Each internal hidden position has its unit in the subset. Hiding it removes one visible force and preserves the successful-input count. Combine the two child states only with consistent signatures at each arity, restricting parent masks to the child union for strict trees. Every realizable score-one tree reaches a root state. An empty set excludes all such trees. For every acceptance an explicit tree is checked on all partial inputs, with one signed table map per comparison. See the [matrix](../../experiments/results/cnf-opus-jan02-dawn-review/audit.json), whose columns are $\ell=-z,+z$ in turn, each with binary signs positive, negative, both. Entries are local then strict. There are 13 local and four strict successes.

**Sufficiency for all lengths.** To peel, join each $v_i$ unit, hide its position and append the matching shorter clause when present. Unit propagation reduces to the shorter clause on every partial input. When working locally a high join can expose the whole support again.

* **Exact negative, strict.** For $K\subseteq\{P,N\}$ first join the widest leaf and the unit of $a$ at full exposure. Append each core row there. It is already satisfied by $a$. Drop $a$ at the first peel. For $K=\{I\}$ instead combine $I$ and the unit of $a$ to expose forced $x$, and combine this with the boundary unit. In either construction peel through the negative binary to a forced $x$ and join the two $x$ blocks at an empty root.
* **Exact negative, local.** Peel to forced $x$. Append the unit of $a$ with full exposure and append each core row there. All positions are forced, so the high table stays fixed. Finish with the actual boundary unit at an empty root.
* **Any end with $K=\{I\}$, local.** Peel to $x\lor\ell$. Join the separate forced $x$ block built from $I$ and the units of $a,x$, exposing everything. Append the binaries there. They are satisfied by $x$. Finish with the unit of $z$.
* **Exact positive with $K=\{N\}$, local.** Peel to $x\lor z$, include the matching binary and append $N$ at full exposure. The unit of $z$ leaves just $N$ on $x,a$. The unit of $x$ leaves forced $a$. Finish with its unit.

The [lift replay](../../experiments/results/cnf-opus-jan02-dawn-review/lift.py) checks 85 upper trees at $m=2,\ldots,6$ on 522,859 partial inputs.

## 4. Substitution, unions and overlaps

Fix the signed core row $x\lor a$ with $x$ true. Its positive and negative completions correspond to $P$ and $I$. Either orientation gives exactly the same strict response against every exterior in Section 1, so positive, negative and free pins cannot be distinguished. The exact positive end gives local scores two and one respectively. It reads all three original pins by their spectra. Under every such local test the negative score is at most the positive score, which proves the two one-endpoint failures stated at the start. The earlier opposite tests distinguish both closures since equality of the collective closure transports least scores and equality of the individual closure transports greatest scores. The matching proof in a collective inclusion may vary with the challenge. Individual inclusion requires one completion to work throughout.

**Growing family.** Now take the positive row $x\lor a$ and the positive nested rows on $x,z_1,\ldots,z_i$ for $1\le i\le m$, with $x$ true. Allow each other pin to vary independently. Strictly score one means every $z_i$ is negative. Locally it means $z_2,\ldots,z_m$ are negative and at least one of $a,z_1$ is negative. Thus the $2^{m+1}$ completed assignments split into two strict successes or three local successes, and the remaining assignments score two. The projections on the $3^{m+1}$ originals are

| Rule | Only one | Both | Only two |
|---|---:|---:|---:|
| Strict | $3$ | $3(2^m-1)$ | $3^{m+1}-3\cdot2^m$ |
| Local | $5$ | $8\cdot2^{m-1}-5$ | $3^{m+1}-8\cdot2^{m-1}$ |

For strict success an original must allow all the negative signs and for exclusive success must force them. Locally the outer $m-1$ must allow negative and eight inner pin patterns allow a negative among the pair. For exclusivity those outer positions must be pinned negative and five inner patterns force at least one negative. Every assignment has a unique score. The projected score classes overlap exactly on the middle column. Opposite pins prevent a shared assignment, and otherwise $u$ jointly free positions give $2^u$ shared assignments. Thus there are $4^{m+1}$ incidences and $7^{m+1}$ overlapping ordered pairs of originals including the diagonal.

Full profiles can still distinguish every assignment. Use the [finite placement criterion](2027-01-01-morning-review.md#1-quantifiers-and-finite-tests) and pair each nonunit row with its new position's unit, reserving $x$. The binary pair on $a$ has no shared private position. It cannot be placed on $z_1$, which occurs in larger rows. The remaining binary pair must use $z_1$ and its unit. At every greater width an unused nonincident unit introduces one extra private position shared with its outside clause. Already used units are unavailable. These facts force the incident pairs even under the local criterion. The two signs give $2^i$ versus $2^i-1$ successful totals at a width-$(i+1)$ pair. One diagnostic excludes all other assignments simultaneously. Either closure restricted to these keys therefore recovers the family itself.

At every size the [general classification](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still partitions completed models and accepted addition-only RUP refutations by verdict and optimum. Keep empty premises and omit the terminal empty proof line. Projection covers all originals by completeness. The projected sets overlap precisely for multiple attained scores, and the full score set with verdict restores disjointness. The new result concerns completed models only. Substitution of a matching tree preserves the observed score, while variable rows, maps, wiring, units, masks and proof histories remain data. No unrestricted impossibility or discovery result follows.

## 5. Independent review

[P01-01](2027-01-02-P01-01-path.md) and [Q02-01](2027-01-02-Q02-01-exceptions.md) correctly unpack the charge and the last arrival in the previous proofs. All 240 and 832 submitted local values agree with independent certificates, with respectively 53 and 37 successes. Strictly there are 28 and five. There are 924 submitted cases in the theorem's domain. The other cases include an isolated private unit or $m=1$. The argument for a first mixed node specifically needs a core binary. With $m=1$ the first high node can combine a core binary and a fresh unit.

The [audit](../../experiments/results/cnf-opus-jan02-dawn-review/) checks 140 explicit trees on 69,886 partial inputs and 1,077 exclusions over 1,217,531 nonempty subsets, including the 42 ends. Local exclusions suffice for both rules. It also checks the intermediate path claims on 14 witnesses, independently counts minimum deletions in the 104 exterior orbits and checks the exceptional sets on 37 witnesses. These are individual certificates. No assertion about a universal minimum deletion count is inferred from which trees were selected. The [external watch](../pequalnp-watch.md) records the source checks.

~~~sh
python3 -B -m experiments.results.cnf-opus-jan02-dawn-review.audit
python3 -B -m experiments.results.cnf-opus-jan02-dawn-review.lift
~~~
