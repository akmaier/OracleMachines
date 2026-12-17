# AN12 — generic layer-varying chains (no common invariant subspace): the linear rule decides all 16 (full-rank hull), CPU linear in the 2^s end clauses

Task (todo.md AN12, an AM11 follow-up): layer-varying chains whose layers preserve no common subspace (generic A_j) have
reachable sets of size 2^s. The linear rule should still decide them, with UNSAT only when the end clauses cover the whole
affine hull, and its CPU should stay polynomial.

**Verdict: confirmed.**

- **Full hull.** On all 16 sources the reachable affine hull is all of GF(2)^s (dim D_t = s, 16 / 16).
- **Decisions.** The linear rule decides every source correctly:
  - **UNSAT:** all 2^s points excluded; the certificate has no derived equations, and v14 enumerates the 2^s solutions against the end clauses.
  - **SAT:** one point left free; checked model.
- **CPU:** at most 2.7 s at s = 16. It grows about 4× per +2 in s, in line with the 2^s end clauses that make up most of the input, so it is linear in the input size.

## Generator (`experiments/claude_an12_generic_chain.py`, frozen before the run)

- **Per layer:** A_j is a random invertible s × s matrix and b_j a random nonzero vector (seed `an12:map:<seed>`).
- **Encoding:** AD4's, through AM11's encoder.
- **Siblings:** UNSAT R = all 2^s points; SAT R = all but one, seeded.
- **Inputs** get the signed permutation.
- **Panel:** s ∈ {10, 12, 14, 16}, t = 2s, 2 seeds, both siblings: 16 sources.
- **Arm:** the linear rule (`AK2.arm`, 10 s slice, v14 or model check). Load average was about 25.

## Results

Results are in `experiments/results/an12-generic-chain/` (`run.json`, `run.jsonl`).

| s | end clauses | dim D_t | linear CPU (UNSAT / SAT, 2 seeds) | outcomes |
|---|---|---|---|---|
| 10 | 1,024 / 1,023 | 10 | 0.07, 0.05, 0.07, 0.05 s | correct ×4 |
| 12 | 4,096 / 4,095 | 12 | 0.21, 0.14, 0.20, 0.12 s | correct ×4 |
| 14 | 16,384 / 16,383 | 14 | 0.68, 0.37, 0.72, 0.38 s | correct ×4 |
| 16 | 65,536 / 65,535 | 16 | 2.69, 1.38, 2.69, 1.23 s | correct ×4 |

All 16 are correct (8 UNSAT, 8 SAT), with 0 wrong.

## Conclusion

AN12 is **confirmed**. With no common invariant subspace, the reachable hull is the whole space. The linear rule still decides every chain: UNSAT exactly when the end clauses exclude all 2^s points, with a v14 certificate that is pure enumeration. Its cost is proportional to the input's 2^s end clauses, so polynomial in the formula size. Larger s would make the formulas themselves exponential.
