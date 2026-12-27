# G27-05 — The impossibility claim under the G27-01 definitions

**[December 28 review](2026-12-28-midnight-review.md).** **Theorem 7 is refuted as stated.** Statement 1 ranges over every pattern, while statement 2 rules out even one narrow pattern per formula. The same refutations admit both narrow and arbitrarily wide trees. The claimed equivalence with (W) and the related implications in the original submission below are withdrawn. A symbol determining a whole table must be distinguished from a symbol accompanied by the table's interface and wiring.

Task (todo.md G27-05): under the [G27-01](2026-12-27-G27-01-types.md) definitions, attempt a proof covering every finite partition. Identify the exact step where the argument would have to rule out one reusable rule with varying data. If a legal finite counterexample defeats the claim, give it.

**The claim:**
> For every finite bound k, every partition of admissible proofs into at most k types wrongly merges a required distinction or omits a case.

**Result.** The claim's truth depends on one quantifier: what a *type* is allowed to carry.

| Reading of "type" | Verdict | Argument |
|---|---|---|
| **A.** a type alone must determine every observable distinction | **true** | Theorem 5: pigeonhole on G27-01 Proposition 6 |
| **B.** a type is a reusable rule and may carry unbounded data | **false** | one rule suffices. This is a legal finite counterexample with k = 1 |
| **C.** rule with bounded symbols | **Theorem 7 refuted** | The same family admits narrow trees and also patterns that no fixed alphabet covers. |
| **D.** only complete proofs, observed at the empty interface | **false** | two types, the certified verdicts, are exhaustive and disjoint |

**The exact step** where an impossibility proof must rule out one reusable rule with varying data is the step from A to C. It must show that the data a rule carries across one gluing step cannot stay bounded. That is a lower bound on the interface width of every gluing pattern of every refutation of the family (G27-04 R4). Pigeonhole cannot provide it, and nothing in the archive proves it for a refutable family.

## The setting fixed first

- **Pieces and observation.** Pieces, contexts, observation and types are those of G27-01, under G27-04's restrictions R1–R3 and R5. These are addition-only RUP, gluing along interface variables only, contexts with fresh variables, and unit-propagation types of pieces with their lemmas.
- **Partitions.** A partition assigns a label to every piece (D, X) of any width.
- **Required distinction.** Two pieces with different G27-01 types, at the same interface up to renaming. By Theorem 1 these are exactly the pairs some surrounding proof separates.
- **Omission.** A piece that receives no label.

## A — types that must carry every distinction: the claim holds

**Theorem 5.** For every k, every partition into at most k labels merges two pieces with different types. This already holds at the least width w with 2^(2^w) > k · 2^w · w!, and for satisfiable pieces alone.

*Proof.*
- By G27-01 Proposition 6, every relation R ⊆ {0, 1}^X is the table of its prime-implicate piece.
- Distinct relations give distinct tables, and more than k · 2^w · w! relations give more than k classes modulo signed renaming.
- With at most k labels, two of these pieces share a label. ∎

**Restricted to proofs of one formula family.** The claim still holds if the family is rich enough. The pieces must include, at every width, prefixes realizing more than k tables.
- *Holds:* any family closed under adding arbitrary premises, because premises are pieces.
- *Not shown:* for a fixed family of formulas, which prefixes occur depends on the proofs considered. Random 3-CNF refutations were not enumerated.

**Why A is too strong to be the intended claim.** Under A, the "types" must already contain the whole observable table. A type is then a name for a table, and the theorem only says that tables are infinitely many. It says nothing about reusable *rules*.

## B — one reusable rule with unbounded data: the claim fails

**Counterexample (k = 1).** Label every piece with the one rule "unit-propagation fixed point", and let the data be the piece's table on its interface.
- **Exhaustive:** every piece has a table.
- **Disjoint:** one label.
- **Merges no required distinction:** the pair (rule, data) determines the type, and the type determines every observation (Theorem 1).
- **Repeated composition:** the same rule computes every composite's data from its children's data (G27-04 Theorem 4).

**Why it is legal.** The partition satisfies every requirement of G27-01 and G27-04 except a bound on the data. A weaker variant takes the data to be the piece itself and the rule to be `check_rup`.

**What B shows.** A finite number of *rules* is never the obstacle. One rule handles all sizes, as the repository's earlier results also show: six tables at all depths, one gluing rule for every m. Any impossibility must bound the **data**.

## C — rules with bounded data per step: the exact remaining step

**Model.** A *finite-type scheme* with parameter b consists of:
- a finite alphabet Σ of size b, the **types**;
- a leaf map from pieces of bounded size to Σ;
- a gluing map that takes the symbols of the children to a symbol for the node.

The scheme is **correct** on a gluing pattern when the symbol at each node determines its G27-01 type.

**Lemma 6.** A correct scheme with b symbols exists for a gluing pattern exactly when the node types in it take at most b values. Every such scheme is a finite tree automaton over patterns.

*Proof.*
- *If at most b values occur:* take Σ to be those tables. The gluing map is the fixed point of Theorem 3, which is a function of the children's tables.
- *Only if:* if more than b tables occur, two nodes with different types share a symbol. ∎

**Proposed Theorem 7 (refuted in review).** The submission claimed equivalence of the following statements.
1. for every b, every correct finite-type scheme with b symbols fails on some refutation pattern of the family;
2. for every w, some formula of the family has no refutation with a gluing pattern of bounded leaf size and interface width ≤ w.

If the family has bounded-width refutation patterns, G27-04 Theorem 4 bounds the types by |T_w| and the claim fails. If it does not, Theorem 5 applied at the growing widths supplies the merged pair.

*Proof sketch.* (2 ⇒ 1) Unbounded width forces more than b distinct tables, by Proposition 6 applied to the interfaces that must occur. This step needs those interfaces to realize many tables, which the bound on leaf size alone does not guarantee. (1 ⇒ 2) This is the contrapositive of Theorem 4. ∎

**This is where the argument stops.** Theorem 7 converts the impossibility claim into a **lower bound on refutation interface width**: no refutation of the family can be cut into bounded pieces glued along narrow interfaces. Three things are missing:
- **No proof for a refutable family.**
  - The history family forces width 6 + 3m only under *named queries* on a growing interface (G27-02).
  - Each of its formulas has narrow-interface proofs.
- **No proof from clause width.**
  - Resolution width lower bounds, such as Ben-Sasson and Wigderson for random 3-CNF, say every refutation contains wide *clauses*.
  - A wide clause can sit inside one leaf, and leaves are bounded only in our model. Whether bounded leaves force a wide interface somewhere is the exact unproved link.
- **No archive evidence.** The archive cannot supply it: a missing refutation of narrow width is not evidence that none exists (G27-03's boundary).

**The single proposition left by C:**
> **(W)** There is a family of unsatisfiable CNFs such that, for every w, some member has no RUP refutation whose clause set admits a gluing pattern with leaves of bounded size and all interfaces of width ≤ w.

These implications were conjectured in the submission. The review found that (W) concerns existence of narrow patterns, whereas statement 1 demands coverage of arbitrary patterns. The distinction matters even with constant-size leaves.

## D — complete proofs at the empty interface: the claim fails

At Y = ∅, every complete refutation has type ⊥ and every unrefuted piece has the "no conflict" type (G27-01 Corollary 5).

**The two-label partition {certified UNSAT, not refuted}:**
- is exhaustive and disjoint;
- merges nothing observable at the empty interface.

So any impossibility must quantify over nonempty interfaces. That is, it must concern subproofs or models, not only the final verdict. This is the coarse distinction the queue says does not settle the question.

## Summary of the attempt

**Theorem 5 proves the claim under A.**
- The proof uses only pigeonhole and the realizability of every relation.
- It is complete for all k and all widths.

**The counterexample defeats the claim under B and D.**
- One rule with unbounded data is enough; this is the legal finite counterexample.
- At the empty interface, two labels are enough.

**Under C, the proposed equivalence fails.** See the two trees in the review.

## Limits

- **Proofs only.** This return is a written argument with no new computation. The realizability and composition facts it uses were checked in G27-01 and G27-04.
- **Theorem 7 is withdrawn.** Width alone also gives no count of distinct tables realized by a specified family at that width.
- **No family is claimed to satisfy (W).** The connection to resolution width is stated as an open link, not a result.
- **The language is fixed.** Everything is relative to addition-only RUP with unit-propagation types. Other proof languages need their own G27-01 Theorem 1.

No archived record was read. Nothing was solved or timed.
