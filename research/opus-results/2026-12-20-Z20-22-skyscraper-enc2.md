# Z20-22 — no: v7k43's Skyscraper gate does not generalise to a second encoding. On AQ4's 12 clue sets re-encoded (direct visibility + totalizer, shuffled), all 12 sources fall under the ≤ 5,000-variable trigger (512–1,608 variables), and the gate **fires on none**. It recognises only AQ4's encoding. The trigger costs nothing: v7k43 and v7k23 both decide 12 / 12, by the same routes, with a mean CPU difference of +0.09 s. 0 wrong

Task (todo.md Z20-22): does v7k43's size trigger generalise to Skyscraper encodings from other generators (so far only AQ4's family)? Report generated Skyscraper sources of another encoding, where the gate fires or declines, and a paired union run.

## Panel (`experiments/claude_z20_22_skyscraper_enc2.py`, frozen before generation in `1ec256c4f`; manifest committed before evaluation)

**Clue sets.** AQ4's 12 clue sets, captured from `AQ4.instances()` unchanged: n = 4, 5, 6; k = 0, 1; true clues (SAT) and one changed clue (UNSAT by AQ4's exhaustive search).

**Encoding 2.** Only the one-hot cells are shared with AQ4's encoding.

- **Latin constraints:** at-most-one per height in each row and column. The at-least-one per height is omitted, since it is implied.
- **Visibility, directly:** t(j, h) ↔ "cell j has height h and no earlier cell has height ≥ h", encoded by blocker clauses; vis(j) = OR of t(j, h).
- **Clue count:** exactly k visible, by a **totalizer** (AQ4 uses max-so-far chains and a sequential counter).
- **Presentation:** variables permuted and clauses shuffled, seeded; then AC17 blinding.

**Encoding check before the freeze.** V89's answer equals the clue set's truth on all 8 instances with n = 4–5.

**Evaluation.** v7k43 (Y20-13) vs v7k23, one AE6 call each (10 s clock), order alternating, v11 replay, load 21.4–23.8.

## Results

| n | Header variables | Clauses | Members (SAT / UNSAT) | v7k43 route, CPU | v7k23 route, CPU |
|---|---|---|---|---|---|
| 4 | 512 | 2,575 | 2 / 2 | probsat 0.96, v67 4.01 / 3.98, w8 1.51 | probsat 0.88, v67 3.90 / 3.97, w8 1.46 |
| 5 | 965 | 6,295 | 2 / 2 | v67 4.43–5.67 | v67 4.32–5.40 |
| 6 | 1,608 | 13,488 | 2 / 2 | v67 4.85–5.97 | v67 4.70–5.56 |

| | v7k43 | v7k23 |
|---|---|---|
| decided (12) | **12** | **12** |
| under the trigger (≤ 5,000 variables) | 12 | — |
| **certified by the Skyscraper gate** | **0** | — |
| CPU difference v7k43 − v7k23 | mean +0.09 s (−0.12 to +0.42) | |
| wrong | 0 | 0 |

**Reading.**

- **The trigger generalises, the gate does not.** The size trigger only decides whether the gate is tried. All 12 encoding-2 sources are small enough, so the gate runs. U19-24's Skyscraper route then declines every one, because it decodes AQ4's specific structure (the max-so-far chains m(j, h), the sequential-counter variables) and finds neither here.
- **The decline is cheap:** about 0.1 s on average. The union decides every member anyway, mostly by v67 in 4–6 s, against AQ4's encoding where v7k23 needed up to 7.7 s for n ≤ 7 (Y20-13).

**Answer: no.** The ≤ 5,000-variable trigger fires on the other encoding's sources as intended. The gate it guards is encoding-specific and certifies none of them, at about 0.1 s overhead and with no loss. Generalising would need a Skyscraper recogniser that works from the Latin square plus a cardinality structure per line, independent of how visibility is encoded.

Results: `experiments/results/z20-22-skyscraper-enc2/` (`manifest.json`, `eval.json`).
