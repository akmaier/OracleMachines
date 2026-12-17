# AL6 — an independent GF(2) checker agrees with v14 on all 24 certificates and all 40 tampers

Task (todo.md AL6): an independently written GF(2) checker (a new file, not sharing v14's code) gives v14's verdicts on
AK2's 24 certificates and on 40 tampers (index dropped or duplicated, rhs flipped, foreign variable, end clause
removed, solution bound exceeded).

**Verdict: confirmed.** The two checkers agree on all 64 cases, with 0 disagreements:

- **AK2's certificates:** both accept all 24.
- **Tampers:** both reject all 35 corrupting tampers, and both accept the 5 acceptance-preserving controls (X reversed).

## The independent checker

`verifier/verify_gf2_independent.py` is new. It imports nothing from v14 (or from any verifier).

**Same acceptance rules** as v14 states them:

1. Every source equation is implied clause by clause.
2. Every derived equation is an exact GF(2) sum lying over X.
3. The derived system is inconsistent, or each of its (at most 2^20) solutions falsifies a source clause over X.

**Different implementation:**

| Part | v14 | Independent checker |
|---|---|---|
| Equations and sums | sets XOR-ed in place | sorted tuples, sums by a Counter of multiplicities mod 2 |
| Derived system | integer bitmasks, Gauss–Jordan elimination | lists of 0/1 coefficients, forward elimination with row swaps |
| Solutions | iterated over free bits with integer masks | enumerated recursively over the free columns |
| Excluded points | integer bitmasks | 0/1 tuples |

## Panel (`experiments/claude_al6_gf2_independent.py`)

**Certificates:** AK2's 24 UNSAT sources (s = 20–32, d = 8–12), regenerated with the frozen build, rule and decision.

**Tampers:** 8 kinds on 5 base certificates (seed 0 at s = 20 with d = 8, 10, 12, and at s = 24 with d = 8, 10):

| kind | change | v14 | independent |
|---|---|---|---|
| index_dropped | first index of derived equation 0 removed | 0 / 5 accept | 0 / 5 |
| index_duplicated | that index listed twice (it cancels) | 0 / 5 | 0 / 5 |
| rhs_flipped | right-hand side of an equation that derived equation 0 uses | 0 / 5 | 0 / 5 |
| foreign_variable | an equation variable replaced by one absent from the source | 0 / 5 | 0 / 5 |
| end_clause_removed | one end clause deleted from the source | 0 / 5 | 0 / 5 |
| bound_exceeded | all derived equations removed (2^s > 2^20 solutions) | 0 / 5 | 0 / 5 |
| derived_removed | derived equation 0 removed (uncovered solutions) | 0 / 5 | 0 / 5 |
| X_shuffled (control) | X reversed; nothing else changes | **5 / 5 accept** | **5 / 5** |

**Cost** on the 24 originals (in-process): v14 13.7 s, independent checker 15.7 s.

Results are in `experiments/results/al6-gf2-independent/` (`run.json`, `run.jsonl`). Load average was about 20.

## Conclusion

AL6 is **confirmed**. A second, independently coded GF(2) cover checker gives exactly v14's verdicts on AK2's 24 certificates and on 40 tampers, including the acceptance-preserving controls. That makes v14's acceptance of the affine-chain refutations a doubly checked result.
