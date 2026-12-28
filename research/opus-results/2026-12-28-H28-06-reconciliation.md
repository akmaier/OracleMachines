# H28-06 — Disjoint projection at every size, and what is lost from proof to original

**[04:00 review](2026-12-28-early-review.md).** The projection and fixed-point claims stand. For clause sets containing the final empty clause, the 04:00 result refutes both S_free and P_free. Requiring a concrete, symmetry-respecting tree gives a different obstruction. The all-patterns claim E_free also includes proofs with redundant additions.

Task (todo.md H28-06): reconcile the structural results. Give a theorem or counterexample about disjoint projection at every size under a stated interchangeability requirement. Identify what information is lost on passing from each proof to its original. End with one unresolved lemma.

**Result, in one sentence.** Under the interchangeability requirement below, disjoint projection onto originals holds at every size **iff** the label forgets which witness was used. That is exactly when the label is a function of the original. Keeping the witness class makes the projection overlap at every size of at least one clause (Theorem 1).

**What survives with the witness class kept:**
- **Selection.** Each original can carry one chosen class (H28-01). It can carry one chosen witness exactly when a fixed witness exists.
- **Bounded data.** Structural types with bounded data are impossible for connected Tseitin expanders when the symbols carry their arity (H28-03). The arity-free version was refuted in review.

## The requirement and the objects

- **Witnesses.** For an original F, W(F) is its models if F is satisfiable and its addition-only RUP refutations if not. A witness pair is (F, w) with w ∈ W(F).
- **Labelling.** A labelling λ assigns a label to witness pairs. Its projections are P_t = {F : some w has λ(F, w) = t}.

**Interchangeability (I).** λ(gF, gw) = λ(F, w) for every signed renaming g. This is the form in which interchangeable proofs receive equal labels, with the context transported (H28-04 Theorem 2).

**Faithfulness (Φ).** For a fixed F, λ(F, w) = λ(F, w′) only if w and w′ lie in the same Aut(F)-class. These are the classes of the [00:00 review](2026-12-28-midnight-review.md).

**Totality.** Every witness pair gets a label, so the projections cover every original that has a witness. That is every original, by resolution completeness.

## Theorem 1 — disjoint projection at every size

**Theorem 1.** Let λ be total and satisfy (I).
1. The projections P_t are pairwise disjoint **iff** λ(F, ·) is constant on W(F) for every F. Equivalently, λ factors through the original: λ(F, w) = μ(F) for an invariant μ.
2. If λ also satisfies (Φ), the projections are disjoint **iff** every original has exactly one witness class. This fails at every size of at least one clause. For each n ≥ 1, the n-clause star of the review has n + 2 classes when n ≥ 2, and the single clause (1 ∨ 2) has 2 classes.
3. A disjoint, exhaustive projection with finitely many labels exists at every size: the verdict, with two labels. Every λ satisfying part 1 is a function of the original, and so of its set of witness classes.

*Proof.*
1. P_s ∩ P_t ≠ ∅ for s ≠ t means some F has witnesses with labels s and t. (I) is not needed for this part. It ensures that μ is renaming-invariant.
2. Under (Φ), two classes of one F receive different labels, and conversely a single class gives a single label. The class counts are from the review and from H28-01's exhaustive table: {(1 ∨ 2)} has models 11, 10, 01 under the swap, which form 2 classes.
3. μ = verdict satisfies (I) and part 1. ∎

**Theorem 1 gives a counterexample at each positive clause count.** No interchangeable labelling both keeps witness classes and projects disjointly on the full domain at any positive clause count.

**Theorem 1′ (what survives when only one witness is labelled per original).** Label one witness or class per original instead of all of them:
- **Class.** An equivariant choice of one class per original always exists (H28-01 Theorem 2). With the labelling "the chosen class", projection is disjoint and exhaustive at every size, and (I) holds. It is a choice: the six archived SAT originals each have at least 2 options (H28-05).
- **Witness.** An equivariant choice of one witness exists **iff** a fixed witness exists (H28-01 Theorem 1).
  - *Models:* iff F ∧ E_H is satisfiable.
  - *Linear RUP:* iff the fixed-clause closure reaches ∅.
  - *Layered RUP:* always (H28-01 Proposition 5).
  - The smallest failures are XOR, a formula with a free variable, and the full 2-variable formula.

## The structural results in one place

| Result | Where | Status |
|---|---|---|
| interface tables are exactly what a context observes, for valid prefixes, with ∅ in the suffix | G27-01, H28-04 Theorem 1 (a) | proved |
| with arbitrary suffixes, terminal status is a second bit | H28-04 Theorem 1 (b) | proved; smallest case F = {∅} |
| equality up to renaming is interchangeability **along σ** | H28-04 Theorem 2 | proved |
| finite, exhaustive, disjoint types at a fixed labelled width, one fixed-point rule | G27-04 Theorem 4 | accepted |
| witness classes per original: n + 2 on the star; the clause-count profile merges exactly one star pair | review, H28-02 | proved |
| equivariant selection of a witness iff a fixed witness; of a class, always | H28-01 | proved |
| E and (W) differ in general. S is equivalent to (W) when symbols carry their arity | H28-03 Theorem 2 | proved |
| (W) holds for Tseitin formulas on connected expanders | H28-03 Theorem 3 | proved from the Ben-Sasson–Wigderson width bound |
| 21 archived originals with several descriptions; the 6 SAT pairs are in different classes | G27-03, H28-05 | checked |

## Information lost from each proof to its original

Each row is lost at the stated step, and the cited result shows it is not recoverable from what remains.

| Step | What is lost | Shown by |
|---|---|---|
| witness → its class (requirement I) | the witness itself, among Aut(F)-related ones, including the alignment of names | H28-04 Theorem 2: (1) and (¬1) are interchangeable only along σ |
| class → original (disjoint projection) | **which class**, when the original has several | Theorem 1; the star has n + 2 classes, 6 archived originals have at least 2 |
| original → verdict | everything except satisfiability | Theorem 1 (3) |
| complete refutation → its type | proof structure: kind, length, lemma set | G27-01 Corollary 5: every complete refutation has type ⊥. 15 archived UNSAT originals have several structures |
| prefix → its type | the exact clauses beyond their table. Arbitrary suffixes require keeping terminal status as well | H28-04 Theorem 1 |
| pattern → node types | the raw symbols alone can omit arity when it is supplied separately. The decorated tree retains its width | H28-03: the same refutation has width-1 and width-(n − 1) patterns |
| choice of a representative | nothing about the original. Symmetry alone need not force a unique choice | H28-01 Theorem 2; H28-05 |

**What is never lost:** the verdict, and the set of all witness classes. Both are determined by the original, up to transport of names. The set must retain its original as a tag for this interpretation. The set of classes, however, is not bounded in size or label count at any fixed alphabet.

## Conjecture at submission, refuted in review

> **(S_free)** There is a family of unsatisfiable CNFs such that, for every b, some member has no RUP refutation with a bounded-leaf pattern whose node tables take at most b values modulo signed renaming. The arity and the alignment are supplied as free data.

**Rationale at submission, superseded by the 04:00 review**
- **This was the proposed remaining claim.** Theorem 1 settles the projection question. H28-03 settles every other quantifier and convention:
  - with arity in the symbol, the claim holds for connected Tseitin expanders;
  - under "every pattern", Theorem 7 is false.
- **It is the step between width and variety.** It needs wide interfaces that carry many different tables, not just many variables. (W), now proved, gives the width but not the variety.
- **The known examples do not decide it.**
  - The block family has many tables on some patterns, but two on its width-0 pattern.
  - For the one-line contradictory-unit refutation, two symbols cover every pattern. This statement is specific to that proof.

## Limits

- **A written synthesis.** No new computation was run. Every cited number is from a committed output.
- **Witness languages.** Models, and addition-only RUP, linear or layered. Other certificate kinds would need their own versions of H28-04 Theorem 1.
- **Cost is excluded.** Theorem 3 of H28-03 rests on a cited width bound. Nothing about the cost of finding witnesses, fixed points or patterns is claimed.

## Sources

- [H28-01 selection](2026-12-28-H28-01-selection.md)
- [H28-02 profile](2026-12-28-H28-02-profile.md)
- [H28-03 quantifiers](2026-12-28-H28-03-quantifiers.md)
- [H28-04 context](2026-12-28-H28-04-context.md)
- [H28-05 overlaps](2026-12-28-H28-05-overlaps.md)
- [G27-01](2026-12-27-G27-01-types.md), [G27-03](2026-12-27-G27-03-multiple.md), [G27-04](2026-12-27-G27-04-restrictions.md)
- [00:00 review](2026-12-28-midnight-review.md)

Nothing was solved or timed.
