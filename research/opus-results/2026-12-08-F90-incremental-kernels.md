# F90: incremental strong-kernel construction (prototype)

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F89.

* **Base revision:** `85b41bd1`.
* **Replay command (~15 min):** `python3 -m experiments.claude_f90_incremental_kernels`
* **Code:** [`experiments/claude_f90_incremental_kernels.py`](../../experiments/claude_f90_incremental_kernels.py).
* **Output:** [`run.json`](../../experiments/results/claude-f90-incremental-kernels/run.json).
* **Load.** About 5–6, with F84 and F86's trace running.

## Idea

`replay`'s strong lane goes through the active tables in block order. For
each it appends `tuple(diagonal[s] for s in eligible)`, where eligible is
enabled minus excluded, when every eligible diagonal is nonzero. Then it
normalizes.

Under locality (F81: 0 mismatches in 12,272 checks), a port's diagonal and
exclusion depend only on its group's cover; ports in no group depend on
nothing. So every kernel can be **assembled** from probe values, without a
replay:

* **Probes.** One discover + replay per cover index (as F66), recording for
  each port its diagonal (`terms[s][0]`, else 0), whether it is excluded,
  and the blocks.
* **`assemble(combo)`.** The strong clause list in block order, from each
  port's values under its group's choice, then `physical_normalize`.

## Results

Every representative, non-pruned cover (the covers the split builds) was
checked: the assembled kernel against the replayed one (`C17.strong_kernel`,
sorted clauses). For the 5 undecided family-2 inputs, 64 covers each.

| set | inputs | kernels checked | identical | assemble / kernel | replay / kernel |
|---|---:|---:|---:|---:|---:|
| g = 7 (F18 family) | 11 | 355 | **355** | 0.0030 s | 0.0093 s |
| g = 8 | 12 | 513 | **513** | 0.0035 s | 0.0102 s |
| g = 9 | 10 | 856 | **856** | 0.0042 s | 0.0130 s |
| family 2, decided | 9 | 1,425 | **1,425** | 0.0037 s | 0.0110 s |
| family 2, undecided | 5 | 320 | **320** | 0.0040 s | 0.0121 s |

**All 3,469 assembled kernels are identical to the replayed ones.**
Assembly is about **3× cheaper** than the build it replaces.

## Projected effect on F89's 5 undecided inputs

Assembly plus F89's selector cost per kernel, times the surviving covers:

| input | covers left | projected split (F89, replay) | **projected split (assembly)** |
|---|---:|---:|---:|
| f2_g6_17 | 660 | 7.1 s | **about 3.2 s** |
| f2_g7_23 | 576 | 8.2 s | **about 3.2 s** |
| f2_g7_29 | 1,120 | 15.1 s | **about 6.5 s** |
| f2_g8_19 | 3,584 | 59.6 s | about 24 s |
| f2_g8_20 | 3,360 | 58.0 s | about 25 s |

## Reading

* **Assembly removes the per-kernel replay.** With cap 1,024 (F91), three of
  the five would fit comfortably. The g = 8 pair still needs about 2.5×
  more.
* **Soundness.** The router's per-cover replay validation is not repeated.
  * Each (group, cover) pair is validated on some probe.
  * The cover-independent checks are the same for every cover (F58).
  * Locality makes the per-group values valid in any combination; F81
    checked this directly.
  * A production version should keep, per split, at least the probes'
    full replays, as here. Certificates are unaffected: F67, F74 and F85
    rebuild kernels by replay.
* **F92** is added to integrate assembly into the split step and measure
  it end to end.
