# AM11 — layer-varying affine chains: the linear rule decides all 32 in ≤ 1.4 s; the reachability rule's cost is unchanged, and at s = 24 its v11 certificate exceeds v11's s ≤ 20 limit

Task (todo.md AM11): layer-varying affine chains, x_j = A_j x_(j−1) + c_j b_j with a different invertible A_j per layer.
AK2's linear rule should still decide every source within 10 s with v14 certificates, and AD4's reachability rule's
cost should be unchanged.

**Verdict: confirmed.**

- **Linear rule:** all 32 sources decided correctly (16 UNSAT with v14 certificates, 16 SAT with checked models) in at most 1.41 s.
- **Reachability rule:** its cost matches AK10's fixed-map chains at the same (s, d). For example, s = 16, d = 8 takes 13.0–17.0 s here against 14.2–19.1 s with a fixed A.
- **v11's limit at s = 24.** The reachability rule's four UNSAT certificates at s = 24 are rejected by v11, whose kind is limited to s ≤ 20 (`MAX_S = 20`). They are "unchecked", not wrong.
- **No wrong answers** in either arm.

## Generator (`experiments/claude_am11_varying_chain.py`, frozen before the run)

The maps all share one subspace, which keeps the reachable set at 2^d points.

- A common invertible P.
- Per layer, A_j = P·diag(C_j, D_j)·P⁻¹, with random invertible C_j (d × d) and D_j.
- b_j = P(u_j, 0), with u_j a random nonzero d-vector.

So every layer maps V = P(GF(2)^d × 0) into itself, and the reachable set is all of V: 32 / 32 sources have |S_t| = 2^d.

The rest is AD4's layer encoding, siblings and renaming.

**Panel:** s ∈ {12, 16, 20, 24}, d ∈ {6, 8}, t = 2s, 2 seeds, both siblings: 32 sources.

**Arms:**

| Arm | Rule | Check | Clock |
|---|---|---|---|
| linear | AK2's | v14 or model evaluation | 10 s slice |
| reach | AD4's recognize + decide | v11 or model evaluation | 60 s slice |

Load average was about 24.

## Results

Results are in `experiments/results/am11-varying-chain/` (`run.json`, `run.jsonl`). Each cell lists 2 seeds × UNSAT / SAT.

| s | d | linear (CPU) | reach (CPU) | reach outcome |
|---|---|---|---|---|
| 12 | 6 | 0.06–0.11 s | 1.3–1.8 s | correct ×4 |
| 12 | 8 | 0.06–0.10 s | 4.6–6.2 s | correct ×4 |
| 16 | 6 | 0.16–0.30 s | 3.9–4.8 s | correct ×4 |
| 16 | 8 | 0.17–0.26 s | 13.0–17.0 s | correct ×4 |
| 20 | 6 | 0.36–0.63 s | 7.9–9.7 s | correct ×4 |
| 20 | 8 | 0.39–0.58 s | 29.4–36.2 s | correct ×4 |
| 24 | 6 | 0.76–1.32 s | 15.5–15.6 s | SAT ×2 correct; UNSAT ×2 **unchecked** (v11: s > 20) |
| 24 | 8 | 0.72–1.41 s | 54.2–55.9 s | SAT ×2 correct; UNSAT ×2 **unchecked** |

| | Linear | Reachability |
|---|---|---|
| Correct | 32 / 32 | 28 / 32 |
| Unchecked | 0 | 4 (all at s = 24, UNSAT) |
| Wrong | 0 | 0 |

**Cost comparison with fixed-map chains (AK10, s = 16, t = 32):**

| d | AK10, fixed A | AM11, varying A_j |
|---|---|---|
| 6 | 3.9–5.6 s | 3.9–4.8 s |
| 8 | 14.2–19.1 s | 13.0–17.0 s |

The rule probes 2^d reachable points per layer, whichever map each layer applies.

## Conclusion

AM11 is **confirmed**:

- The linear rule handles layer-varying maps as easily as fixed ones (≤ 1.41 s, v14-checked), because it tracks the reachable affine space per layer.
- The reachability rule's cost is unchanged. It is driven by 2^d, not by whether the maps vary.

The four "unchecked" UNSAT answers at s = 24 come from v11's s ≤ 20 limit on `adder_chain` certificates, a verifier bound rather than a wrong answer.
