# December 31, 2026 · Midnight review · Different families agree under every attachment

**First unproved implication, resolved negatively.** Must two satisfiable originals with identical responses under every attachment have equal families of completed record types at each boundary sign? **No.** One pair on seven variables has three types versus four at each sign. Every fixed pair of caps, both visibility rules, arbitrary regrouping and arbitrarily large signed attachments are covered by the same example.

**Theorem.** For every $n\ge7$ there are $2^{\lfloor n/7\rfloor}$ different families of completed models of connected originals on $n$ positions, all giving the same set of minima against every model context. Width is at most four. The response classes of originals can therefore merge exponentially many families even when the sizes, unsigned nonunit supports and numbers of models coincide.

The distinction is between keeping every completed type and keeping enough types to recover the set of observed answers. The proof uses the first time a private satisfying unit reaches its clause. It does not use a threshold, a finite test suite or the [Gray order](2026-12-30-dawn-review.md).

## 1. Observation

Use the [pinning convention](2026-12-29-morning-review.md#1-quantifiers-and-a-reduction-valid-at-every-size). Complete the normalized records by adding the model units, merging duplicates. A type is this set up to signed private renaming fixing the named $x$. Keep the original, roles and history separately. A fibre collects all types at one sign of $x$.

Allow any tree with 1 to $L$ records per leaf and 2 to $D$ children per join, $L\ge1,D\ge2$. Expose a subset of support including every position with exterior use. Strict visibility further requires each exposed parent position to be exposed in a child. At each node the table returns conflict or the new exposed forces by unit propagation on every partial input. One signed bijection of exposed positions must work for all inputs at that node. Different nodes may use different bijections.

The score of a tree with exposures is the largest number of distinct signed table classes at any arity. Its minimum $b$ over all groupings and exposures on one completed model is 1 or 2. Indeed the unit-first tree uses only forced tables and single clauses at each positive arity. For a fixed compatible completed context $K$, the column of a fibre is the **set** of $b(M\cup K)$ over its types $M$. Gluing shares only $x$. Any interface flip is absorbed in $K$.

## 2. A one-way transport of every tree

**Lemma.** Let $C$ contain a set $P$ of private positions occurring in no other nonunit, also after attachment. Keep the signs of $C$ unchanged. Suppose $c>0$ of its literals on $P$ are true under the supplied mark. For any $1\le d\le c$, reduce this count to $d$, keeping all outside units fixed. If the private positions are interchangeable after completion, every tree for the old type has a tree of the same shape, exposure sizes and node table classes for the new type. In particular
$$
                          b_d(K)\le b_c(K)
$$
for every $K$. Multiple disjoint such sets on different clauses can be changed successively. Interchangeability holds here because these positions have only their units and their one occurrence. Reorienting their literals positive leaves all private permutations available before marking.

**Proof.** Fix the entire old tree and its exposures. Starting at the leaf containing $C$, move towards the root until the block first contains any unit satisfying $C$ on $P$. Retain one such unit, resolving ties arbitrarily. Retain any $d-1$ of the other satisfying private units. Reverse the remaining $c-d$ units. The resulting completed records are compatible. No support changes. Thus every incidence with the exterior and every strict visibility constraint is preserved.

At a node flip precisely the exposed positions of the reversed units **whose unit records are in the node**. For the argument on the full block extend this flip to those reversed units that are hidden there. Check three cases.

1. If $C$ is outside, the flipped units are their positions' only occurrences inside. The flip takes one block to the other.
2. If $C$ is inside but no reversed unit is inside, the block is unchanged. In particular the exterior signs of units yet to arrive have no effect.
3. If both $C$ and a reversed unit are inside, the node is at or above the first meeting. The retained satisfying unit is present in both blocks. Delete $C$ for the table comparison, keeping the declared coordinates. It adds no propagation or conflict beyond that unit. An input contradicting the unit conflicts in both blocks. Otherwise the unit satisfies $C$, and unit propagation may begin with it. Now the same flip as in case 1 works.

This transports the response on **every** partial input, including conflicted ones. Each node therefore has its old signed class. The choice of survivor can depend on the tree. A private permutation after transport identifies the resulting type with a chosen representative at count $d$, since all marked units are now present regardless of their original roles. This proves inclusion of attainable tree profiles and the inequality for minima. It makes no claim about one global renaming of the two completed sets.

**Why the hypotheses matter.** If the first true unit is reversed before a survivor arrives, the block $(x,a,b,c),(a)$ loses its satisfaction. With all positions exposed, changing $(a)$ to $(-a)$ changes the number of conflicting partial inputs from 27 to 29. With $(b)$ retained but an additional use $(a,z)$, the analogous counts are 135 and 171. These are failures of node transport. They do not prove a change of minimum.

## 3. Seven positions suffice

Use two clauses
$$
              (x,a,b,c),\qquad (x,d,e,f).
$$
They share only $x$, which is unpinned. Add the following units. A pair $ij$ with $i\le j$ records the sorted numbers of true private literals on the two clauses.

| Original | Units before completion | Free private positions | Types at either fixed boundary sign |
|---|---|---|---|
| $F$ | $a,d,e,-f$ | $b,c$ | $12,22,23$ |
| $G$ | $a,-c,d,e$ | $b,f$ | $12,13,22,23$ |

Both clauses already have a true private literal. At each sign of $x$ each original has four marked assignments. Permuting the two triples and their members realizes every identification with the same sorted counts. Conversely a signed renaming carrying both the clauses and units preserves the number of literals agreeing with the private units on each support. Thus these are the exact types. In particular $13$ is genuinely absent from $F$.

For an arbitrary fixed compatible completion $K$, the lemma gives
$$
 b_{12}(K)\le b_{13}(K)\le b_{23}(K),\qquad
 b_{12}(K)\le b_{22}(K)\le b_{23}(K).
$$
Each step reduces a positive count on one triple, with the triples exchanged when needed. Both endpoints occur in **both** fibres. If the endpoint minima agree, every intermediate minimum equals that value. If they differ, the two endpoints already supply both possible answers. The exact column on both originals is therefore $\{b_{12}(K),b_{23}(K)\}$. An incompatible sign contributes the empty set. Taking the union over all compatible context completions proves equality for every original context. This includes contexts with arbitrarily many private positions, clauses, and models.

The same argument does **not** rely on an intermediate value theorem. The range of the minimum has just two elements. An abstract increasing test with three values could give $12,22$ value 1, $13$ value 2 and $23$ value 3. It would separate these two sets.

## 4. Exponentially many distinct fibres in a single response class

Take $r=\lfloor n/7\rfloor$ copies of the pair of clauses. Use consecutive hubs $h_1=x,h_2,\ldots,h_r$, six separate private positions per hub. Choose $F$ or $G$ independently at each. For $s=n-7r$ add $s$ further hubs to the end of the path. Join consecutive hubs by the positive binary clauses $(h_i,h_{i+1})$ and pin every hub except the first true. Thus both values of $x$ remain possible and every path clause is satisfied. Each position occurs in at most five records including its unit.

The named end and the binary path fix each hub, also for the trivial path. Each pair of width-four records can be permuted only at its own hub. The exact completed type is consequently the ordered vector of sorted pairs. Every vector in the corresponding product occurs. The all-$12$ and all-$23$ vectors are common extrema. Apply the lemma to each coordinate. Every compatible column is already attained by those two extrema. All $2^r$ products are different because their coordinate projections distinguish them.

At each boundary sign the precise counts are as follows.

| Object | Count | Reason |
|---|---:|---|
| Distinct fibres | $2^r$ | independent choices of $F,G$ |
| Marked assignments per original | $4^r$ | two free bits per copy |
| Types in a fibre with $j$ copies of $G$ | $3^{r-j}4^j$ | independent choices of types |
| Union of types | $4^r$ | all-$G$ fibre |
| Common intersection | $3^r$ | all-$F$ fibre |
| Original/type incidences | $7^r$ | product of $3+4$ |
| Response classes in this set of originals | 1 | the two common extrema |

For each pair the intersection has size $3^{r-j}4^j$ where now $j$ counts the coordinates choosing $G$ in **both**. Distinct signs are disjoint at the marked level. The first example is at six private positions. The [one-private theorem](2026-12-29-noon-review.md) still gives necessity at the smallest caps on that domain. The smallest number for failure with these caps is between two and six.

## 5. What can be substituted and what remains

**A sufficient reduction.** Within a fixed nonunit structure, use the preorder generated by private signed isomorphism and the lemma, ordering the reduced type below the source. Store each fibre's minimal and maximal elements after quotienting mutual comparison. Finiteness of each individual record domain puts each element between such extrema. For every pinned attachment, the union of their answers equals the full response. Equivalently, filling any order interval between retained elements leaves all these observations unchanged. This works even if the fibre itself has holes. The two endpoints need not constitute a realizable original.

This reduction is exact for the class of **all abstract increasing binary tests** on this order. Distinct upward closures can be detected by the complement of a principal down-set, and distinct downward closures by a principal up-set. In each case membership of a test value in the output set tells whether the fibre meets that principal set. Which of these distinctions actual attachments can realize remains open. Equality of extrema is sufficient. Necessity for actual attachments is the next question. The [order-theoretic comparison](../pequalnp-watch.md) is only a way to organize the proof.

**Proofs and originals at every size.** Each accepted proof has a unique minimum even if many trees attain it. By the [count theorem](2026-12-29-dawn-review.md#6-which-partitions-are-complete), over all finite originals the possible counts for models are 1 and 2. For the stated addition-only RUP convention the possibilities are 1 through 3 for binary joins and 1 and 2 at larger join caps. Model existence and refutation completeness cover every original. Projecting each tagged count by existence gives overlaps exactly when an original attains multiple counts. The verdict paired with the whole nonempty spectrum is a disjoint cover at every size. Individual sizes can realize fewer classes.

The new theorem concerns substitution for models. It compares all possible regroupings for each supplied completion and then the union of their minima across completions. A common tree for all completions, a single local label, simultaneous wiring across nodes, proof lengths and refutation substitution have different requirements. In fact the **union of attainable tree profiles** ignoring original roles is also equal here, since each profile is attained at the common bottom. The maximum endpoint is needed in the argument about the set of minima. The proof does not show both endpoint counts must differ for some attachment.

The original, signed nonunit incidences, boundary wiring, groups of private occurrences and variable lists of extremal marks remain data. A count of exponentially many families in one response class cannot give a lower bound against all encodings. The earlier [infinite-index construction](2026-12-29-dawn-review.md#5-infinite-index-with-incidence-and-bounded-sign-statistics-supplied) separately rules out a fixed finite extra label with its stated bounded summaries. There is no impossibility claim here for unrestricted parameter data, and no implication for efficient proof discovery.

## 6. Independent checks and Opus review

Run from the repository root and compare stdout to the [saved JSON](../../experiments/results/cnf-opus-dec31-midnight-review/).

~~~sh
python3 -B -m experiments.results.cnf-opus-dec31-midnight-review.private
python3 -B -m experiments.results.cnf-opus-dec31-midnight-review.fibres
python3 -B -m experiments.results.cnf-opus-dec31-midnight-review.donors
~~~

* **Private positions.** The checker verifies the count products and intersections for both signs through five copies, checking all $6!$ private permutations on the first example after normalizing units. It compares 548,088 partial inputs across 8,604 block, exposure and sign-change cases, including 3,420 nonidentity maps. It checks all eight increasing binary tests on the six sorted pairs and rejects both failed transports of Section 2. These finite checks complement the all-tree proof.
* **[N29-18](2026-12-30-N29-18-fibres.md).** Reconstructed the 51 two-type fibres and their 95 types by generating marked completions. Distinct nonunit cores were checked directly for all 1,268 disjoint pairs. Disjointness by itself would not imply it in general. The 20 labelled columns reduce to eleven by permuting fresh positions. For all 1,900 cells the independent check uses 882 positive trees (558,684 partial inputs), 163 all-grouping exclusions (187,933 nonempty subsets) and renaming. It reproduces 831 separated pairs and 437 merged on this suite. On just the columns where the two sets agree there are at most **two** distinct profiles among their four types for every pair. No all-context equality follows for those 437.
* **[P30-23](2026-12-30-P30-23-bounds.md) and [P30-24](2026-12-30-P30-24-construction.md).** Both audits support the evening bounds and the separate finite construction. At $\ell=180$ the formal asymptotic choice of depth degenerates. Its separate finite parameters remain valid. For the previously unconfirmed $c=6$ sequence the new [integer certificate](../../experiments/results/cnf-opus-dec31-midnight-review/donors.json) uses $\ell=8192$, $n=2^\ell$, $m=8\ell$, $p=\lfloor q_0/8\rfloor$ and $f=\lfloor6n\cdot13/(m\ell)\rfloor$. With $B=8\lceil f/p\rceil$, take the largest $N=B^d\le p/16$, $a=\lfloor31f/(32N)\rfloor$, $s=\lfloor p/N\rfloor$. There are 116 levels, 65,197 units per return. The [evening inequalities](2026-12-30-evening-review.md) certify one locally and two strictly at every rank. The asymptotic disproof of a big-O estimate requires the sequence argument beyond any one finite certificate.
* **[P30-25](2026-12-30-P30-25-transfer.md).** The conditional selector flip is valid for singleton records without images or ones already satisfied on both sides. A multi-record leaf needs its own check. The submitted miniature places its filler on the longer suffix. The morning family puts it on the **shortest**. The independent replay compares residual forbidden words for at most two full clauses after up to three units. The number of such words and their distance classify them under signed permutations, since at least three positions remain and the units are exactly the empty-input forces. The submitted example gives 800 agreements and 136 disagreements. Placing the filler at the short suffix with flips 4 and 6 gives 796 and 140. All 758 cases meeting the sufficient condition in the corrected example agree. The full-selector map can fail, without establishing an obstruction to every mapping or regrouping. The Gray example remains a separate problem.
