# December 28, 2026 at 08:00 Berlin · Prefixes without the final proof line

**Lemma Q is false.** Three symbols suffice for a chosen binary tree of every normalized record set immediately before a verified final empty clause. This bound holds for every positive leaf cap and every fan-in cap of at least two. Three are necessary for a **common vocabulary** at fan-in two and one clause per leaf. Two explicit prefixes force incompatible choices for the second symbol, at every arity $d\ge3$. The argument leaves open whether a single prefix can require three symbols on its own.

## Which objects are classified?

Use the [04:00 conventions](2026-12-28-early-review.md). All records are fixed, unordered clauses of an already checked addition-only RUP refutation. Omit only the first accepted empty **proof line** and anything after it, then normalize the remaining premises and earlier lines. An empty **premise** remains. Merely subtracting the empty clause after merging roles would fail for the premise $\square$ and the single line $\square$.

A label and an arity specify one unit-propagation table up to signed renaming. Arity, tree and signed wiring are given separately. A node exposes all variables shared with the exterior and may expose more of its support. Keep the alignment when substituting a table into a fixed context. This equivalence preserves the response at every partial assignment of that interface. It does not preserve the history of the records or whether the checker has already accepted an empty line.

## Three symbols suffice

The check of the last line witnesses a unit-propagation conflict without assumptions. Consider any such trace. Take its distinct reason clauses in order, followed by its conflicting clause. In the case of an empty premise the latter can be the first record.

**Invariant.** In every non-conflicting initial segment of the trace, all variables occurring in the reason clauses have already been assigned. Every new reason has one new literal. All its other literals were already false. Thus the segment forces the whole assignment on its support. A partial assignment consistent with those forced values gives the same completed values by the same reasons. Any disagreement gives a conflict no later than the first inconsistent step.

Group singleton clauses in that order by successive binary joins, then attach the unused records in any order. Expose full support except at the root, whose interface is empty. This grouping need not be the proof-line order. Each node has a table in the following list.

| Symbol | Table at arity $d$ | Where it occurs |
|---|---|---|
| $C$ | One positive clause on $d$ variables | Every leaf, after aligning signs. Also the conflicting root at $d=0$ |
| $F$ | All $d$ variables forced true | A consistent reason segment, with the forced signs aligned |
| $B$ | Constant conflict | From the conflicting step onward, including joins with unused records |

Use $C$ for conflict at arity zero and for the forced table at arity one. The descriptions are otherwise distinct. At positive arity $B$ alone conflicts on the empty assignment. At arity at least two $F$ forces everything there while $C$ forces nothing. Thus the symbols give disjoint, exhaustive table classes on the chosen trees. For the upper bound we have exhibited a single interpretation across all arities and all proofs. This refutes Q even if its arity may grow with the proposed bound. With unrestricted fan-in a flat tree still uses just $C$.

## Two examples force three symbols together

Fix $d\ge3$, $N=2^d$, and all $N$ possible full signed clauses on the same $d$ variables. Each excludes a distinct total assignment. Add the following special premises, using the single proof line $\square$ in each case.

* **A** adds $(x_1)$ and $(\neg x_1)$.
* **B** adds $S_i=(\neg x_1\lor\cdots\lor\neg x_{i-1}\lor x_i)$ for $1\le i<d$. The first clause is $(x_1)$. These premises force the first $d-1$ variables true, leaving opposite units on the last variable among the full clauses.

Only the premises appear in these two prefixes. In B the special premises exclude disjoint sets of sizes $N/2,N/4,\ldots,2$. Together they exclude $N-2$ assignments. Without the first unit they exclude $N/2-2$.

Consider **any** binary tree with singleton leaves. Any node containing some but not all full clauses must expose exactly the $d$ variables. Call such a node mixed for this argument. Let $k$ count the total assignments reporting conflict there. This is the size of the union of the excluded sets, invariant under signed renamings. Each full leaf has $k=1$. Every internal mixed node has $k\ge2$ because it has either two distinct full clauses or a special premise.

Suppose two labels served both trees. All internal mixed nodes in both trees would have a **common** count $K$. At the lowest common ancestor of the full leaves, both children are mixed and one contains at least $N/2$ full clauses. Thus $K\ge N/2$. In any subtree containing an internal mixed node, a lowest such node combines either two full leaves or one full leaf with a subtree of special premises. Two leaves would give only two conflicts, fewer than $N/2$.

* In A a full leaf combined with special premises gives $K\in\{N/2,N/2+1,N\}$.
* In B a full leaf combined with special premises gives $K\le N-1$. If its subtree omits $(x_1)$ it gives at most $N/2-1$. Thus every internal mixed node in B must contain the unique $(x_1)$ leaf. At the lowest common ancestor of the full leaves, at least one child lacks that unit. It must be a singleton full leaf. The other contains $N-1$ full leaves. Hence $K=N-1$.

These requirements are incompatible for $d\ge3$. The lower bound allows arbitrary optional exposures, signed alignments and interpretation at other arities. It fixes the two prefixes. It does not require three labels for every proof of either original.

## Selecting one proof per original changes the bound

Suppose redundant RUP lines are allowed, all lines use only original variables and the choice need not commute with symmetries. With a fixed fan-in cap $D\ge2$ and a fixed leaf cap $L\ge1$, **exactly two** symbols suffice in the worst case if one may select a proof as well as a tree per unsatisfiable original.

For the upper bound, the prefix already conflicts, so both unit lines on any one original variable are valid just before the final empty line. Their presence does not affect validity. A representative containing both has a pair of opposed records even after normalization. Group those singletons first, then attach the other singleton records. Every join conflicts. The clause and constant-conflict symbols suffice. A variable-free unsatisfiable original has an empty premise, handled by $C_0$ alone.

For necessity, [J28-02 Theorem 2](2026-12-28-J28-02-symbols.md) applies unchanged to A without the terminal line. For clarity, take $N=2^d>L$ and consider the lowest common ancestor of all leaves holding full clauses. Its children each contain fewer than $N$ full clauses, and one contains at least $N/D$. Take this child. If one symbol sufficed, every descendant containing a full clause would have the same total conflict count at arity $d$. It is at least $N/D$. Hence each of at least $N/(DL)$ leaves containing a full clause there would need a clause excluding at least $N/(DL)$ assignments. Its width is at most $\lfloor\log_2(DL)\rfloor$. For fixed caps the number of such distinct clauses grows at most polynomially in $d$, whereas the required number of leaves grows exponentially. Normalization prevents sharing such a record across leaves. This argument uses the original variable universe and makes no demand on the choice of proof.

## Independent checks

The [verifier](../../experiments/results/cnf-opus-dec28-morning-review/prefix.py) reproduced its [output](../../experiments/results/cnf-opus-dec28-morning-review/prefix.json) twice. For $d=3$ each prefix has ten distinct records. We counted all $17!!=34,459,425$ unordered binary trees per prefix by partitioning the leaf set into two children and counting each split once. We compared the conflict counts with the actual table on every cut that separates full clauses. Filtering for counts in $\{1,K\}$ at those cuts gives the following necessary conditions. Other cuts and full table equality could only remove candidates.

| Prefix | $K=4$ | $K=5$ | $K=7$ | $K=8$ |
|---|---:|---:|---:|---:|
| A | 576 | 576 | 0 | 40,320 |
| B | 0 | 0 | 1,440 | 0 |

All other counts fail. On the archived proof **random3__164_15**, the existing J28-03 trace has 52 forced variables and one final conflict among 9,721 prefix records. The remaining 9,668 records come after the conflict in this grouping. We replayed the reason invariant. No large truth table or new proof was required.

## A second gap in J28-04 · Which orders do observers distinguish?

For the [J28-04 family](2026-12-28-J28-04-order.md), including rejected permutations, the proposed key is exact for every $m\ge2$. The submission proved sufficiency but checked separation for all keys only at $m=2$. Here are $3m+3$ contexts proving necessity. Write $X$ for all positive $x_i$ units and $X_{-i}$ for that set without $x_i$. The status of $y_2$ is missing, supported by earlier $y_1$, or unsupported, always relative to the first $\square$.

| Premises supplied to the checker | Information recovered from acceptance |
|---|---|
| $X_{-i}$ and $y_2$ | Whether $x_i$ precedes $\square$ |
| $X$, then a separate test with $X$ and $y_1$ | Supported accepts twice, unsupported rejects then accepts, missing rejects twice |
| $X$ and $(\neg y_1\lor y_2)$ | When $y_2$ is missing, whether $y_1$ precedes $\square$ |
| $X_{-i}$, $y_2$ and $(\neg y_1\lor x_i)$ | When $y_2$ is unsupported and $x_i$ missing, whether $y_1$ precedes $\square$ |
| $X_{-i}$ and $(\neg x_i\lor y_1)$ | When $y_2$ is unsupported and $x_i$ precedes $\square$, whether $x_i$ precedes $y_2$ |

To check the tests, each positive $x_i$ or $y_1$ line is always valid, but its pair of defining clauses alone never propagates the unit from an empty assignment. In the first four tests the final two premises of the family conflict exactly when all $x_i$ and $y_2$ have been supplied, written or propagated. The linking clause can supply the one missing value only if its antecedent is present. In the last test the assumption $\neg y_2$ satisfies the final pair. It exposes the conflict on $b_2$ exactly when the link has forced $y_1$ from the earlier $x_i$. If that test passes, all required units are present by the empty line. These observations recover each field of the key, including the case where the $y_1$ bit is irrelevant.

This proves $2^{m+1}+2\cdot3^m$ named classes and $(m+1)(m+4)$ classes modulo permutations of the $x_i$. For the named count, the missing and supported cases give $2^{m+1}$ and $2^m$. In the unsupported case each $x_i$ can be before $y_2$, between it and the empty clause, or later. This gives $2\cdot3^m-2^m$ keys after dropping the irrelevant bit when all $x_i$ precede the empty clause. For the count modulo permutations, the missing and supported cases give $2(m+1)$ and $m+1$. The unsupported case has $j+1$ choices for the number of earlier $x_i$ among $j$ preceding the empty line, with two choices for the $y_1$ bit except at $j=m$. This gives $(m+1)^2$. The checks separated 26, 70, 194 and 550 keys for $m=2,3,4,5$, using every ordering for the first two and one per key for the others. All **accepted** permutations still give one observation class.

## Review through `0a713cff3`

All five J28 outputs reproduced byte for byte. J28-06 is a written synthesis.

| Submission | Decision |
|---|---|
| [J28-01](2026-12-28-J28-01-orbits.md) | Accept the grouping and orbit counts. A singleton orbit does retain the tree. Prime divisibility uses the induced permutation group on records. |
| [J28-02](2026-12-28-J28-02-symbols.md) | Accept the two-symbol bound for completed records even when choosing one refutation per original over its own variables. The short-clause count uses distinct normalized records and cannot be carried across extra variables unchanged. |
| [J28-03](2026-12-28-J28-03-final.md) | Keep the distinction between root and internal nodes. Correct the role of an empty premise. The 26-record example is inclusion-minimal. A smaller core elsewhere is possible. Q is refuted above. |
| [J28-04](2026-12-28-J28-04-order.md) | Accept the ordered counts and complete the observer separation argument above. Use positive units only for the restricted observer. |
| [J28-05](2026-12-28-J28-05-names.md) | Accept the block criterion for a tree partitioning its records. Alignment additionally requires an equivariant choice of interfaces and pointwise signed fixation by each stabilizer. |
| [J28-06](2026-12-28-J28-06-reconciliation.md) | Accept factorization. A fixed set of clauses need not admit a fixed ordering. An added weakening may already be a premise. The original does not always have several record sets. |

**Projection.** A total labelling of all witnesses gives disjoint sets of originals exactly when it is constant on the witnesses of each original. The [star](2026-12-28-midnight-review.md) and J28-04 give overlaps on the SAT and UNSAT sides for labels retaining witness or ordered proof identity up to symmetry. The three symbols here describe local tables in one chosen grouping per supplied prefix. They do not encode the supplied proof, its order, or the tree. The choice of grouping need not respect the original's symmetries. No statement about proof discovery or running time follows.

**Reproduction**

```sh
set -eo pipefail
python3 -B -m experiments.results.cnf-opus-dec28-morning-review.prefix |
  diff -u experiments/results/cnf-opus-dec28-morning-review/prefix.json -
```

[Queue](../../todo.md) · [Sources](../pequalnp-watch.md)
