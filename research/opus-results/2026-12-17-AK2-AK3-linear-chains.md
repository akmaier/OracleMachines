# AK2 / AK3 — AD4's affine chains at s = 20–32: a linear rule decides all 48 (UNSAT via GF(2) sums, SAT via a linear solve); CDCL decides none

Tasks (todo.md):

- **AK2** (checked UNSAT refutation): AD4's affine chains beyond its rule's reach (s = 20–32, d = 8–12) are refuted within 10 s by a linearity-aware rule. The rule tracks V by a basis and certifies the parity invariants h·x_j = 0, with size polynomial in s and t, not 2^d.
- **AK3** (SAT recovery): the SAT siblings get a checked model within 10 s by solving for the control bits, where V89 CDCL times out.

**Verdicts.**

- **AK2: confirmed with a substituted certificate format.** All 24 UNSAT sources are refuted in 0.65–5.67 s, and v14 accepts all 24 certificates, in-process and through its CLI. The format is a native GF(2) certificate (new verifier v14), not v13 extended RUP; see "Why not v13 extended RUP".
- **AK3: confirmed.** All 24 SAT sources get a model in 0.47–3.83 s, checked on every clause. V89 CDCL decides **0 of 48** within 10 s, SAT or UNSAT.

## Protocol (frozen at `12f4468e5`, before the panel ran)

All code is in `experiments/claude_ak2_linear_chain.py`.

**Generator.** AD4's own `affine` / `affine_map`, with siblings from the Krylov space V. Since t = 2s ≥ d, the reachable set is all of V.

- UNSAT sibling: R = V.
- SAT sibling: R = V minus one seeded point.
- Inputs get the signed permutation and clause shuffle.
- **Panel:** s ∈ {20, 24, 28, 32}, d ∈ {8, 10, 12}, 2 seeds, both siblings: 48 sources with 29,075–135,712 clauses.

**Rule.** It uses no variable numbers, signs or clause order:

1. **Units → x₀.**
2. **Layer peel,** as AD4.
3. **XOR recognition.** The layer's clauses, grouped by variable set, must each be a full parity expansion; otherwise the rule declines.
4. **Sparse Gauss–Jordan elimination.**
   - Outputs pivot first, then private variables in ascending order of occurrence count. Equation combinations are tracked as bitsets.
   - Private variables left without a pivot are the layer's controls.
   - Leftover non-pivot rows must be empty.
   - The result is x_j = M_j x_(j−1) + G_j u_j + r_j.
5. **Reachable affine space:** p_j = M_j p_(j−1) + r_j, with basis D_j from M_j D_(j−1) + cols(G_j).
6. **Enumeration:** the rule enumerates p_t + span(D_t) against the end clauses.

**Certificates.**

- **SAT:** the controls come from the linear system x_t = w. Then every variable is set forward from the pivot rows, and the model is checked by clause evaluation.
- **UNSAT:**
  1. For each h in a basis of D_t⊥, take h_j = h M_t … M_(j+1).
  2. Sum, per layer, the output rows' equation combinations over supp(h_j). The controls cancel, since h_j G_j = 0.
  3. Add the units of x₀ in supp(h_0).
  4. The result is a GF(2) sum of source XOR equations equal to h·x_t = h·p_t.
  5. The certificate is `oracle-cert-14` / `gf2_cover`, with X = B_t.

**Verifier v14** (`verifier/verify_certificate_v14.py`, new; v1–v13 unchanged):

1. **Source equations.** Every listed equation must be implied syntactically: all clauses of its parity expansion are in the source (arity ≤ 8; units allowed).
2. **Derived equations.** Each is the GF(2) sum of listed equations, and must lie over X.
3. **Elimination.** The derived system is reduced by Gaussian elimination.
4. **Enumeration.** Every solution (at most 2^20) must falsify a source clause over X.

Soundness follows because each step only derives facts that hold in every model.

**Arms** (one 10 s CPU slice each, with the decision and its check inside the slice):

| Arm | Decision | Check |
|---|---|---|
| linear | the rule above | v14 (UNSAT) or clause evaluation (SAT) |
| cdcl | V89 CDCL | `verify_rup_array` on its proof (UNSAT) or clause evaluation (SAT) |

UNSAT certificates were also replayed through v14's CLI, outside the clock. Load average was about 23–28 (other host processes).

## Results

Results are in `experiments/results/ak2-linear-chain/` (`run.json`, `run.jsonl`). Each size has 2 seeds.

| s | d | linear UNSAT | linear SAT | CDCL (all 4) | derived terms (max) |
|---|---|---|---|---|---|
| 20 | 8 / 10 / 12 | 0.65–1.15 s | 0.47–0.68 s | timeout | 50,360 / 40,872 / 33,274 |
| 24 | 8 / 10 / 12 | 1.12–1.77 s | 0.85–1.09 s | timeout | 105,512 / 87,856 / 81,851 |
| 28 | 8 / 10 / 12 | 2.33–3.01 s | 1.47–1.68 s | timeout | 216,836 / 198,634 / 173,520 |
| 32 | 8 / 10 / 12 | 4.30–5.67 s | 2.20–3.83 s | timeout | 376,960 / 348,501 / 321,972 |

**Totals.**

| | Linear | CDCL |
|---|---|---|
| Decided | 48 / 48 (24 UNSAT + 24 SAT) | 0 / 48 (48 timeouts) |
| Wrong | 0 | 0 |
| CPU | 91.8 s | 486.8 s |

v14's CLI accepted 24 / 24 certificates, in at most 2.4 s wall time.

**Certificate size.** About (s − d) · t · (equations per layer), with no dependence on 2^d. The derived terms even fall slightly with d, since there are fewer functionals. At s = 32 that is 3.2–3.8·10⁵ equation indices for 12–24 functionals. The rule's CPU grows with s (about s³ from the sparse elimination over t = 2s layers) and barely with d. Compare AD4's v11 route, whose cost grows as 2^d: 5.2 s already at s = 16, d = 6.

**Tampers** (on s = 20, d = 8, seed 0), all rejected by v14:

| Change | v14 reason |
|---|---|
| One index dropped from a derived equation | variable outside X |
| One source equation's right-hand side flipped | clause missing from the source |
| One derived equation removed | a solution falsifies no source clause |
| One end clause removed from the source | a solution falsifies no source clause |

## Why not v13 extended RUP (the row's named format)

Certifying the parity invariants as RUP needs Gaussian elimination in extended resolution. Each sum of two XOR facts needs fresh XOR definitions plus a case split per merged variable, about 12 lines per variable.

| s | XOR steps per layer | lines per layer | layers | total lines |
|---|---|---|---|---|
| 20 | ≈ 2,400 | ≈ 15k | 40 | ≈ 6·10⁵ |
| 32 | ≈ 12,000 | ≈ 74k | 64 | ≈ 4.7·10⁶ |

That would exceed 10 s in the Python checkers (AI8's M7, at 126k lines, took 52 s). These figures are estimated, not built.

The native format keeps the certificate as equation indices. It is checked by set-XOR sums and one 2^d enumeration, so the check costs at most about 1 s in-process.

## Conclusion

- **AK2: confirmed in substance.** A linearity-aware rule refutes all 24 UNSAT affine chains at s = 20–32, d = 8–12 within 10 s, at most 5.7 s. Its certificates are polynomial in s and t and independent of 2^d, and are checked by a new GF(2) verifier (v14) instead of v13 extended RUP.
- **AK3: confirmed.** A linear solve for the controls recovers checked models for all 24 SAT siblings in at most 3.8 s, where V89 CDCL times out on every source.
