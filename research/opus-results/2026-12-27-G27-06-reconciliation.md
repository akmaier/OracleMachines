# G27-06 — Reconciling the positive and the impossibility claims

**[December 28 review](2026-12-28-midnight-review.md).** **Item 5 and the equivalence with (W) are withdrawn.** A family of contradictory unit pairs separates their quantifiers. Items 1–4 use the fixed-interface and termination qualifications in the review. The 260 figure counts formats, including 17 extended-only records whose definitions need separate validation. The six SAT pairs are distinct under symmetries of their original formulas. Only the RUP part of an UNSAT certificate falls under the RUP theorem.

Task (todo.md G27-06): after G27-02 to G27-05, give the strongest supported theorem and its quantifiers. Show separately:
- the covered proof objects;
- the original SAT and UNSAT inputs;
- the overlaps;
- the genuine remainder.

End with the single most consequential unresolved proposition.

**Scope after review.** Fixed labelled interfaces admit a finite classification. Growing interfaces can require unboundedly many data values. The proposed equivalence for bounded symbols fails.

**The positive claim is true for rules.** One fixed composition rule types every addition-only RUP proof object at every depth and size. At each interface width the types form a finite, exhaustive and disjoint set that equals what a surrounding proof can observe.

**The impossibility claim is true for data:**
- At growing interface width, no finite set of types can carry all observable distinctions.
- A bound on the width of one pattern per formula does not bound the width of every pattern of that formula.
- Whether some unsatisfiable family forces unbounded width is open.

## The strongest supported theorem

**Reviewed claims.** Items 1–4 assume valid open prefixes, labelled interfaces with specified wiring, addition-only RUP and fresh context variables. Width bounds on the table count refer to a fixed width.

1. **(Exact observation)** For every piece (D, X) and every piece (D′, X), every context accepts D and D′ alike **iff** τ_X(D) = τ_X(D′). If the tables differ, a context of at most |X| + 2 premises and the empty clause separates them.
2. **(One rule, every depth)** For every finite gluing pattern whose glued pieces share only interface variables (R1), the type of every node is the least fixed point of its children's types restricted to its interface.
3. **(Finite at each width)** For every w, the set T_w of types at width ≤ w is finite, with at most (4^w + 1)^(3^w) members. It is also large: at least 2^(2^w)/(2^w·w!) up to signed renaming. Every pattern with all interfaces ≤ w (R4) is typed exhaustively and disjointly by T_w.
4. **(No finite set of data-level types)** For every k there is a w with more than k types at width w. Hence every partition into k labels that must determine the type merges two observably different pieces.
5. **(Withdrawn reduction)** Theorem 7 fails on the contradictory-unit family in the review.

**Quantifiers.** The theorem quantifies over pieces, contexts, patterns, k and w. It says nothing about which formula families have bounded-width patterns.

**What each restriction costs.** G27-04 gives examples for R1–R5. Global minimality remains unproved.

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

**The population.** I22-05 indexes 307 originals as surveyed by [G27-03](2026-12-27-G27-03-multiple.md). Of the six K22-04 originals, 02582 was indexed and five others were outside this survey.

| | SAT | UNSAT | Total |
|---|---:|---:|---:|
| indexed originals | 164 | 143 | 307 |
| **represented:** model, RUP or extended RUP format | **164** | **96** (79 ordinary, 17 extended only) | **260** |
| only a certificate in another language | 0 | **47** | 47 |
| two or more different checked descriptions | 6 | 15 | 21 |
| model pairs separated by a signed symmetry invariant of the original | **6** | outside scope | 6 |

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

- **SAT.** The six pairs are distinct on any fixed labelled interface exposing a differing bit. On full models, even allowing signed symmetries of the original preserves their distinction.
- **UNSAT, structure: overlaps.** Fifteen originals carry two or more different checked descriptions:
  - 12 extended RUP plus RUP;
  - 2 adder chain plus RUP;
  - random3__200_12 with two RUP proofs sharing 143 of about 12,000 lemmas.
- **UNSAT, complete RUP type.** A completed RUP refutation gives a conflict at every assignment. This does not classify the other certificate languages.
- **Where structure becomes visible.** It becomes a type difference only in prefixes. G27-01 gives the example inside one proof: the original prefix of 164_15 and its trimmed version have the same type at the shared conclusion but differ globally on 261 dropped lemmas.

## Genuine remainder

**Mathematical:**
- **Interface width.** Whether bounded-width gluing patterns exist for every refutable family. This is proposition (W) below.
- **Fresh variables.** The exact observational equivalence when contexts may not use fresh variables. G27-04 shows it lies strictly between equal conflict entries and equal tables.
- **Other proof languages.** Their versions of the exact-observation theorem (item 1), for the nine languages above and for DRAT.

**Evidential:**
- **Uniqueness.** For the 286 originals with one checked description, the archive does not show uniqueness. Any refutable original with a refutation has others, and any SAT original with two models has two witness types.
- **Outside the survey.** Five K22-04 trial originals and the 22 X251 labels without checked files.
- **Plain and blinded variants.** The six pairs in K20-13 are probably renamings of each other. That was not tested.

## Question retained from the submission

(W) asks whether some family lacks a uniform bound on the interface width of even its best decompositions, with a uniform leaf bound. Theorem 7 instead tests coverage of every decomposition. The [counterexample](2026-12-28-midnight-review.md) separates the questions. Any use of (W) must specify the leaf measure, allowed node arity, treatment of original premises and whether the interface is supplied independently.

## Sources

- [G27-01 interface types](2026-12-27-G27-01-types.md)
- [G27-02 the two counting theorems](2026-12-27-G27-02-counts.md)
- [G27-03 multiple descriptions](2026-12-27-G27-03-multiple.md)
- [G27-04 restrictions](2026-12-27-G27-04-restrictions.md)
- [G27-05 impossibility](2026-12-27-G27-05-impossibility.md)

The counts above are from `experiments/results/g27-03-multiple/survey.csv` (`56f120d2…`). Grouping its 143 UNSAT rows by kind gives 96 with a RUP or extended-RUP proof and 47 with only another kind.

No new computation was run; nothing was solved or timed.
