# J28-06 — Proof coverage and original coverage, reconciled

**[08:00 review](2026-12-28-morning-review.md).** Lemma Q is false. A shared alphabet of three labels is sufficient for all supplied prefix sets and necessary for singleton leaves and binary joins. The bound is on node tables in a chosen grouping, with arity and wiring given. It does not bound the number of ordered proof classes.

Task (todo.md J28-06): for each proposed equivalence, distinguish all proofs, one selected proof and one selected orbit per original. Prove what survives projection to original CNFs on both verdicts. Name the strongest remaining false or unproved implication and end with one precise lemma.

**Result:**
- **One rule decides projection.** Whatever the equivalence, the three quantifiers behave the same way (Theorem 1):
  - projecting **all** proofs is disjoint exactly when the label is constant on each original's witnesses;
  - **one selected orbit** always projects disjointly and respects symmetry;
  - **one selected proof** projects disjointly, but respects symmetry only when a fixed witness exists.
- **The equivalences differ only in which case they fall into** (table below).
- **Observational equivalence is the only nontrivial-looking equivalence that is constant on witnesses.** It is constant because on complete proofs it collapses to the verdict (Proposition 2).
- **The strongest remaining false implication** is "an equivariantly chosen orbit yields an equivariantly chosen proof", which is false under caps. The prefix claim below was open at submission.

## The objects

For an original F:
- **Witnesses W(F):** its models if F is satisfiable; its accepted addition-only RUP refutations if not.
- **Symmetries:** Aut(F), the signed renamings preserving F.
- **Labelling:** a labelling λ is *invariant* if λ(gF, gw) = λ(F, w). Its projections are P_t = {F : some w has λ(F, w) = t}.

**The three quantifiers:**
- **all proofs:** P_t uses every w ∈ W(F);
- **one selected proof:** a map s with s(F) ∈ W(F), equivariant when s(gF) = g·s(F);
- **one selected orbit:** a map o with o(F) an Aut(F)-orbit in W(F), equivariant likewise.

## Theorem 1 — the rule

Let λ be an invariant total labelling, that is, an equivalence on witnesses.
1. **All proofs.** Projection is disjoint **iff** λ(F, ·) is constant on W(F) for every F. The label is then a function of the original ([H28-06](2026-12-28-H28-06-reconciliation.md) Theorem 1).
2. **One selected orbit.** An equivariant o exists for every F with a witness ([H28-01](2026-12-28-H28-01-selection.md) Theorem 2). With the common label λ(F, w) of w in o(F), projection is disjoint and exhaustive. It is a choice: when F has several orbits, symmetry does not single one out.
3. **One selected proof.** An equivariant s exists **iff** some witness of F is fixed by Aut(F) (H28-01 Theorem 1). Projection is then disjoint. Without a fixed witness, any selection must break a symmetry.
4. **Selection versus orbit, for trees.** The same holds one level down, for decompositions of a fixed witness.
   - A chosen tree must be fixed by the stabilizer, which under caps requires the block chains of [J28-05](2026-12-28-J28-05-names.md) Theorem A, and Theorem B for names.
   - A chosen orbit of trees always exists. Under caps below a prime p, it has a multiple of p members ([J28-01](2026-12-28-J28-01-orbits.md)).

*Proof.*
- (1) is the definition of overlap.
- (2) and (3) are H28-01. Equivariance transports the choice along renamings, and the stabilizer must fix the image.
- (4) applies the same argument to the action of the stabilizer on trees. ∎

## The equivalences under the rule

| Equivalence on witnesses | All proofs: constant on W(F)? | One selected proof, equivariant | One selected orbit |
|---|---|---|---|
| **SAT: model up to Aut(F)** | no. The star has n + 2 classes, and all six archived pairs have at least 2 ([H28-05](2026-12-28-H28-05-overlaps.md)) | iff F ∧ E_H is satisfiable. Fails for XOR and for a free variable | always |
| **UNSAT: ordered sequence up to simultaneous renaming** | no. G_m has C(m + 2, 2) classes of one record set ([J28-04](2026-12-28-J28-04-order.md)) | linear proofs: iff the fixed-clause closure reaches □ (H28-01 Corollary 4). For G_m, not computed | always |
| **UNSAT: normalized record set** | no in general. G27-03 found 15 archived originals with several structures. Constant on the permutations of the specified G_m records | a fixed set exists by taking the union of the invariant layers of H28-01 Proposition 5. A fixed sequence is a stronger requirement | always |
| **UNSAT: tree, or node tables per arity** | no. Every-tree classification is unbounded (04:00 review), and one record set has many tree types | only if a fixed tree exists: J28-05 Theorem A for grouping, Theorem B for names | always, at the cost of p or more trees per orbit under caps below p |
| **observational equivalence** (all contexts, complete proofs) | **yes**, trivially (Proposition 2) | all accepted proofs give the same observation. Equivariant selection of a concrete proof still requires a fixed point | always |
| **verdict** | yes | — | — |

**Proposition 2.** On complete accepted refutations, observational equivalence under the contexts of [H28-04](2026-12-28-H28-04-context.md) and J28-04 has one class per original. Every context accepts every complete proof. On valid incomplete prefixes it is determined by the table of the record set and the terminal status (H28-04 Theorem 1). Equal record sets with different terminal bits may be distinguished. On complete accepted refutations the observation is constant.
*Proof.* RUP is monotone in the premises, and `check_rup` stops at the first □. ∎

## What survives projection to originals

**Satisfiable originals.**
- **Survive:** the verdict, and the **set** of witness classes. Both are invariant functions of the original.
- **Survives as a choice only:** one equivariantly selected class.
- **Survives only with a fixed model:** one selected model.
- **Overlaps:** every class-faithful labelling of all models. It overlaps at every size of at least one clause (H28-06 Theorem 1), and on all six archived pairs.

**Unsatisfiable originals.**
- **Survive:**
  - the verdict;
  - the set of record-set classes, of ordered classes and of tree types. These are invariant functions of F up to transport and can have more than one element;
  - observational equivalence, which is the verdict.
- **Survives only with a fixed witness:** one selected proof. For linear proofs the fixed-clause closure decides it; layered proofs always have one.
- **One selected tree** survives only under the J28-05 conditions, and the names only under Theorem B.
- **Overlaps:** every labelling faithful to the order, the record set or the tree type, on any original with two inequivalent refutations. An extra weakening changes the normalized record set only if it is new and non-tautological. For example, take all nonempty normalized clauses on two variables as premises and restrict lemmas to those variables. Every completed refutation has the same normalized record set, including □, even though each unit premise omits a variable.

**In short.** When all proofs count, disjoint projection is equivalent to factorization through the original. Selecting a proof orbit changes the domain. The common label on the chosen orbit is then itself a function of the original.

## The strongest remaining implications

**False:**
- **"An equivariantly chosen orbit yields an equivariantly chosen proof."** False for models (XOR), linear refutations (the full 2-variable formula), ordered sequences (on G_m's record set, S_m moves every accepted ordering, as its x-lines are distinct) and trees under caps (prime cycles).
- **"Observable distinctions between proofs project to the original."** True only trivially, since on complete proofs observation is the verdict (Proposition 2). Order is observable only through invalid sequences (J28-04).

**Open at submission, now refuted by the 08:00 review.** Whether, with the final empty line kept separate, every refutation still admits a bounded tree description. [J28-03](2026-12-28-J28-03-final.md) reduced this to originals refuted by unit propagation alone. If it fails, the two-symbol bound of the 04:00 review depends on the final empty line being available to subtrees.

> **Lemma (Q).** Fix L ≥ 1 and D ≥ 2. There is a family (F_n) of CNFs, each refuted by unit propagation from the empty assignment, such that for every b there is an n where every tree of the clause set of F_n — a laminar family without unary nodes, leaves of at most L clauses, at most D children, interfaces between the shared variables and the variables below — has more than b pairwise inequivalent G27-01 tables, up to signed renaming, at one interface arity.

**Status:**
- **Known not to be witnessed by:** the Horn chain, opposite units and O_d.
  - On the first two, one or two tables per arity suffice (J28-03).
  - On O_d, two tables suffice with L ≥ 2 by the repaired chain (J28-03 Lemma 2), and are necessary (J28-02).
- **Where to look.** A 26-record inclusion-minimal core was found. The review uses the existing 53-record trace directly.

## Limits

- **A written synthesis.** No new computation. Every cited number is from a committed output of H28-01 to H28-06 or J28-01 to J28-05.
- **Proof formats.** Witnesses are models, and addition-only RUP refutations, ordered, as record sets or as trees. Deletion and other proof systems are not covered.
- **Excluded:** the cost of finding witnesses, fixed points, trees or names, and every size or running-time claim.
