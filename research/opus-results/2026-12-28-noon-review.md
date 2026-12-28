# December 28, 2026 at 12:00 Berlin · Two labels for one prefix, three for all

**Result.** With any fixed positive leaf cap $L$ and fixed fan-in cap $D\ge2$, exactly three symbols are needed for a **common interpretation** over supplied refutation prefixes. Allowing ternary joins drops the worst case to **two** when the symbols can be interpreted separately for each prefix. Under binary joins with singleton leaves a single original can attain all three minimum counts across different proofs. This gives a finite partition by *sets of counts*. It cannot preserve individual proof identities.

## Objects and quantifiers

Use the [morning conventions](2026-12-28-morning-review.md). The input is a completed, accepted, addition-only RUP refutation over the original variables. Its prefix contains the normalized premises and lines before the first accepted empty proof line. Retain an empty premise. Keep the original, record roles and actual proof order separately. A tree partitions these records at its leaves, one to $L$ per leaf, and has two to $D$ children per internal node. Each interface includes every variable shared with the exterior and may include other variables in the node's support. We allow an empty root interface.

A table returns conflict or the newly forced interface literals on every partial assignment. At fixed arity we identify tables under a single signed bijection of their interface variables. Substitution with the corresponding wiring preserves the interface responses. Proof order, verification history, arity, tree, internal records and signed wiring are outside a symbol.

* **Per prefix** $b(w)$ is the minimum over allowed trees and exposures of the largest number of distinct table classes at any one arity. A symbol can be interpreted anew at each arity and for each witness $w$.
* **Shared** means choosing at most $q$ tables at each arity once for the entire family. Each witness may still choose its own tree, exposure and signed alignment. Even a completely arbitrary dictionary at every arity is allowed.

The three shared tables are a clause $C_j$, the assignment forcing all variables $F_j$, and constant conflict $B_j$. Count equal tables only once, e.g. $C_1=F_1$ and $C_0=B_0$. The [morning argument](2026-12-28-morning-review.md) gives the upper bound. An empty premise can start the conflict immediately.

## One ternary join proves the D ≥ 3 part of R

Read the final check's trace with $k$ distinct forced variables, followed by its conflicting record. A consistent initial segment of $i$ reasons has support exactly $i$ and table $F_i$ at full exposure. Each reason adds one variable, with every other literal already false. Consistent partial assignments reproduce all forced values and any first disagreement causes conflict.

For $k\ge2$, combine the first $k-1$ reasons in a binary chain. Join that chain, the last reason and the conflicting record **at one ternary node**. The first conflicting node has support $k$. Attach unused records one by one. Use full exposure except at the empty root. The nonleaf forced tables have arities strictly below $k$. The positive-arity conflicting tables have arities at least $k$. Leaves use only $C$. At zero arity the conflicting root is $C_0$. For $k=1$ join the two records directly, and for $k=0$ start with the empty premise. So each arity uses at most two classes. The cutoff $k$ can vary between proofs.

The same chain with binary joins works with two classes if $k\ge2$ and no record has width $k$. Only arity $k$ could have both $F$ and $B$ and there is no $C_k$ there. The remaining part of R concerns binary joins with two records allowed per leaf.

## A dictionary of two fails for every fixed pair of caps

Suppose one dictionary of at most two tables per arity works for all prefixes. The following three families are all premises admitting the single checked line $\square$. Write $H=\max(L,D)$. Choose $t\ge3$ so $t\ge 2^{4L}-1$ and $2^t>8DH$. We constrain every arity $d\ge t$. The very large threshold simplifies the proof.

### 1. Force the clause table

Take opposite units on the first variable and $4L+1$ full clauses on $d$ variables. Each full clause excludes one point of the Boolean cube. Choose as points the strings with $2^i-1$ leading ones and all other bits zero, for $0\le i\le4L$. All pair distances are different. In $2^j-2^i$ with $j>i$, the exponent of two determines $i$ and then the difference determines $j$.

Every leaf containing a full clause exposes all $d$ variables because another full clause is outside. At most two leaves contain units. Among leaves consisting only of full clauses, any two with at least two records have inequivalent tables. Their nonempty sets of pair distances among excluded total assignments are disjoint, and signed renaming preserves distances. Thus at most two such leaves can occur. These four leaves together hold at most $4L$ full clauses. A remaining singleton forces $C_d$ into the dictionary.

### 2. Force constant conflict

Use [K28-01](2026-12-28-K28-01-single.md)'s $P_d$. In addition to all $N=2^d$ full clauses take
$$u=(x_1),\qquad s=(\neg x_1\lor x_2),\qquad t'=(\neg x_1\lor\neg x_2).$$
The three specials exclude disjoint fractions $1/2,1/4,1/4$ of the cube. Call a node mixed if it holds some but not all full clauses. Its exposure is forced to be all $d$ variables. Let $K$ count excluded total assignments. A mixed node with at least two records excludes at least two points. All such nodes must therefore have the same second table and count $K_*$. This includes leaves with multiple records.

At the lowest common ancestor of the full-clause leaves, ignore children without full clauses. At least two children remain since no leaf can hold the cube. One holds at least $N/D$ full clauses, so $K_*\ge N/D>H$. Within each nonsingleton mixed child descend to a minimal nonsingleton mixed node. It contains at most $H$ full clauses. It is either a leaf, or each child with full clauses is a singleton. Thus
$$qN\le K_*\le qN+H,$$
where $q$ is the sum of fractions of the specials it holds. The intervals for $q=0,1/4,1/2,3/4,1$ are disjoint and $q=0$ is too small. The selected minimal nodes in different children use disjoint sets of specials of the same weight.

* With just one nonsingleton mixed child, $K_*\ge N-D+1>3N/4+H$. Hence $q=1$.
* With two or more, $q=1/4$ can supply at most two children. They and the singleton children account for at most $2(N/4+H)+D-2<N$ full clauses.
* The only other disjoint equal weights are $\{u\}$ and $\{s,t'\}$. The first minimal node derives a literal on empty input, while the second has no unit. In the first node, full clauses have at least two literals left after the unit, so there is no conflict. Their tables differ.

Consequently $q=1$. The three specials already conflict by unit propagation, forcing $B_d$. This uses the conflict on **empty input**, not just the exclusion count. Also, even without step 1, this family cannot use only one table at arity $d$. Some leaf contains only full clauses since $N>3L$, giving $K\le L$, whereas the large child has $K\ge N/D$. This proves sharpness of the per-prefix ternary bound.

### 3. A chain cannot use only these tables

Choose $d$ so large that $2^{d-(t-1+H)}>H$. Take the full cube and the chain
$$S_i=(\neg x_1\lor\cdots\lor\neg x_{i-1}\lor x_i),\quad 1\le i<d.$$
The chain forces the first $d-1$ variables and the cube then contains opposite units. All arities from $t$ through $d$ have only $C$ and $B$ available by steps 1 and 2.

A chain-only subtree exposes its full support because the cube lies outside. If its maximum index is $j\ge t$, it can hold only one record. Two distinct chain clauses exclude disjoint nonempty sets, together excluding at least two points on this support, and the all-true assignment still satisfies them. Neither permitted table fits.

A minimal nonsingleton mixed node exists by the large-child argument. It contains at most $H$ full clauses and at most $t-1+H$ chain clauses. Indeed, each child without full clauses contributes at most one index at least $t$, and a leaf itself has at most $L$ records. The excluded fractions of chain clauses are $2^{-i}$. Even the largest $t-1+H$ fractions leave at least $2^{d-(t-1+H)}>H$ points on the full cube. The full clauses at the node cannot exclude all of them. The node excludes at least two points, so again neither $C_d$ nor $B_d$ fits. This contradicts the dictionary assumption. Only finitely many test prefixes per cap pair are needed, using steps 1 and 2 at the intervening arities.

## What partitions the originals?

For the SAT side keep the pair $(F,M(F,a))$ with the original explicitly marked and the completed assignment as units. Merge duplicate units. The [units-first argument](2026-12-28-K28-05-models.md) gives $C,F$ as shared tables. An empty record collection is assigned the single no-conflict table $F_0$ by convention. Thus the same three-symbol upper bound covers both sides, with the UNSAT lower bound already sharp.

**The original matters.** Add the unit $(x_1)$ to the positive four-cycle of binary clauses on edges $12,23,34,41$. Assignments with just $x_3$ false or just $x_4$ false both satisfy it. Rotation identifies their unmarked completed records. A symmetry of the original must fix the marked unit, hence its opposite vertex 3, and cannot exchange these models.

For each original retain its verdict and the exact nonempty set $S(F)=\{b(w): w\text{ is a witness of }F\}$. This is a finite disjoint exhaustive partition, coarsest among partitions determining every predicate “some witness has count $i$.” Indeed those truth values are the characteristic function of the set. Transport of trees by signed renamings gives invariance. Completeness here uses the existence of completed assignments and the usual completeness of resolution with RUP-checkable resolvents on original variables. It gives no bound on proof discovery. The verdict and $b(w)$ partition individual witnesses. The existential projections overlap exactly when $S(F)$ has multiple elements.

**One original, three counts.** At $(L,D)=(1,2)$ take $u,s,t'$ and one full clause on five variables. Three accepted prefixes suffice.

1. With only these premises, join $u$ to the full clause, then $s$, then $t'$. Expose respectively the first four, the first three and zero variables. The leaves have arities $1,2,2,5$. The only repeated arity has two copies of $C_2$. Hence $b=1$.
2. Insert the other 31 full clauses before the final empty line. This gives $P_5$, with $b=3$ by K28-01.
3. Insert the opposite unit as well. Joining the opposite units first gives $C,B$ throughout. A mixed node containing two full clauses and a singleton full leaf force two classes at arity five. Thus $b=2$.

All insertions are RUP because the premises already conflict. Hence $S(F)=\{1,2,3\}$. The 08:00 bound for one selected proof per original is consistent with all three values occurring.

**Ternary or larger fan-in.** For every fixed $L,D$ with $D\ge3$ all three nonempty spectra within $\{1,2\}$ occur on UNSAT originals. Opposite units alone on one variable have only count one after normalization. Add positive units on variables 2 through $n$ and choose $2^n>\max((n+1)L,DL)$. With these units alone, group the positive units with full exposure and attach the negative unit at the empty root, giving count one. Inserting the full cube gives count two by the pure leaf and large child argument. Finally, put the entire cube in the premises as well. To see that **every** prefix then needs two, take $n$ still larger. If one class sufficed, each leaf with a full clause would exclude at least $2^n/D$ points. By the union bound each would need a clause of width at most $\lfloor\log_2(DL)\rfloor$. There are at most $\sum_{i\le\lfloor\log_2(DL)\rfloor}2^i\binom ni$ such normalized clauses. For large $n$ this is less than $2^n/L$, the required number of leaves. This argument uses the original-variable convention.

## Review and reproducibility

Reviewed Opus through `46508ca38`. The five companion outputs replayed byte-for-byte in isolation. [K28-01](2026-12-28-K28-01-single.md) resolves the binary case. Its third class can move between arities. At $d=3$ my independent test even relaxes table equality to two counts, the number of literals returned on empty input (with conflict separate) and the number of conflicting total inputs. Across all 2,047 nonempty subsets and all allowed exposures, none of 96 pairs of extra signatures supports a binary tree. The recurrence intersects the available pairs at both children and their parent, then takes the union over all splits. Arity zero and one are left unrestricted.

[K28-02](2026-12-28-K28-02-ab.md) checks the earlier two-family bound. [K28-03](2026-12-28-K28-03-caps.md) gives larger-cap examples at each fixed size. [K28-04](2026-12-28-K28-04-prefixes.md) separates simultaneous and independent renaming of ordered histories. [K28-05](2026-12-28-K28-05-models.md) establishes the signed upper bound with the premise correction above. [K28-06](2026-12-28-K28-06-reconciliation.md) proves the projection criterion. Equivariance of a concrete witness requires a fixed point. Invariance of its induced label only requires that the composite be invariant, as the single model orbit of XOR illustrates.

Run `python3 -B -m experiments.results.cnf-opus-dec28-noon-review.labels` from the repository root. [Code](../../experiments/results/cnf-opus-dec28-noon-review/labels.py) and [results](../../experiments/results/cnf-opus-dec28-noon-review/labels.json) include the independent binary check, explicit ternary tables for two families at sizes three through five, the four-cycle, the three five-variable prefixes and the inequalities for 120 cap pairs. These finite checks complement the all-size proofs. The [next tasks](../../todo.md) concern which spectra can occur, whether the binary two-record case of R holds, and how much witness information any such partition necessarily forgets.
