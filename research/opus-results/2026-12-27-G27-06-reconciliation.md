# G27-06 — Reconciling the positive and the impossibility claims

Task (todo.md G27-06): after G27-02 to G27-05, give the strongest supported theorem and its quantifiers. Show separately:
- the covered proof objects;
- the original SAT and UNSAT inputs;
- the overlaps;
- the genuine remainder.

End with the single most consequential unresolved proposition.

**The two claims, reconciled.** They are both true, about different quantities, and they meet at one open proposition.

**The positive claim is true for rules.** One fixed composition rule types every addition-only RUP proof object at every depth and size. At each interface width the types form a finite, exhaustive and disjoint set that equals what a surrounding proof can observe.

**The impossibility claim is true for data:**
- At growing interface width, no finite set of types can carry all observable distinctions.
- A finite set of rules with *bounded data per step* suffices for a family exactly when its refutations have bounded-width gluing patterns.
- Whether some unsatisfiable family forces unbounded width is open.

## The strongest supported theorem

**Theorem (G27-01 Theorems 1 and 3, G27-04 Theorem 4, G27-05 Theorems 5 and 7).** Restrict to addition-only RUP and unit-propagation types of pieces with their lemmas (R2, R5). Let contexts add premises and lemmas over the interface and fresh variables (R3). Then:

1. **(Exact observation)** For every piece (D, X) and every piece (D′, X), every context accepts D and D′ alike **iff** τ_X(D) = τ_X(D′). If the tables differ, a context of at most |X| + 2 premises and the empty clause separates them.
2. **(One rule, every depth)** For every finite gluing pattern whose glued pieces share only interface variables (R1), the type of every node is the least fixed point of its children's types restricted to its interface.
3. **(Finite at each width)** For every w, the set T_w of types at width ≤ w is finite, with at most (4^w + 1)^(3^w) members. It is also large: at least 2^(2^w)/(2^w·w!) up to signed renaming. Every pattern with all interfaces ≤ w (R4) is typed exhaustively and disjointly by T_w.
4. **(No finite set of data-level types)** For every k there is a w with more than k types at width w. Hence every partition into k labels that must determine the type merges two observably different pieces.
5. **(Reduction)** For a family of formulas, a finite-type scheme with bounded data per gluing step exists **iff** the family's refutations admit gluing patterns of bounded leaf size and bounded interface width. The direction from unbounded width to failure is a sketch, stated as part of (W) below.

**Quantifiers.** The theorem quantifies over pieces, contexts, patterns, k and w. It says nothing about which formula families have bounded-width patterns.

**What each restriction costs.** G27-04 gives a checked smallest failing case for dropping each of R1–R5.

## Covered proof objects

| Proof object | Covered by the theorem? | Type it receives |
|---|---|---|
| RUP lemma sequences and their prefixes | **yes** | the table of formula plus prefix on the chosen interface |
| complete RUP refutations | **yes** | constant ⊥ on every interface (G27-01 Corollary 5) |
| extended RUP (definitions plus RUP) | **yes** | definition variables are internal and hidden like any other |
| satisfying assignments | **yes** | the restriction of the assignment to the interface |
| adder-chain, capacity-Hall, counting, Hall, XOR, eo-XOR, ek-XOR, mod-q and transcript certificates | **no** | other proof languages. They need their own version of the exact-observation theorem (item 1) |
| deletion proofs (DRAT) | **no** | G27-04 R2: contexts that may delete observe more |

## Original inputs

**The population.** I22-05's 307 indexed originals, as surveyed by [G27-03](2026-12-27-G27-03-multiple.md). This is 312 checked originals less K22-04's December 14 trial originals, which have no index entry.

| | SAT | UNSAT | Total |
|---|---:|---:|---:|
| indexed originals | 164 | 143 | 307 |
| **covered:** a checked proof object in a covered language | **164** (models) | **96** (RUP or extended RUP) | **260** |
| only a certificate in another language | 0 | **47** | 47 |
| two or more different checked descriptions | 6 | 15 | 21 |
| two descriptions **of different covered type** | **6** | **0** | 6 |

**The 47 UNSAT originals in other languages:**

| Certificate kind | Originals |
|---|---:|
| capacity Hall | 18 |
| eo-XOR | 9 |
| eo-mod-q | 5 |
| ek-XOR | 4 |
| transcript mod q | 4 |
| counting | 3 |
| XOR | 2 |
| Hall | 1 |
| lit-counting | 1 |

They are not *uncovered inputs*. They are inputs whose archived proof lies outside the language of the theorem.

## Overlaps

- **SAT: the type projection overlaps.** All six SAT originals with two checked models carry two different types, on any interface that contains a variable where the models differ (5 to 37,964 such variables).
- **UNSAT, structure: overlaps.** Fifteen originals carry two or more different checked descriptions:
  - 12 extended RUP plus RUP;
  - 2 adder chain plus RUP;
  - random3__200_12 with two RUP proofs sharing 143 of about 12,000 lemmas.
- **UNSAT, complete type: no overlap.** Every complete refutation has type ⊥. The 15 structural overlaps collapse to one complete type per original.
- **Where structure becomes visible.** It becomes a type difference only in prefixes. G27-01 gives the example inside one proof: the original prefix of 164_15 and its trimmed version have the same type at the shared conclusion but differ globally on 261 dropped lemmas.

## Genuine remainder

**Mathematical:**
- **Interface width.** Whether bounded-width gluing patterns exist for every refutable family. This is proposition (W) below.
- **Fresh variables.** The exact observational equivalence when contexts may not use fresh variables. G27-04 shows it lies strictly between equal conflict entries and equal tables.
- **Other proof languages.** Their versions of the exact-observation theorem (item 1), for the nine languages above and for DRAT.

**Evidential:**
- **Uniqueness.** For the 286 originals with one checked description, the archive does not show uniqueness. Any refutable original with a refutation has others, and any SAT original with two models has two witness types.
- **Outside the survey.** K22-04's trial originals and the 22 X251 labels without checked files.
- **Plain and blinded variants.** The six pairs in K20-13 are probably renamings of each other. That was not tested.

## The single most consequential unresolved proposition

> **(W)** There is a family of unsatisfiable CNFs such that, for every w, some member has no RUP refutation whose clause set can be glued from pieces of bounded size along interfaces of at most w variables.

**If (W) holds:** for that family, every finite set of proof types with bounded data per step fails. That is the impossibility claim in its strongest meaningful form.

**If (W) fails for every family:** finitely many rule-types with bounded data suffice for every refutation. The rule is the one fixed-point rule, and the data is bounded by |T_w|.

**Why it is the decisive one:**
- It is the only remaining premise in the reduction.
- The other open items change only the language or the observation, not the answer.

**The nearest known tool** is resolution width lower bounds (Ben-Sasson and Wigderson). Whether wide clauses force wide interfaces under bounded leaves is exactly the missing link, and it has not been proved here.

## Sources

- [G27-01 interface types](2026-12-27-G27-01-types.md)
- [G27-02 the two counting theorems](2026-12-27-G27-02-counts.md)
- [G27-03 multiple descriptions](2026-12-27-G27-03-multiple.md)
- [G27-04 restrictions](2026-12-27-G27-04-restrictions.md)
- [G27-05 impossibility](2026-12-27-G27-05-impossibility.md)

The counts above are from `experiments/results/g27-03-multiple/survey.csv` (`56f120d2…`). Grouping its 143 UNSAT rows by kind gives 96 with a RUP or extended-RUP proof and 47 with only another kind.

No new computation was run; nothing was solved or timed.
