# G27-04 — Exhaustive, disjoint and compositional at every depth, and where each restriction bites

**[December 28 review](2026-12-28-midnight-review.md).** Use labelled tables together with the signed identifications of the shared variables. Renaming classes in isolation do not determine a composite. Restrict Theorem 4 to valid open prefixes or contexts ending in an empty clause. The examples below are witnesses of failure. No universal minimality claim is accepted.

Task (todo.md G27-04): for the proof language stated in G27-01, prove exhaustiveness and disjointness, including repeated composition, or exhibit a precise failing case. Identify every restriction needed for the result to extend beyond the example family.

**Result:**
- **Positive theorem.** Under five explicit restrictions, interface types partition all pieces and all glued composites at every depth. Exactly one type per piece belongs to a finite set T_w. The type is exactly what a surrounding proof observes, and one fixed rule computes every composite's type.
- **Failing cases.** Dropping any one restriction breaks a stated property. Each has a smallest failing case, checked by computation and, where a context separates, by the unchanged `check_rup`.

| Restriction | Property it protects | Smallest failing case without it |
|---|---|---|
| **R1** glued pieces share only interface variables | composition from types | (1 ∨ h) glued with (¬h ∨ 2), versus the same with h renamed apart: equal part types, different glued types |
| **R2** additions only | type determines observation | {(1), (1 ∨ 2)} and {(1)}: equal tables, different after deleting (1) |
| **R3** contexts may use fresh variables | type = observation (Theorem 1) | width 2: different tables, and **none of the 256** interface-only premise sets separates them. Width 3: equal conflict entries, yet an interface-only context separates them |
| **R4** interface width ≤ w at every node | finiteness | the history family: m + 1 types at width 6 + 3m |
| **R5** types are unit-propagation types of pieces *with their lemmas* | composition by the fixed point | three propagation-complete inequalities in an odd cycle: semantically UNSAT, but the fixed point has no conflict until a lemma is added |

## The positive theorem

**Setting.** RUP with additions only, the [G27-01](2026-12-27-G27-01-types.md) definitions and its Lemma 1 and Theorems 1 and 3.

**A gluing pattern** is a finite rooted tree:
- leaves are pieces (D, X);
- each inner node glues its children's clause sets and declares an interface Y contained in the union of the children's interfaces;
- the rest of the children's variables become internal.

**Theorem 4.** Assume R1–R5:
- **(R1)** at every node, any two children share only variables that lie in both their interfaces, and no hidden variable is shared higher up;
- **(R2–R3)** contexts add premises and lemmas over the interface and fresh variables, and acceptance by RUP is observed;
- **(R4)** every interface has at most w variables;
- **(R5)** the type of a node is the unit-propagation table of its clause set, lemmas included.

Then:
1. **Exhaustive and disjoint.** Every leaf and every node has exactly one type in T_w, a set of at most (4^w + 1)^(3^w) tables. Modulo signed renaming there are at least 2^(2^w)/(2^w·w!) types.
2. **Exactly observable.** Two nodes with the same type are interchangeable in every context. Two with different types are separated by a context with at most |Y| + 2 premises and the empty clause.
3. **One rule at every depth.** A node's type is the least fixed point of its children's types restricted to Y. No other information about the children enters.
4. **Repeated composition.** The type of a pattern of any depth and size is computed bottom-up by this rule. Every intermediate value stays in T_w.

*Proof.*
- (1) τ_Y is a function into the finite set of tables on Y, and Proposition 6 of G27-01 gives the bounds.
- (2) is G27-01 Theorem 1, which uses R2 and R3.
- (3) is G27-01 Theorem 3. Its hypothesis is R1, and restricting the fixed point to Y keeps it a function of the children's types.
- (4) follows by induction on the tree: each node satisfies R1 and R4, so (3) applies at every level. ∎

**What the theorem does not say:**
- **Which formulas have such a pattern.** Every formula has the trivial one-leaf pattern, with its whole clause set as one piece and Y = ∅. Restrictions on leaf size and w are what make the question nontrivial.
- **How proofs are found or how long they are.** Proof length is invisible to types (G27-01 Corollary 4).

## The failing cases

All are computed in `cases.json`. The separating contexts were run through `check_rup`.

**R1, shared internal variables.**
- D₁ = {(1 ∨ 3)} with X₁ = {1}, and D₂ = {(¬3 ∨ 2)} with X₂ = {2}, where 3 is hidden in both.
- Renaming D₂'s hidden 3 to 4 leaves its type on {2} unchanged.
- The glued types on {1, 2} differ. With 3 shared, ¬1 derives 2; renamed apart, it derives nothing.
- The context ¬1, ¬2, then ∅, is accepted for the shared gluing and rejected for the renamed one.
- So the composite is not a function of the part types when pieces share internal variables.

**R2, deletions.**
- {(1), (1 ∨ 2)} and {(1)} have the same table on {1, 2}: the second clause is absorbed.
- After the context deletes (1), the remainders {(1 ∨ 2)} and ∅ have different tables.
- With deletions (DRAT), a context sees the clause set itself, not only its closure. `check_rup` has no deletion, so the case compares the tables of the remainders.

**R3, fresh variables.**
- **Width 2: the table is finer than interface-only observation.** a = {(1 ∨ 2), (1 ∨ ¬2)} and b = {(1 ∨ 3), (1 ∨ ¬3)}, with 3 hidden.
  - Under ¬2, a derives 1 and b does not, so the tables differ.
  - All **256** premise sets over {1, 2} give the same verdict for both. Lemmas over the interface reduce to such premise sets, since each RUP check is a conflict question for one more set over the interface.
  - So no interface-only context separates them. The fresh-variable context ¬2, (¬1 ∨ 4), (¬1 ∨ ¬4), then ∅, is accepted for a and rejected for b.
- **Width 3: interface-only observation is finer than the conflict entries.**
  - {(1 ∨ 2), (1 ∨ 3)} and {(1 ∨ 2), (1 ∨ ¬2 ∨ 3)} have identical conflict entries on {1, 2, 3}.
  - The interface-only context ¬3, (¬1 ∨ 2), (¬1 ∨ ¬2), then ∅, is accepted for the first and rejected for the second.
  - At width 2, an exhaustive search over the 1,350 pieces of at most three clauses of width two or three, with one hidden variable, found no such pair.
- **What follows.** Without fresh variables the exact observational equivalence lies strictly between "equal conflict entries" and "equal tables". Its characterization is **open**. Theorem 4's partition then still exists, but it separates some pieces that no context can tell apart.

**R4, bounded width.** The history family of [G27-02](2026-12-27-G27-02-counts.md) glues m copies of two piece types. On the interface of all probed spokes, width 6 + 3m, the composite has m + 1 types up to renaming, unbounded in m. With that interface hidden down to the terminals, there is one type.

**R5, unit-propagation types rather than semantic types.** Two failures, one in each direction:
- **Same semantics, different type.** The depth-2 palette expansion (G27-02) has the semantic relation of a single edge (443 conflict entries) but only 368 unit-propagation conflict entries. A surrounding RUP proof sees the difference until lemmas complete the piece.
- **Semantic types do not compose by the fixed point.**
  - The three pieces {(1 ∨ 2), (¬1 ∨ ¬2)}, {(2 ∨ 3), (¬2 ∨ ¬3)} and {(3 ∨ 1), (¬3 ∨ ¬1)} are each propagation complete on their two variables. Their table equals their semantic table.
  - Glued, they are unsatisfiable, an odd cycle of inequalities. Yet the fixed point of their tables at Y = ∅ has no conflict, and `check_rup` rejects the empty clause alone.
  - The proof (1), ∅ is accepted. The composite's type changes only when the glued piece carries that lemma.
- **Consequences.**
  - Semantic types compose by a different exact rule, relational join and projection. That rule is also finite at bounded width.
  - Choosing it means a type no longer equals what a surrounding RUP proof observes.
  - The two type systems coincide only on patterns whose glued pieces are made complete by their own lemmas. Producing those lemmas is proof content.

## Every restriction for going beyond the example family

1. **R1, disjoint internals** at every gluing.
2. **R2, additions only**, or with deletions, types of the final database together with the deleted clauses.
3. **R3, fresh variables in contexts**, or an exact characterization of interface-only observation, which is open.
4. **R4, bounded interface width.** This is the restriction that decides finiteness.
5. **R5, one fixed notion of type and its matching composition rule:** unit propagation with the fixed point, or semantics with join and projection. They differ on both counts above.
6. **The proof language.** Extended RUP definitions are allowed as internal variables, since they are hidden like any other. A stronger checker on the context side, such as extended resolution steps over the interface, would change what is observable. It needs its own Theorem 1.

**The decisive question for G27-05/06** is R4: whether some family's refutations need patterns with unbounded interface width. R1–R3 and R5 are choices of language. R4 is a property of the formulas and of their proofs.

## Limits

- **Small cases only.** The R2 and R3 cases are the smallest found by the searches above, and the R3 search is exhaustive only at width 2 with one hidden variable. The other cases are constructed by hand and checked.
- **R4 is illustrated, not proved necessary in general.** The illustration is one family (G27-02). That some *refutable* family forces unbounded width in every pattern is not proved here.
- **No archive input.** Nothing archived was read, solved or timed.

## Reproduce

```sh
python3 -B -m experiments.claude_g27_04_restrictions   # about 1 min, exits 0 when every case is as stated
```

- **Module:** [`experiments/claude_g27_04_restrictions.py`](../../experiments/claude_g27_04_restrictions.py) (`ef77c814…`), base `9a207f533`. It imports `UP`, `table` and `norm` from G27-01 (`52eeb29d…`) and `check_rup` unchanged.
- **Output:** [`experiments/results/g27-04-restrictions/cases.json`](../../experiments/results/g27-04-restrictions/cases.json) (`e615cf04…`). Two runs were byte-identical.
