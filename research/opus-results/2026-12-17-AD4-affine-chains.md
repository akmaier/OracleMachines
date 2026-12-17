# AD4 — affine GF(2) chains: a reachability rule decides all 72, CDCL first fails at s = 10 (not s = 8)

Task (todo.md AD4, an untouched family): chains whose layers apply one fixed affine map over GF(2),
x_j = A x_(j−1) ⊕ c_j·b, with s ≥ 8, exceed V89 CDCL's 10 s while a reachability rule decides them with checked
certificates. Frozen generator and rule before the panel, SAT / UNSAT siblings per size, both arms under one clock, and
the size where CDCL first fails.

**Verdict: partly confirmed.**

- **The rule:** decides all 72 sources correctly within the 10 s clock, at most 5.2 s. Every UNSAT certificate is accepted by verifier v11, both in-process and through its CLI.
- **CDCL:** decides every SAT sibling and every UNSAT sibling up to s = 8. It first fails at s = 10 (d = 6), and fails on all UNSAT siblings with s ≥ 12 and d ≥ 4, and with s = 16.
- **So the threshold is s = 10, not s = 8.** At s = 8 CDCL needs at most 3.6 s.

## Protocol (frozen at `56649f091`, before the panel ran)

All code is in `experiments/claude_ad4_affine_chain.py`.

**Generator.**

- A = P · diag(C, D) · P⁻¹ and b = P e₁, where:
  - C is the companion matrix of a random degree-d polynomial with a nonzero constant term;
  - D is a random invertible matrix;
  - P is a random invertible s × s matrix.
- So A is invertible and dense, and the Krylov space V = span(b, Ab, …) has dimension exactly d.
- Reachable sets: S_j = all of V once j ≥ d, so |S_t| = 2^d.
- Siblings: UNSAT R = S_t; SAT R = S_t minus one point.
- **Layer encoding.** Bit i of x_j is an XOR chain of c_j (if b_i = 1) and the bits of x_(j−1) in row i of A, in a seeded order, with Tseitin partial sums.
- Each formula is under a signed variable permutation and a clause shuffle (`AB3.signed_perm`).
- **Panel:** s ∈ {4, 6, 8, 10, 12, 14, 16}, d ∈ {2, 4, 6} with d < s, t = 2s, 2 seeds, both siblings: 72 sources, 1,868–17,360 clauses at s ≥ 8.

**Rule.** It uses no variable numbers, signs or clause order:

1. **Units → x₀.**
2. **Layer.** The layer is the unconsumed clauses that touch the current interface B_(j−1). Y is their other variables.
3. **Control.** The first y in Y, private to the layer, such that propagating each reachable v and y = 0 / 1 assigns all of Y without conflict.
4. **Interface.** B_j is the variables of Y used outside the layer; it must have exactly s of them.
5. **Image.** S_j is the propagated image of S_(j−1) × {0, 1}.
6. **End.** The remainder must be end clauses over B_t.

SAT gives the path back from a free point; the model is checked by clause evaluation.

UNSAT gives an `oracle-cert-11` / `adder_chain` certificate: v11's layered reachability format, which assumes nothing adder-specific. It holds the X[j] literal lists, the control per layer, and clause indices for the units, each layer and the end clauses. It is checked by `verify_certificate_v11.check_chain`.

**Arms** (one 10 s CPU slice each via `V93.run_slice`, with the decision and the certificate check inside the slice):

| Arm | Decision | Certificate check |
|---|---|---|
| rule | recognize + decide | v11 (UNSAT) or clause evaluation (SAT) |
| cdcl | V89 CDCL | `verify_rup_array.check_rup` of its learned-clause proof (UNSAT) or clause evaluation (SAT) |

**Replay outside the clock:** every rule UNSAT certificate was written as `.cnf` + `.cert.json` and run through `verifier/verify_certificate_v11.py`.

The load average was about 20–22 (other host processes).

## Results

Results are in `experiments/results/ad4-affine-chain/` (`run.json`, `run.jsonl`). Each cell lists the 2 seeds as UNSAT / SAT pairs.

| s | d | rule (UNSAT, SAT ×2) | CDCL UNSAT | CDCL SAT | plain RUP lines for the same argument |
|---|---|---|---|---|---|
| 4 | 2 | ≤ 0.01 s | 0.17, 0.03 s | ≤ 0.02 s | 787 |
| 6 | 2 / 4 | ≤ 0.05 s | 0.11–0.18 s | ≤ 0.06 s | 3,977 / 14,165 |
| 8 | 2 | ≤ 0.04 s | 0.44, 0.47 s | ≤ 0.08 s | 10,125 |
| 8 | 4 | ≤ 0.18 s | 1.37, 0.71 s | ≤ 0.04 s | 71,704 |
| 8 | 6 | ≤ 0.59 s | 3.57, 3.04 s | ≤ 0.59 s | 209,158 |
| 10 | 2 | ≤ 0.10 s | 1.85, 1.28 s | ≤ 0.21 s | 20,416 |
| 10 | 4 | ≤ 0.28 s | 5.50, 6.04 s | ≤ 0.43 s | 185,762 |
| **10** | **6** | ≤ 0.91 s | **timeout, timeout** | ≤ 0.44 s | 1,128,556 |
| 12 | 2 | ≤ 0.15 s | 3.96, 7.71 s | ≤ 0.76 s | 39,868 |
| 12 | 4 | ≤ 0.52 s | timeout ×2 | ≤ 1.17 s | 363,631 |
| 12 | 6 | ≤ 1.97 s | timeout ×2 | ≤ 1.04 s | 3,210,945 |
| 14 | 2 | ≤ 0.27 s | 7.53 s, timeout | ≤ 0.58 s | 62,555 |
| 14 | 4 | ≤ 0.89 s | timeout ×2 | ≤ 1.35 s | 715,189 |
| 14 | 6 | ≤ 3.48 s | timeout ×2 | ≤ 4.09 s | 6,784,110 |
| 16 | 2 | ≤ 0.47 s | timeout ×2 | ≤ 5.33 s | 105,762 |
| 16 | 4 | ≤ 1.35 s | timeout ×2 | ≤ 5.35 s | 1,128,832 |
| 16 | 6 | ≤ 5.17 s | timeout ×2 | ≤ 4.30 s | 12,393,238 |

**Totals.**

| | Rule | CDCL |
|---|---|---|
| Correct | 72 / 72 (36 UNSAT + 36 SAT) | 55 / 72: all 36 SAT, 19 UNSAT, 17 timeouts |
| Wrong | 0 | 0 |
| CPU | 54.2 s | 253.9 s |

The rule's 36 UNSAT certificates were all accepted by v11's CLI (36 / 36).

**Where CDCL first fails:**

- the first timeout is at s = 10, d = 6, on both UNSAT seeds;
- from s = 12 it fails every UNSAT sibling with d ≥ 4;
- at s = 16 it fails every UNSAT sibling, including d = 2.

CDCL never fails a SAT sibling: there 2^(t−d) control vectors reach the free point.

## Notes

- **Why v11 and not RUP.** The same reachability argument written as a plain RUP proof (prefix-tree lemmas per dead prefix of S_j over the live prefixes of S_(j−1)) needs about |dead(S_j)| · |live(S_(j−1))| lines per layer. That ranges from 787 to 12.4 million lines (last column). At s = 8, d = 4 a 56k-line proof already took 23 s in `check_rup` (pilot). v11's checker recomputes the reachable sets by propagation instead, so it costs about as much as the rule itself.
- **The RUP form was checked at small sizes:** `decide_rup` on s = 6, d = 2, t = 12 gives 3,576 lines, accepted by `check_rup`.
- **The rule is generic over layered propagation-complete chains, not over GF(2).** It does not know the map is linear. Its cost grows with |S_j| = 2^d (5.2 s at s = 16, d = 6), so d ≥ 8 would exceed the clock in this Python implementation. A rule that exploits linearity (track V by a basis, certify parity invariants) would not.

## Conclusion

AD4 is **partly confirmed**:

- **Confirmed:** the reachability rule decides every affine chain in the panel with a checked v11 certificate within 10 s, on renamed, shuffled inputs.
- **Confirmed, with a shifted threshold:** CDCL exceeds 10 s on these chains, but on the UNSAT siblings only, and first at s = 10 (d = 6), not s = 8. It exceeds 10 s on all UNSAT siblings from s = 12 with d ≥ 4 and from s = 16 with any d.
