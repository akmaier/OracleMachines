# K28-06 — Which local equivalences partition original CNFs?

Task (todo.md K28-06): reconcile the claims for original coverage. Give a precise theorem about which local equivalences can induce a disjoint, exhaustive partition of original CNFs on both verdicts. Treat proof selection, orbit selection and all proofs separately. State any missing assumption and end with one falsifiable lemma.

**Answer.**
- **A local equivalence alone does not label a witness.** Node tables up to renaming become a label of a model or refutation only together with a *tree rule*: which tree, which exposures, and whether order or names enter. This is the missing assumption.
- **With a tree rule fixed, one theorem (Theorem 1) decides every case:**
  - **All proofs.** The partition is disjoint exactly when the witness label is constant on each original's witnesses.
  - **Orbit selection.** It always gives a disjoint, exhaustive and renaming-invariant partition, provided the label is renaming-invariant. The partition depends on a choice.
  - **Proof selection.** It is always disjoint and exhaustive. It is renaming-invariant only under the conditions of H28-01.
- **Which labels pass under all proofs?** Every local label examined so far is either a function of the original or overlaps:
  - **Overlapping labels** (Table 2):
    - the least vocabulary of a supplied prefix ([K28-01](2026-12-28-K28-01-single.md)): P_d gives 3 and P_d with (¬x₁) gives 2;
    - the least vocabulary of a model ([K28-05](2026-12-28-K28-05-models.md)): the star F₂ gives 1 or 2;
    - every witness-faithful label (the midnight review).
  - **Functions of the original** (Table 2):
    - the minimum over refutations, which is at most 2 by the 08:00 review;
    - the units-first model labelling, which depends only on F and a variable order.

## Objects

**Witnesses.** W(F) is the set of completed models M(F, a) of F if F is satisfiable (K28-05), and otherwise its accepted addition-only RUP refutations over the original variables. A refutation is represented by its normalized prefix record set, with the final line kept separate.

**Local equivalence.** A *local equivalence* is a rule E that classifies node tables: G27-01 tables on an interface, up to signed renaming, unsigned renaming or fixed names.

**Tree rule.** A *tree rule* τ chooses, for each witness w, a tree within caps (L, D) and its exposures.

**Witness label.** Together these give λ_{E,τ}(w), the labelled tree, or any function of it, for example:
- the set of classes used;
- the largest number of classes at one arity.

The *least-vocabulary* label replaces τ by the minimum over all trees.

**Renaming invariance.** λ is *renaming-invariant* if λ(gw) = λ(w) for every signed renaming g of the variables, applied to the original and the witness together.

**Projection.** P_t = {F : some witness of F, or the selected one, has label t}.

## Theorem 1

**Theorem 1.** Let λ be a total witness label. On both verdicts:
1. **All proofs.** The sets P_t are exhaustive. They are pairwise disjoint **iff** λ is constant on W(F) for every F. In that case λ factors through the original, as λ(w) = μ(F).
2. **Orbit selection.** Let o(F) be an Aut(F)-orbit of witnesses, chosen equivariantly; such a choice always exists ([H28-01](2026-12-28-H28-01-selection.md) Theorem 2). If λ is renaming-invariant, then λ(o(F)) is well defined, and the sets P_t are disjoint, exhaustive and closed under renaming. The partition depends on the choice of o, unless λ is constant on W(F).
3. **Proof selection.** For any selection s(F) ∈ W(F), the sets P_t are disjoint and exhaustive.
   - They are closed under renaming if s is equivariant and λ is renaming-invariant. An equivariant s exists **iff** every F has an Aut(F)-fixed witness (H28-01 Theorem 1).
   - Without that, closure under renaming holds exactly when λ ∘ s is constant on renaming classes of originals. Selecting a witness within a chosen orbit achieves this, which reduces to case 2.

*Proof.*
- (1) Two sets P_t and P_u share F iff F has witnesses labelled t and u.
- (2) Renaming invariance makes λ constant on each orbit. Equivariance of o makes λ(o(gF)) = λ(g·o(F)) = λ(o(F)).
- (3) Each original has one label. The renaming statements are H28-01 together with (2). ∎

**The tree rule matters for renaming invariance.**
- **A minimum is invariant.** The least-vocabulary label is a minimum over all trees, so it is renaming-invariant.
- **A naming rule is not.** A tree rule that uses variable names is not. The units-first tree of K28-05 orders the units by name; under unsigned labels its labelling separates models within one witness class.
- **Under signed labels it is the same for all models of F**, but it changes when F is renamed, since the shape follows the order.

## Table 2 · The local labels examined so far

| Label of a witness | Verdict | Constant on W(F)? | All proofs | Orbit selection | Proof selection |
|---|---|---|---|---|---|
| least classes per arity of the supplied prefix, (L, D) = (1, 2) | UNSAT | **no**: P_d gives 3 (K28-01); the same original with the redundant line (¬x₁) gives 2 | overlaps on P_d | disjoint, invariant, by choice | disjoint; invariant only with a fixed refutation |
| the same, at (2, 2) or (1, 3) | UNSAT | not established. No supplied example needs three ([K28-03](2026-12-28-K28-03-caps.md)), but 1 versus 2 can still differ between refutations | open | as above | as above |
| least classes per arity, minimized over all refutations over the original variables, (1, 2) | UNSAT | **yes**, by definition. It is at most 2 for every original, by the 08:00 review's two-unit refutation | disjoint; values in {1, 2} | — | — |
| one interpretation shared by all refutations of a family | UNSAT | a property of the family, not a witness label. A_d and B_d need three together, two each ([K28-02](2026-12-28-K28-02-ab.md)) | — | — | — |
| ordered proof up to simultaneous renaming, or all prefix tables with one alignment | UNSAT | **no**: G_m has C(m+2, 2) classes ([K28-04](2026-12-28-K28-04-prefixes.md)) | overlaps | disjoint, by choice | disjoint; invariant only with a fixed ordering |
| final table, or any observation of a complete proof | UNSAT | **yes**: one class | disjoint; this is the verdict | — | — |
| least signed classes per arity of M(F, a) | SAT | **no**: the star F₂ has models needing 1 and models needing 2 (K28-05) | overlaps on F₂ | disjoint, by choice | disjoint; invariant on the star (3 fixed models), not on XOR |
| units-first labelling, signed | SAT | **yes** for a fixed variable order (K28-05 Theorem 1) | disjoint, but a function of F and the order | — | — |
| witness class (model up to Aut(F)) | SAT | **no**: n + 2 classes on the star (midnight review) | overlaps | disjoint, by choice | disjoint; invariant on the star, not on XOR |

**Reading the table.**
- **Under all proofs**, only two kinds of label project disjointly:
  - labels already determined by the original, such as a minimum over its witnesses, the verdict, or the observation of a complete proof;
  - labels whose tree rule ignores the witness, as in units-first.

  Every label that retains something of the particular witness overlaps on an explicit original, and does so on both verdicts:
  - on UNSAT: the supplied vocabulary, or the order;
  - on SAT: the per-model vocabulary, or the witness class.
- **Orbit selection** turns any renaming-invariant label into a partition. But it records a chosen orbit, not the witness supplied.
- **Proof selection** additionally needs a fixed witness for invariance. The star has one, while XOR, G_m's orderings and prime-cycle trees do not.

## Missing assumptions

1. **The tree rule.** A local equivalence on tables does not label a witness until the tree, the exposures, and any naming or order are fixed.
   - The same witness can get different vocabularies under different trees. On B₃, K28-02's chain tree uses two classes per arity, while the review's trace-first tree uses C, F and B at arity 3.
   - So "a local equivalence partitions originals" is a statement about the pair (E, τ).
2. **The witness format.**
   - **Lines.** The counts assume lines over the original variables. Extension variables change the short-clause counting of J28-02 Theorem 2 (08:00 review).
   - **The final line.** It is kept separate. If □ is available as a record, the constant-conflict construction applies, and 1 or 2 symbols suffice for every prefix.
   - **Models.** They are represented as units added to the original; other model formats are not covered.
3. **What partition means.** Disjoint and exhaustive covers only originals with a witness, which is all of them on both verdicts. It says nothing about finding witnesses, their size, or running time.

## Falsifiable lemma

> **Lemma (R).** Let L ≥ 2 or D ≥ 3. Every normalized record set that conflicts by unit propagation from the empty assignment has a tree with leaves of at most L records and nodes of at most D children, whose G27-01 tables, under some permitted exposures, fall into at most two classes up to signed renaming at every arity.

**Status.**
- **Supported by:**
  - the explicit trees for A_d, B_d and P_d at every d ≥ 3 (K28-03);
  - the exhaustive search over the 19 conflicting cube prefixes at d = 3 with two or three special premises;
  - the review's three-symbol construction, which bounds the count by three.
- **Falsified by:** a single record set together with an exhaustive check over its trees, which the K28-03 dynamic program performs for up to about twelve records.
- **What it would settle.**
  - If Lemma (R) holds, the per-prefix three-table distinction exists only at (L, D) = (1, 2).
  - If it fails, the counterexample measures how far the binary argument of K28-01 extends.

## Limits

- **A written synthesis.** Every number is taken from committed outputs of K28-01 to K28-05 and the cited reviews. No new computation was done.
- **Witness formats.** Addition-only RUP refutations and models as units. No other proof systems or witness formats are covered.
- **Excluded.** The cost of finding witnesses, trees, fixed points or orbit representatives, and every size or running-time claim.
