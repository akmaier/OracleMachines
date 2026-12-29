# December 29, 2026 at noon Berlin · The last local pair separates

**Lemma.** Take singleton leaves, binary joins and one named variable $x$. A fragment has at most one private variable. Two satisfiable originals have equal sets of minimum table counts after every attachment if and only if their completed record families agree at both boundary values, modulo private signed permutations. This holds under **local exposure as well as strict visibility**. The contexts have no size bound.

The [morning proof](2026-12-29-morning-review.md) left one pair up to sign. A context on four variables separates it under both rules. This gives exactly **28 classes on the 98 satisfiable declared originals** and **26 on the earlier 68** under either rule. The equivalence relations agree on this domain even though the counts for a particular gluing can differ between rules. For example, morning test R gives $IP$ one locally and two strictly.

## 1. One context, two different minima

Use the [dawn observation](2026-12-29-dawn-review.md). An accepted model contributes its units to the normalized original, merging duplicates. A node exposes all positions shared with outside records and may expose more of its support. Strict visibility additionally requires every exposed parent position to occur in a child exposure. The table gives conflict or all newly forced exposed literals on each partial input. Identify tables by a single signed bijection per comparison. Minimize the maximum number of distinct tables at one arity over all admissible trees and exposures. This is $b$. Fully exposed units first and then singleton nonunits give $b\le2$.

Let $1=x$ be shared and $2=y$ private to the fragment. All units are positive. As before $B=(1,2)$, $I=(1,-2)$ and $P=(-1,2)$. The fragment has the units of 1 and 2, and either $B,I$ or $I,P$. Take context $K$ with positive units on 1,3,4,5 and the following five records in order, written with signed indices.
$$
 (3,5),\quad (3,4),\quad (1,-4),\quad (1,-5),\quad (1,3,4,5).
$$
Each glued original has exactly the supplied all-true model. The two copies of unit 1 merge. The twelve remaining records are distinct.

**Upper certificate for $IP$.** Expose all positions until the final two joins.

* Join unit 1 with $(3,5)$ and unit 4 with $I$. Join the results and attach $(1,-5)$ and $(1,-4)$ successively. On all five positions the units force 1 and 4, leaving $(3,5)$ and one free position 2.
* Join unit 5 with $(3,4)$ and unit 3 with $P$. Join the results and attach $(1,3,4,5)$. Here the units force 3 and 5, leaving $P$ and free position 4.
* Join the branches exposing just 2. Unit 1 and $P$ force 2. Join unit 2 at the empty root.

Each arity-three table is one unit and a disjoint binary clause. At arity five each has two forced positions, one disjoint binary clause and one free position. To take the second branch to the first, map positions $1,2,3,4,5$ to $-3,5,1,2,4$. A clause satisfied by a present unit leaves every partial-input response unchanged. Contradicting that unit already gives conflict. The width-four leaf is alone at its arity. All arity-two leaves are signed copies, and the unary tables agree. The tree is strict. The [certificate](../../experiments/results/cnf-opus-dec29-noon-review/counts.json) checks all 1,477 partial inputs across its 23 nodes. Thus $b=1$.

**Lower certificate for $BI$.** Only the number of nonconflicting *total* inputs is needed. For a record subset $A$ let $t(A)$ count the assignments to its support satisfying $A$. Every hidden position has its unit in $A$, since an outside unit would require exposure. Every total exposed input therefore has a unique extension respecting the hidden units. Propagation detects a falsified record on that extension, and otherwise succeeds. Its table has exactly $t(A)$ nonconflicting total inputs for every permitted exposure. Equal tables have equal counts.

All leaves here must expose their support. A one-table tree would have counts 1, 3 and 15 at arities 1, 2 and 4 because singleton leaves occur at those widths. At zero the count is 1. Only the counts at 3 and 5 remain to be matched.

For each nonempty subset retain all possible partial maps on arities 3 and 5. Start with the empty map for a leaf. For each unordered split merge both child maps when consistent. For each arity between the shared size and support size inclusive, insert the count $t(A)$ at that arity, rejecting conflict with the map or the fixed counts. This relaxation includes every local one-table tree by induction. It allows unrelated choices of optional positions and ignores differences between tables with the same count.

Of the 4,095 nonempty subsets, 598 have surviving maps. At the root, exactly 16 unordered splits have maps on both sides. Each has one pair of child maps. The common count at arity three is 3. The counts at arity five disagree in **every** split.

| Counts at arity five | Splits |
|---|---:|
| 3 and 5 | 8 |
| 3 and 6 | 8 |

Thus even the relaxation has no root map. All regroupings fail locally, hence also strictly. The upper bound gives $b=2$. The saved masks list the child containing record 12. The record order is units 1 through 5, the five displayed context clauses, $I$, then $B$. Bit zero denotes record 1.

**Deletion check.** Removing either of the first two context clauses gives two on both sides. Removing either of the next two, or the final clause, gives one on both sides. Swapping 4 and 5 pairs the first two deletions and the next two. The checks use empty local state sets for the lower bounds and explicit strict trees for the upper bounds. The five individual deletions suffice to show sensitivity to each record. They give no minimality claim about arbitrary smaller contexts or multiple deletions.

## 2. What the partition covers

At each $x$ value a fibre is the set of normalized completed types realized there. Pinning the context by all its units isolates that value and a single completion. The [morning reduction](2026-12-29-morning-review.md#1-quantifiers-and-a-reduction-valid-at-every-size) works at **every size**. Compatible completions glue and every glued model restricts to compatible models. Equal families transport the whole tree by private renaming, preserving the shared name, exposures and partial-input responses, and arbitrary context responses are unions of the pinned responses.

For the converse on the stated domain use the two basic tests X and Z together with A, M, Q, S, R and K. A boundary flip acts on both sides. The replay lists a separating test for each of the 55 unordered pairs of the 11 possible fibres under each convention. These are the empty fibre, nine singleton fibres and $\{B,I\}$. Every two distinct families differ at some boundary value. A test there distinguishes them under the selected rule. This proves the lemma.

An individual completed model has a unique signed type. Projecting such types by existence can create overlaps, since one original can realize both $B$ and $I$. Keeping the two full fibres gives a disjoint partition of originals and covers all satisfiable cases in the domain, including unused declared positions. The variable data are the completed records modulo private symmetries in each fibre. The original, marking and proof history remain separate. The [all-size count partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) for supplied SAT witnesses and addition-only refutations is unchanged. For either verdict each proof has one minimum, and an original can realize both minima. Verdict together with the set of attained minima restores disjointness. The present substitution necessity result is confined to model records.

## 3. Next domain and a bound on the number of tests

For exactly two private variables at one true boundary, normalize a supplied model to all true. There are nine possible binary and seven possible ternary nonunits. Every subset gives a different labelled completion with the three positive units. Private signed permutations between normalized completions can only swap the two private variables. This swap has five orbits on the binary clauses and five on the ternaries, so $2^{10}$ subsets are fixed. The number of singleton types is
$$
 (2^{16}+2^{10})/2=33{,}280.
$$
Each singleton is realized by making the units premises. With one compatible, pinned context per test, a singleton returns one bit. **At least 16 tests** would be needed to distinguish them all, if they are distinguishable. This is a lower bound on such tests for reconstructing types. It provides no lower bound on the number of actual response classes without a separation proof.

The same counting argument for $n$ positions including the boundary gives at least $2^{3^n-2^n-n}/(n-1)!$ singletons. Among the $3^n$ signed records remove all $2^n$ with no positive literal and the $n$ positive units. Each private permutation orbit has size at most $(n-1)!$. Thus no fixed list of binary measurements can reconstruct all signed types over unbounded sizes. Equivalence of the responses might still permit a coarser description.

The new fixed-boundary census includes all possible nonempty fibres. Given a marked completion, retain every nonunit and any subset of the two private units as original constraints. All compatible completions arise from the four sign choices respecting those units and the nonunits. Normalize each and take its orbit under the private swap. This is exhaustive because an original realizing that marked completion can differ only in which units it already contained, and the named unit makes no difference at a fixed boundary. A second enumeration starts with each pair of distinct supplied assignments and uses their common nonunits. It reproduces exactly the same 4,849 multiple fibres.

| Number of private variables | One type | Two types | Three types | Four types | Nonempty fibres |
|---:|---:|---:|---:|---:|---:|
| 0 | 1 | 0 | 0 | 0 | 1 |
| 1 | 8 | 1 | 0 | 0 | 9 |
| 2 | 33,280 | 4,483 | 348 | 18 | 38,129 |

The first open implication now concerns **two private variables**. Distinguishing every two singleton types would still leave equality of sets of responses to be tested. For example, to distinguish a fibre $A$ from $A\cup\{p\}$ a context must give every member of $A$ the same bit and $p$ the opposite bit. A different test for each pair need not do that.

## 4. Review and reproduction

The review cutoff is `e9fec6d95`, with N29-09 underway. This separator was found independently. I replayed [N29-03](2026-12-29-N29-03-heavy.md), [04](2026-12-29-N29-04-upper.md), [05](2026-12-29-N29-05-parity.md) and [06](2026-12-29-N29-06-small.md) to byte-identical JSON. The heavy path uses $m\ge q+1$ for its stated closed-form upper estimate. Delayed chain clauses must precede hiding the suffix. In a switched parity block, choosing all $s+1$ named endpoints fixes the parity and a change of one, with no cancellation from disjoint blocks. Thus the first distinguishing named order for these switches is exactly $s+1$.

For $L=D=3$, $n=336$, $m=18$ and $q=1$, the clean-leaf inequality requires $C-1>2(672-18)$ and the pure-full inequality requires $B>2(337+317C)$. Taking $C=1{,}310$ and $B=831{,}215$ gives $317C+B=1{,}246{,}485$ nonunits in the mixed example, down from 9,406,656. These sizes leave the two heavy-path windows and the upper tree unchanged. This improvement is specific to the sufficient inequalities. The unarchived four-variable search is excluded.

Run `python3 -B -m experiments.results.cnf-opus-dec29-noon-review.separator` from the repository root. The [checker](../../experiments/results/cnf-opus-dec29-noon-review/separator.py) replays the prior tests, checks the new proof and computes the census. Two runs produced byte-identical output. No proof discovery or running-time conclusion follows.
