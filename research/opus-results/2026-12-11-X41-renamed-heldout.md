# X41: explicit constructions under signed renamings, on held-out renamed sources

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X41 (test on held-out inputs, after X36 / X46 / X43).

## Inputs and method

* **Held-out inputs.** All of W24's renamed weak-PHP UNSAT sources: 44 in all, from W24's prepared directory.
  * **W10 panel (36):** Sinz, totalizer, bubble and commander at k = 2, 3, 4 and n = 12, 24, 48.
  * **W14 panel (8):** its `wphp_bubble` / `wphp_commander` renamings.
  * These were generated and renamed by W10 / W14's own code, not by this experiment.
* **Recovery.** X46's procedure, unchanged in substance:
  1. recognition by sign-free key multisets (tolerant of clause order);
  2. flips from unique keys, then group propagation;
  3. confirmation by clause-multiset equality.
* **Families.** X46's list (order, Sinz, adder), extended by:
  * V62 totalizer → W93's certificate;
  * V72 bubble → W44;
  * V72 commander → W70.
* **Output.** The certificate is emitted in **oracle-cert-4** form (X43: one carrier proof plus signed refs) and checked by `verifier/verify_certificate_v4.py` on the source's bytes.
* **Command:** `python3 -m experiments.claude_x41_renamed_heldout W24DIR`

## Result

| family | sources | recognized | verified | within 10 s | still open in W106 (cold v3) before |
|---|---|---|---|---|---|
| Sinz | 9 | 9 | **9** | 9 | 5 (3_24, 3_48, 4_12, 4_24, 4_48) |
| totalizer | 9 | 9 | **9** | 9 | 1 (4_48) |
| bubble | 13 | 13 | **13** | 13 | 1 (4_48) |
| commander | 13 | 13 | **13** | 13 | 3 (3_48, 4_24, 4_48) |
| **total** | **44** | 44 | **44** | **44** (≤ 5.1 s) | **10** |

* **All 44 held-out renamed sources are certified on their own bytes, each within 5.1 s** (recovery plus v4 check).
* Every flip set was determined by unique keys alone. These families have no XOR gates, so no propagation and no free choices were needed.
* **10 of the 44 had been left open by W106's frozen cold protocol v3.** That protocol tries the plain, W52-oriented and pigeon-first un-flip routes, each in a fresh 10 s process. They fail on renamed Sinz at k ≥ 3, totalizer / bubble at k = 4 and commander at k ≥ 3.
  * Recognition by regeneration, plus the family's explicit construction, closes all ten. W24's cold total would move from 337 toward **347 / 380** with such a step (X44 measures it under one clock).
* **No recognition error.** Each source matched exactly its own family. A false match would have been caught by the multiset confirmation and the verifier.

## Files

* Code: `experiments/claude_x41_renamed_heldout.py`, plus X46's `recover(..., want_g=True)` option
* Result: `experiments/results/x41-renamed-heldout/run.json`
