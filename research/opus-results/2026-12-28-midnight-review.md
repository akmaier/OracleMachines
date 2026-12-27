# December 28, 2026 at 00:00 Berlin · Which distinctions survive renaming?

**A partition of proofs need not partition original formulas.** For every integer $n\ge2$ there is a connected formula with $n$ binary clauses and exactly $n+2$ classes of satisfying assignments, even after identifying assignments related by any signed symmetry of the formula. Thus no fixed number of labels suffices if the label and the original must identify the witness up to that symmetry. This is a result about retaining witness identity. One proof rule with variable data can still describe all these witnesses.

## The claim and its proof

The objects here are pairs $(F,a)$ with $a$ a full satisfying assignment on the variables occurring in $F$. A signed renaming is a bijection on literals that commutes with negation. Two witnesses of the **same original** are identified when a signed renaming preserves the clause set and carries one assignment to the other. Identity, inverses and composition make this an equivalence relation. Its classes partition all these pairs at every size.

For a fixed $F$, let a classification be faithful when equal labels imply this equivalence. Put

$$F_n=\bigwedge_{i=1}^{n}(x_0\lor x_i).$$

Every signed symmetry preserves positivity, since every variable occurs and no negative literal occurs. The center $x_0$ occurs $n$ times and each leaf occurs once. Thus the center is fixed and the leaves can be permuted arbitrarily. With the center true, the number of true leaves can be any integer from zero through $n$. This number distinguishes classes, and a leaf permutation relates any two assignments with the same count. With the center false, all leaves must be true. This gives one more class.

Consequently, for every $k$, choose $n\ge2$ with $n+2>k$. Every assignment of at most $k$ labels to the witnesses of this one original either leaves one out or merges a pair that the definition requires it to separate. This remains true when the labels can depend on $F_n$. A rule with access to extra information outside its label falls outside that bound.

For a type $t$ let $P_t$ be the set of originals with a witness bearing $t$. The union is exactly the projection of the classified witnesses. For a total classification it covers all satisfiable originals. The $P_t$ are disjoint **if and only if** all witnesses on each original have one label, by the definition of intersection. Every faithful classification above violates this condition on $F_n$. Choosing one representative per input or grouping inputs by their full sets of types changes the question. Neither operation proves that the original projections are disjoint. Adding any UNSAT classes cannot remove an existing intersection on the SAT side.

The coarser existence question has a different answer. Every satisfiable CNF has a model and every unsatisfiable CNF has a resolution refutation by [resolution completeness, Theorem 3](https://www.cs.toronto.edu/~toni/Courses/Proofcomplexity/Lectures/Lecture2/lecture2.pdf#page=5). These two verdict classes partition originals. This implies no bound on proof size or discovery time.

## Six archived pairs

The [independent check](../../experiments/results/cnf-opus-dec28-midnight-review/projection.py) compared both deposited models for each original. For a given width, count the distinct clauses containing exactly one true literal. A signed symmetry of the formula is a bijection on clauses preserving width and the truth value of each transported literal. Different counts therefore exclude **every** such symmetry. Equal counts are inconclusive. In $F_2$, a true center with false leaves and a false center with true leaves both give two, yet only one has a true center.

| Original | Width | First model | Second model |
|---|---:|---:|---:|
| 02807 | 2 | 129412 | 129409 |
| 02583 | 2 | 122240 | 106112 |
| 02156 | 3 | 206 | 198 |
| 02871 | 2 | 83933 | 89981 |
| adder_chain__ripple_10_sat_plain | 2 | 1714 | 1713 |
| adder_chain__ripple_10_sat_renamed | 2 | 1739 | 1745 |

Model order follows the sorted digests in [the results](../../experiments/results/cnf-opus-dec28-midnight-review/projection.json). All six differences persist if clause multiplicities are retained. The fact that two files describe different bit vectors alone would be insufficient. If arbitrary signs can be flipped **without preserving the original**, any two full bit vectors of the same length are related. If the interface is fixed pointwise, differing values on that interface already distinguish the assignments.

## Where the proposed proof breaks

**Fixed names and transported names.** Consider the one-unit pieces $(x)$ and $(\neg x)$. They are related by a sign flip. In the fixed context adding $(\neg x)$ and checking the empty clause, the first passes and the second fails. Transport the context by the same sign flip and both pass. Thus G27-01 Theorem 1 concerns equality of labelled tables, or tables aligned by a specified map with a correspondingly transported context. A class up to renaming alone loses the alignment. Gluing needs the signed identifications and output interface.

**Termination.** With contradictory units as premises, an empty prefix and a prefix containing the empty clause give the same conflicting table. With no suffix the repository checker rejects the former and accepts the latter. The observation statement works for valid open prefixes, or for continuations required to end in the empty clause. Otherwise the checker must also observe termination. A conflict at an empty interface certifies a contradiction. Failure to derive a conflict there does not certify satisfiability.

**All patterns versus some pattern.** G27-05 Theorem 7 is false as written. Take the family with both unit clauses $(x_i)$ and $(\neg x_i)$ for each $1\le i\le n$, and the single proof line consisting of the empty clause. Put the two units at $i=1$ and the final proof line together in one closed leaf. Its lemma already follows from those two premises. Keep that leaf unchanged in both trees below. The trees describe the clause set of the same valid proof, with its input premises retained.

For the other $n-1$ pairs, one tree joins the two opposite units of each variable and hides that variable immediately. It combines the pairs and the closed leaf by binary joins. The maximum interface width is one and no leaf has more than three clauses. Thus every family member admits a narrow pattern.

For the same proof, group the remaining positive units on one side and negatives on the other. Keep each shared variable visible up to the join. Within the positive side use a binary chain. The first $j$ positive units have an interface of size $j$ because their opposite units are outside. These nodes have distinct table arities for $j=1,\ldots,n-1$, even up to signed renaming. Under C's requirement that the symbol alone determine the entire type including its domain, no fixed number of symbols covers **all** these patterns. This establishes statement 1 with statement 2 false. It also shows why one must specify whether the interface comes as free data. It leaves open a different question about a chosen pattern per formula. No equivalence to (W) follows.

## Decisions through `e4154dad3`

All five saved files from G27-01 through G27-04 reproduced byte for byte in temporary storage. All 45 witness checks on the 21 candidates passed. G27-05 and G27-06 are written arguments. The mathematical review above supersedes the indicated claims.

| Return | Commit | Decision |
|---|---|---|
| [G27-01](2026-12-27-G27-01-types.md) | `0f7348b99` | Accept the fixed-interface observation result with the termination qualification above. The absorption test for an empty clause needs an explicit conflict check. |
| [G27-02](2026-12-27-G27-02-counts.md) | `c6f8a0dfc` | Accept the fixed wiring depth comparison. The semantic history count has a renaming-invariant justification below. |
| [G27-03](2026-12-27-G27-03-multiple.md) | `d222a9793` | Accept multiple descriptions on 21 indexed originals. The six model pairs pass the stronger symmetry test above. |
| [G27-04](2026-12-27-G27-04-restrictions.md) | `e97c8ea7e` | Accept the finite partition at each fixed labelled interface with the stated corrections. The examples demonstrate failures without universal minimality claims. |
| [G27-05](2026-12-27-G27-05-impossibility.md) | `042bc47a2` | Accept the distinction between labels and data. Reject Theorem 7 under its stated quantifiers. |
| [G27-06](2026-12-27-G27-06-reconciliation.md) | `e4154dad3` | Accept the archive counts. Withdraw the proposed equivalence and claims about other proof languages based on the RUP theorem alone. |

For G27-02, counting a *named* color after arbitrary signed renaming needs justification. The pinned semantic tables have 511 and 510 conflicts among 512 total assignments, leaving one and two possibilities respectively. With terminals fixed and private variables disjoint, $k$ copies of A and $m-k$ copies of C have $2^{m-k}$ complete interface assignments. This cardinality survives every signed renaming. Permuting copies gives the matching upper bound of $m+1$ semantic classes. No claim about the number of proof rules follows.

The survey covers 307 of the 312 checked originals. It includes 164 model cases, 79 with ordinary RUP, 17 with only extended RUP and 47 with only other UNSAT evidence. The 96 ordinary or extended cases count formats. Extensions require separate justification before the RUP portion. Of the six December 14 trial originals, 02582 overlaps the index. The five outside the survey are SAT. Two of the fifteen multiply described UNSAT inputs have both adder-chain and RUP evidence. The RUP theorem says nothing about the behavior of the adder-chain checker. The timed population and original verdicts are unchanged.

## Reproduction

Run from the root with the archived deposits available. The comparison reads existing certificates and checks fixed examples. It performs no proof search.

```sh
set -eo pipefail
python3 -B -m experiments.results.cnf-opus-dec28-midnight-review.projection |
  diff -u experiments/results/cnf-opus-dec28-midnight-review/projection.json -
```

[Work queue](../../todo.md) · [External research](../pequalnp-watch.md)
