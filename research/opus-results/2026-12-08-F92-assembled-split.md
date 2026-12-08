# F92: assembled kernels inside the split

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F90.

* **Base revision:** `eba94723`.
* **Replay command (~45 min):** `python3 -m experiments.claude_f92_assembled_split`
* **Code:** [`experiments/claude_f92_assembled_split.py`](../../experiments/claude_f92_assembled_split.py).
* **Output:** [`run.json`](../../experiments/results/claude-f92-assembled-split/run.json).
* **Load.** About 5–7, with F84 and F86 running.

## Change

F83's reduced step, built from F66's source with F70's and F83's
replacements plus two more. No earlier file is changed.

1. **One probe pass.** One full discover + replay per cover index yields:
   * the exclusions;
   * F73's signatures;
   * per port, its diagonal and exclusion under its group's choice (ports
     in no group: from probe 0);
   * the blocks.
2. **Assembled kernels.** Each surviving joint cover's kernel is
   **assembled** from those values (F90: identical to replay on 3,469
   kernels). It is then refuted exactly as `strong_unsat` refutes its first
   strong layer: further discover/replay layers while a certificate is
   found, then the selector. If the probe pass declines, the step falls
   back to `strong_unsat`.

The cap is 1,024, applied after reduction (F83).

## Results (F75's route with this step, 10 s, verdicts checked by `trial()`)

| set | inputs | decided | CPU when decided (min / median / max) | before |
|---|---:|---:|---|---|
| family 2 UNSAT (F80) | 14 | **11** | 1.35 / 2.54 / **4.71 s** | 9 / 14 (F83, cap 512) |
| g = 10 UNSAT (F76) | 18 | **18** | 1.69 / 2.02 / **5.26 s** | 18 / 18, max 8.27 s (F76) |
| F75's 1,169 | 1,169 | as F75 | max **4.51 s** | max 6.55 s (F75) |

* **On F75's 1,169: 0 lost, 0 gained, 0 step changes.**
* **Family 2 newly decided:** f2_g6_17 and f2_g7_23, the two F89 found to
  be only cap-bound.
* **Still undecided:** f2_g7_29 (1,120 covers left), f2_g8_19 (3,584) and
  f2_g8_20 (3,360). All are over the cap of 1,024; F90 projected 6.5 s and
  about 24–25 s for them.
* **g = 10's worst case falls from 8.27 to 5.26 s**, a margin of 4.7 s, and
  the union's maximum from 6.55 to 4.51 s.

## Reading

* Assembly removes the per-kernel replay, which was the dominant per-kernel
  cost. Combined with F83's cap after reduction, g = 10 on F18's family and
  11 of 14 family-2 refutations fit with at least 4.7 s to spare.
* **Soundness.**
  * The probes keep full replays, so each (group, cover) pair is validated
    by the router's replay checks.
  * Kernels are assembled under locality (F81: 0 / 12,272 mismatches) and
    were identical to replay on 3,469 kernels (F90).
  * The certificates (F67, F74, F85) are unchanged and rebuild kernels by
    replay.
* **F91** (cap 1,024 without assembly) is now of limited interest: with
  assembly, the cap is the binding limit only for f2_g7_29.
* **F93** is added: a freeze with this step, including g = 10 and family 2.
