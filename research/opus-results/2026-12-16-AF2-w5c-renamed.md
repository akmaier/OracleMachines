# AF2 (claim holds to n = 48): Renamed W5C (X75: variables permuted, signs flipped, clauses shuffled) is certified by recovering commander's groups, registers and running-sum chain from the signed clauses, then AE2's proof and verifier v12. Every hole is recovered (32 / 48 / 64) and every certificate verifies. Route + verification fits the 10 s clock at n = 32 (2.2 + 1.3 s) and n = 48 (6.4 + 3.1 s), but not at n = 64 (13.0 s route alone; load ≈ 6)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF2.

## Route (`experiments/claude_af2_w5c_renamed.py`, base `574325683`)

**Input:** W5C(n) = V72.wphp(5, n, UNSAT, 'commander') under X75.transform (seed `af2:w5c:<n>`).

| stage | what it does |
|---|---|
| parse | verify_model.read_dimacs |
| holes | X60.holes_of |
| recover | per hole, from the signed clauses (a clause's negated literals are its body): group of each pigeon literal = its unique binary partner c[1]; c[j] = the head of the clause whose body is j literals of the group; R_h[j] = the common head of (¬c_h[j] ∨ ·) and (¬R_{h−1}[j] ∨ ·); group order from the binary links between the groups' R[1] |
| proof | the hole's literals ordered group by group in chain order; AE2's proof (group gadget lemmas by relativised V89, AE1-style chain) for hole 0; the other holes are signed references |
| local order | every hole's local clauses, and the literals inside each, listed by structural position, so v12's canon_signed coincides across holes (AE7's lesson) |
| check | verifier v12 on the original bytes |

**Results file:** `run.json` `9a75e471…`. Load 5.9–6.9.

## Result

| n | bytes | holes recovered | parse | holes | recover | proof + refs | **route** | proof lines | v12 | route + verify |
|---|---|---|---|---|---|---|---|---|---|---|
| 32 | 2.9 MB | 32 / 32 | 0.18 | 0.44 | 0.95 | 0.63 | **2.20 s** | 2,133 | ok, 1.35 s | **3.55 s ✓** |
| 48 | 7.0 MB | 48 / 48 | 0.65 | 1.24 | 2.76 | 1.71 | **6.36 s** | 3,187 | ok, 3.05 s | **9.41 s ✓** |
| 64 | 12.7 MB | 64 / 64 | 1.29 | 2.96 | 4.82 | 3.95 | 13.01 s | 4,311 | ok, 6.15 s | 19.2 s ✗ |

* **All three certificates verify,** each with one carrier proof and n − 1 signed references accepted at the first attempt, thanks to the structural local order.
* **Proofs are a little longer than AE2's canonical ones** (2,133 vs 2,050 at n = 32), because V89's gadget refutations depend on the clause order it is given.

## Reading

* **The claim holds at n = 32 and 48 and fails at n = 64.** Every stage grows roughly linearly in the 2.9–12.7 MB of input. At n = 64, recovery (4.8 s) plus proof building (3.9 s) alone exceed the clock.
* **Two savings would fix it:**
  * Recover one hole and match the others by clause signature. Recovery would drop by about 1/n of its cost per hole, as AF11 proposes for totalizer.
  * Reuse the group gadget lemmas across groups of the same size: one CDCL per (size, s) instead of one per group.
* **Together with AE2,** commander-encoded capacity UNSAT is decidable with checked certificates both on canonical bytes and under renaming, inside the clock up to n = 48 at this load.

## Files

* Code: `experiments/claude_af2_w5c_renamed.py`
* Results: `experiments/results/af2-w5c-renamed/run.json`
