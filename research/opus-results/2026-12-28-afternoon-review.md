# December 28, 2026 at 16:00 Berlin · A single prefix forces three at every fixed binary leaf cap

**Lemma R is false.** For every fixed $L\ge1$ there is a supplied prefix with $b=3$ under binary joins and leaves of up to $L$ records. The prefix may depend on $L$. Even the best grouping with arbitrary allowed exposures and a dictionary specific to that proof needs three classes at some arity. At $L=2$ a separate example needs only **19 records on five variables**. For every fixed $L$ one original has the exact spectrum $\{1,2,3\}$.

## What this classifies

Use the [noon definitions](2026-12-28-noon-review.md). Witnesses on an original $F$ are completed models with original roles retained, or accepted addition-only RUP refutations over the original variables. Keep line order for verification. The local observation of a refutation uses its normalized unordered premises and earlier lines **before** the first accepted empty proof line. An empty premise stays. The examples below use only the last line $\square$, except where redundant lines are explicitly added.

A node exposes at least the variables shared with the rest of the records, and at most its support. The local table reports conflict or new interface literals under each partial assignment. One signed bijection must align the whole table. Substitution with that alignment preserves these responses. Arity, wiring, grouping, origin of records and order of checking are separate data. The label does not determine the witness.

For a fixed prefix, $b$ is the least, over permitted trees and exposures, of the maximum number of signed table classes at any arity. Leaves partition the records. Each has between 1 and $L$ records. At the root we may expose nothing. The results for **supplied refutation prefixes** are now sharp.

| Fixed cap on children | Maximum of $b$ over prefixes | Minimum shared vocabulary across all prefixes |
|---|---:|---:|
| 2 | 3 | 3 |
| At least 3 | 2 | 3 |

The [morning](2026-12-28-morning-review.md) and [noon](2026-12-28-noon-review.md) reviews give the other bounds. With a ternary join one can combine the final reason and conflict with the preceding reasons before the forced and conflict tables collide at the same positive arity. This review closes the binary case. None of these bounds concerns the cost of finding a proof.

## A counting lemma that forces full exposure

At full exposure on $j$ variables write $K$ for the number of conflicting **total** inputs. Each clause excludes just the assignments falsifying it. Signed renaming preserves $K$. With every variable exposed the excluded sets grow by inclusion up the tree. In particular two comparable nodes on the same variables with the same count have the **same set**, as [L28-02](2026-12-28-L28-02-common.md) points out. No converse to invariance of $K$ is needed.

Take a base of clauses on $n$ variables and mark some base points as tests. Add distinct full clauses on $d>n$ variables, called outer records. For each test point add at least $r>2L$ full clauses, each excluding a different extension of the point. Assume $T=2^{d-n}\ge r$, there are more than $4L$ outer records, and there are more than $(L-1)$ times the number of base records. The last condition ensures a leaf containing only outer records.

Suppose two classes per arity suffice. A node containing some but fewer than all outer records exposes all $d$ variables. Call it mixed. A pure outer leaf has count at most $L$. At the lowest common ancestor of the outer leaves, both children are mixed and one contains more than $2L$ outer records. It follows that **all** mixed counts take only two values, a low one at most $L$ and a high one $K_*>2L$. Low nodes contain only outer records, since one base clause excludes at least $T$ points.

In each high child of the common ancestor choose a minimal high descendant, possibly the child itself. It has at most $L$ outer records. For a leaf this follows by size. At a join two low children together could exclude at most $2L$ points, so one child is a base-only subtree and the other is low. If the selected node contains base records $Q$ excluding $q$ of the $2^n$ base points, then
$$qT\le K_*\le qT+L.$$
Thus two selected nodes have equal $q$ and disjoint **records**, even if their excluded sets intersect.

Every test point is excluded by at least one selected $Q$. Otherwise its $r$ outer records exclude $r$ different extensions. A low child accounts for at most $L$. A high child excludes exactly the set of its selected descendant and can likewise account for at most $L$ extensions of that point. The two children cannot cover $r>2L$.

Consequently, if no disjoint pair of base subsets of equal exclusion count covers the tests, there is just one high child. A single selected $Q$ covers the tests. In our examples this forces a specified collection of more than $L$ base clauses. The selected node then cannot be a leaf, so $Q$ lies in its base-only child. **Every node of that child exposes its full support**, because all outer records are outside it.

## Construction for any fixed L

Choose an odd $n>\max(2,L)$ large enough that
$$m=n(L-1)+1 < 2^{\lfloor n/2\rfloor}.$$
Use the $n$ positive units and $m$ distinct length-$n$ clauses. One is $\kappa=(\neg x_1\lor\cdots\lor\neg x_n)$, excluding the all-ones point. The other $m-1$ exclude distinct points with at least two zeros. There are enough since $m\le2^n-n$. The tests are the all-ones point and the $n$ points with exactly one zero. Each is excluded by precisely one compulsory record, respectively $\kappa$ and the corresponding unit. These records already give a unit conflict.

Set $r=(L+1)^2$ and $d=n+\max(3,\lceil\log_2 r\rceil)$. Take $r$ different extensions per test. The $(n+1)r$ outer records exceed both $4L$ and $(n+m+1)(L-1)$, even allowing one extra base unit later.

If two disjoint $Q$ sets cover the tests, they split the units into groups of sizes $i$ and $n-i$. Units alone exclude $2^n-2^{n-i}$ and $2^n-2^i$ points. Their difference in absolute value is at least $2^{\lfloor n/2\rfloor}$ since $n$ is odd. The full base clauses can narrow this gap by at most $m$. Equal counts are impossible. The counting lemma therefore forces a fully exposed base subtree containing every unit and $\kappa$. Its count is $2^n$ at arity $n$ and the high outer count is $2^d$.

No leaf can mix outer and base records. It would have the high count and would have to cover every test, since its outer records cannot cover even one entire fiber of $T>L$ extensions. That would require all compulsory records. Among the base leaves at most $n(L-1)$ full base clauses can share a leaf with a unit. Thus at least one leaf has only length-$n$ clauses. It exposes all $n$ variables and its count is at most $L$.

Now descend within the fully exposed base subtree to the smallest node containing every compulsory record. It is internal. Each child misses a compulsory record, hence allows its corresponding test point. The child containing $\kappa$ exposes all $n$ variables, so its count must be the low one. It cannot contain a unit, which excludes $2^{n-1}>L$ points. The other child then holds all units. At the same arity it excludes exactly $2^n-1$ points because it lacks $\kappa$. This is a third count, a contradiction. The three-label upper bound proves equality.

## A 19-record example for L = 2

Use the four records $a=(x_1), b=(x_2), p=(x_1\lor x_2), z=(\neg x_1\lor\neg x_2)$ from [L28-01](2026-12-28-L28-01-pairs.md). For each of $11,01,10$ take the five extensions by suffixes $000,001,010,011,100$ and include the full five-variable clause falsified by each. Thus $r=5$ and $T=8$.

Covering the tests requires $a,b,z$. If disjoint subsets split the units, the one also containing $z$ excludes three points and the other excludes two, even with $p$. If the units stay together that side excludes at least three while the other excludes at most two. The counting lemma forces a fully exposed subtree on $\{a,b,z\}$ or all four records. No mixed leaf fits the low or high count. If $p$ is left outside the triple it is its own leaf and exposes both variables.

The independent [check](../../experiments/results/cnf-opus-dec28-afternoon-review/binary.py) enumerates unordered binary trees with one- or two-record leaves on each forced set. A subset can be a leaf if its size permits, or can split in every unordered way. At arity two record only the number of excluded points. All six trees on the triple, including the contribution from the separate $p$ leaf, give $\{1,3,4\}$. The 36 trees on all four give $\{1,3,4\}$, $\{2,3,4\}$ or $\{1,2,3,4\}$. Each forces at least three. This enumeration is of the forced base cases. The counting lemma covers all outer groupings and exposures.

**Why the padding matters.** Without the outer records, joining $a,b$, then $p$, then $z$ uses only two tables per arity when just the root exposes nothing. Both nonroot joins expose their entire support and force both values. Thus the original four-record example does not require hiding a variable at a consistent node. It needs relief only from the requirement to expose every node including the root.

## Projection onto original CNFs

At any fixed binary leaf cap take as the original the compulsory records and one outer clause, using all $d$ variables. The following three prefixes are all accepted. Insertions before the final empty line are legal because the original already has a unit conflict.

* **One.** Join the first $n-1$ units in a chain at full exposure. Attach the outer leaf, the last unit and $\kappa$ in that order. Expose the first $n+2$ variables, then the first $n+1$, then none. Only the unit leaves repeat an arity, and their tables agree.
* **Three.** Add every remaining record of the construction. The theorem applies.
* **Two.** Add also the opposite unit on the first variable. Join the opposite units first to obtain the two-label clause and conflict description. A pure outer leaf and a child of the common ancestor still have different counts at arity $d$ by the strict size inequalities above.

This proves that all three existential classes can intersect on a single original for **every** fixed binary leaf cap. The verdict and $b$ classify individual witnesses disjointly and exhaustively. On originals retain the verdict and the exact set of attained counts. This partitions all originals for that observation by completeness of the witness formats. It does not preserve proof identity or imply that two fragments with the same spectrum are interchangeable.

At every fixed binary leaf cap, the UNSAT spectra $\{1\},\{2\},\{1,2\},\{2,3\},\{1,2,3\}$ occur. For the first three use the [noon examples](2026-12-28-noon-review.md) with opposite units already present, so count three is impossible. For $\{2,3\}$ use the present construction with all outer full clauses included as premises. Increase $d$ as needed. The counting lemma still applies. The [full-cube short-clause bound](2026-12-28-morning-review.md) rules out count one for every prefix for sufficiently large $d$ at fixed $L$ over the original variables. Adding the opposite unit realizes two. The singleton $\{3\}$ is excluded by the opposite-unit argument. [L28-03](2026-12-28-L28-03-spectra.md) excludes $\{1,3\}$ at $L=1$. The argument using singleton full leaves leaves $\{1,3\}$ open for larger binary leaf caps.

## Checks and next gap

From the repository root run `python3 -B -m experiments.results.cnf-opus-dec28-afternoon-review.binary`. [Results](../../experiments/results/cnf-opus-dec28-afternoon-review/binary.json) include the 19-record witness, the 42 inner groupings, the parameter inequalities at $L=1,\ldots,64$, and three checked prefixes on each of four originals for $L=1,2,3,4$. The arbitrary-cap claim rests on the inequalities above.

Reviewed Opus through `3ba22ddbf`. All four JSON outputs reproduced byte-for-byte in an isolated directory. The first replay marked whole symmetry orbits, cached table calls and reused a full-exposure success for the permitted-exposure check. The second evaluated the old exponential threshold via bit lengths. The third ran unchanged. The fourth cached equivalent signed presentations for the local vocabulary count. The [SAT check](2026-12-28-L28-04-models.md) confirms the marked stabilizer and both singleton spectra for all caps. The mixed SAT spectrum survives four small cap pairs. Its general status, the binary UNSAT spectrum $\{1,3\}$ for $L>1$, and preservation under context substitution are the [next questions](../../todo.md).
