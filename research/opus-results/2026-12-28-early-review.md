# December 28, 2026 at 04:00 Berlin · One tree per proof or every tree?

**The proposed impossibility statement S_free is false for the recorded objects.** Under the definitions in [H28-03](2026-12-28-H28-03-quantifiers.md), one symbol suffices for a chosen tree per completed refutation when the number of children is unrestricted. For any fixed cap of at least two children and any fixed positive leaf limit, **two symbols are necessary and sufficient in the worst case over supplied refutations**. A separate obstruction appears when the choice of tree itself must respect symmetries.

| What is required | Result when arity and the signed alignment are given |
|---|---|
| One tree for each existing refutation, unrestricted fan-in | Exactly one symbol suffices |
| One tree for each existing refutation, fixed maximum fan-in at least two | Exactly two symbols suffice in the worst case |
| One refutation and tree per original | The same upper bounds apply. The two-symbol lower bound concerns supplied proofs |
| Every admissible tree | No finite bound, even for one family with trivial refutations |
| One tree chosen equivariantly, fixed fan-in and leaf limit | Impossible even with unlimited symbols |

## What a symbol records

Retain the premises and all lemma clauses of an already checked addition-only RUP refutation. Take their normalized **set** as in H28-03. Repeated literals and clauses disappear, tautologies are dropped, and the empty clause remains. Denote the empty clause by $\square$. It is a record, distinct from an empty collection of records. A tree partitions these records into nonempty leaves of at most $L$ clauses. The interface of a node contains every variable shared with the exterior, and is contained in the variables below the node. We also respect the requirement that a parent expose only variables visible in its children.

A symbol, together with the interface arity $d$, specifies one table up to signed renaming. The signed identifications and the tree are available separately. A table records conflict or the additional unit-propagated literals on that interface at each partial assignment. Two different tables at one arity need different symbols if no signed bijection relates them. The same symbol can specify tables of different arities by one uniform rule. All statements below are about representing these tables. In particular a node of the tree need not be a valid stand-alone proof prefix.

## Upper bounds for every supplied proof

Write $C_d$ for the table of one positive clause on all $d$ interface variables. Under the given signed alignment it represents any single normalized clause exposing its full support. At $d=0$ it is the table of $\square$, with conflict at its only entry.

**Unrestricted fan-in.** Give each record a singleton leaf exposing its variables. Put them all under a root with empty interface. Every shared variable is exposed by every leaf using it. The root contains $\square$ and so has table $C_0$. One symbol $C$ describes the entire tree. If there is only one record it is $\square$ and the leaf is already the root. This works for every $L\ge 1$ and every proof at every size. The one-symbol upper bound is attained since a proof has at least one node. Thus both P_free and S_free fail.

**Bounded fan-in.** Start the tree with the $\square$ leaf and join the remaining singleton leaves one by one. Give each non-root join the full support of its subtree and give the root the empty interface. Every join contains $\square$, so its entire table is conflict. A second symbol $B$ denotes this constant table at positive arities. Use $C$ for all leaves and all arity-zero joins. At positive arity $C_d$ has a non-conflicting entry and $B_d$ does not, so the two descriptions never compete for the same table. This is a binary tree. Its order of grouping says nothing about the order in which the checker accepted the lemmas.

## Two symbols are sometimes necessary

Fix any fan-in cap $D\ge2$ and leaf limit $L\ge1$. Choose $d\ge2$ with $N=2^d>L\max(3,D)$. Use all $N$ different full signed clauses on the same $d$ variables, the two opposite units on the first variable, and the single proof line $\square$. This is an accepted refutation because of the two units. No subsumption deletion is part of the stated normalization.

In **every** permitted tree, a node containing $q$ full clauses with $0<q<N$ has interface exactly those $d$ variables. Each occurs on both sides. Count the total assignments to that interface at which the table reports conflict. A signed bijection preserves the count. Each distinct full clause excludes exactly one different total assignment.

* At most three leaves contain any of the two units or $\square$. Since $N>3L$, some leaf has only full clauses. Its count is its number of clauses, at most $L$.
* Take a lowest node with more than $L$ full clauses. Each child has at most $L$ of them. Hence $L<q\le DL<N$. Its count is at least $q$, since the other records can only add conflicts.

The two counts differ at the same forced arity, irrespective of optional exposures elsewhere. This proves the matching lower bound for a supplied proof. The argument does not quantify over alternative refutations of this original.

## Where the other quantifiers differ

**All trees.** The block argument of H28-03 gives $m+1$ distinct tables at arity $2m$ across allowed trees. They can occur even for the family of opposite units, once all proofs are quantified over. On $4m$ variables use both units of every variable. Place the disjoint $m$ OR and $m$ equality blocks of H28-03 before the final $\square$ as additional proof records. They are valid because the premises already conflict. For each $a=0,\ldots,m$, group $a$ OR and $m-a$ equality blocks together in a subtree. Expose all their variables, which occur in exterior units. The number of implications to a different variable under one assumed literal is $2a+4(m-a)$. Each OR block contributes two and each equality block four. These counts are invariant under signed renamings. Binary joins of singleton leaves suffice. Thus the two-symbol observation for all trees of the **one-line** unit refutation does not extend to all proofs of the same original.

**Choosing a tree that respects all renamings.** Let $p>L$ be prime, use both units of each of $p$ variables and take the sole proof line $\square$. A renaming-equivariant selection of a concrete unordered tree must be fixed by every symmetry of this input and proof. Cycle the variables. At the first node that separates the $p$ positive premises among children, each child receiving some has a nonempty proper subset of them. Its orbit under the cycle has size $p$, since no nontrivial power of this prime cycle fixes such a subset. That node is fixed as the lowest common ancestor of the positive premises. It therefore needs at least $p$ children. This holds for every tree shape, optional exposure and symbol set. For the structural tree the bound is sharp. Pair opposite units, group the $p$ pairs under one node, and join it with the empty clause. These unordered groupings respect every signed symmetry. Use full leaf interfaces and hide the paired variables at their joins. As primes are unbounded, no fixed degree cap works across all sizes. Choosing an orbit of trees is weaker than choosing a fixed tree.

## Proof identity and original coverage

The upper bounds are conditional on having a completed record set. They exploit the presence of the final empty clause. For all four binary clauses on two variables, the two lines $(x),\square$ are accepted but $\square,(x)$ is rejected. Their normalized record sets and trees agree. Therefore the labels cannot by themselves certify the ordered proof. A tree also retains unbounded data in the wiring. On the [tracked proof](../../experiments/results/cnf-opus-dec28-early-review/patterns.json), 656 premises and 9,066 lemma lines give 9,722 distinct records, 40 arities through 41 and 125,050 literal positions.

For a total labelling of proofs, each original with a proof is covered. Disjoint projection holds exactly when the label is constant on each original's witnesses. Requiring distinct witness orbits to stay distinct makes disjoint projection impossible already for the stars in the [midnight review](2026-12-28-midnight-review.md). In contrast a renaming-equivariant choice of one witness on an orbit of originals exists exactly when the stabilizer fixes a witness. A whole orbit of witnesses is always fixed as a set. No running-time, proof-size or unconditional lower bound on reusable solution rules follows from these statements.

## Review through `1672d503f`

I replayed H28-01 through H28-04 in temporary directories. All four outputs matched byte for byte. H28-05 and H28-06 are written arguments.

| Return | Decision |
|---|---|
| [H28-01](2026-12-28-H28-01-selection.md) | Accept the fixed-point and class selection results on a fixed variable universe. The orbit layers are invariant as sets. No claim that their individual orderings are invariant follows. |
| [H28-02](2026-12-28-H28-02-profile.md) | Accept with a missing step supplied. On the path start with $d+1$ true vertices, then alternate starting with false. This attains each $d$ from zero through $n-1$. |
| [H28-03](2026-12-28-H28-03-quantifiers.md) | Accept the quantifier order and the width conclusion for connected graphs, normalized clauses and retained premises. The arity equivalences use contraposition. The unit example fixes one refutation. Withdraw the family-wide inference and close S_free negatively as above. |
| [H28-04](2026-12-28-H28-04-context.md) | Accept the context theorem on valid prefixes. The two directions of part (a) had swapped headings. Invalid prefixes can become valid with additional premises. |
| [H28-05](2026-12-28-H28-05-overlaps.md) | The six deposits give twelve distinct joint orbits. The recorded number of distinct clauses separates five groups. All four counts within the 8,173-clause group differ. The evidence supports five or six original orbits, with no determination of whether the two adder presentations are isomorphic. |
| [H28-06](2026-12-28-H28-06-reconciliation.md) | Accept factorization and selection with the stated witnesses. Maintain the difference between the label of a whole proof, a node table and a chosen tree. The proposed S_free is refuted under the H28 definitions. |

**Reproduction.** The [checks](../../experiments/results/cnf-opus-dec28-early-review/patterns.py) compare 127 signed clause tables on 55,987 entries, both tree shapes, 2,564 lower-bound checks, prime cycles of sizes 3, 5, 7 and 11, and the archived evidence. They check examples of the proofs above, without attempting to infer a universal statement from finite data.

```sh
set -eo pipefail
python3 -B -m experiments.results.cnf-opus-dec28-early-review.patterns |
  diff -u experiments/results/cnf-opus-dec28-early-review/patterns.json -
```

[Work queue](../../todo.md) · [Dated sources](../pequalnp-watch.md)
