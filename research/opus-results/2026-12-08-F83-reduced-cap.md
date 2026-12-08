# F83: cap after reduction, with class-representative collapse

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F80.

* **Base revision:** `1b5a74f6`.
* **Replay command (~45 min):** `python3 -m experiments.claude_f83_reduced_cap`
* **Code:** [`experiments/claude_f83_reduced_cap.py`](../../experiments/claude_f83_reduced_cap.py).
* **Output:** [`run.json`](../../experiments/results/claude-f83-reduced-cap/run.json).

## Change

Two changes to F73's step. It is built from F66's source with F70's
replacement and this one; no earlier file is changed.

1. **Class-representative collapse.**
   * F73 collapsed a group only when *all* its covers shared one strong-lane
     signature.
   * By the same argument (equal signatures give the same kernel in every
     context), covers of a group with equal signatures are interchangeable.
     Only the first cover of each signature class is enumerated.
   * In F80's family 2, most 4-cover groups have 2 signature classes.
2. **Cap after reduction.**
   * The probes run first.
   * Joint covers are enumerated lazily over the class representatives,
     with F66's pruning applied.
   * The cap (512) applies to the surviving count.
   * A raw representative product above 65,536 still declines before
     enumeration.

## Results

**F80's 14 family-2 UNSAT inputs through F75's route with this step (10 s,
verdicts checked by `trial()`): 9 / 14 decided, against 0 / 14 before.**

| input | covers left after reduction | kernels built | CPU |
|---|---:|---:|---:|
| f2_g6_27 | 24 | 24 | 1.52 s |
| f2_g7_37 | 72 | 72 | 2.46 s |
| f2_g6_24 | 111 | 111 | 2.63 s |
| f2_g6_8 | 114 | 114 | 2.53 s |
| f2_g6_7 | 144 | 144 | 2.74 s |
| f2_g8_5 | 144 | 144 | 3.96 s |
| f2_g7_2 | 240 | 240 | 5.05 s |
| f2_g6_11 | 264 | 264 | 4.04 s |
| f2_g6_34 | 312 | 312 | 5.06 s |
| f2_g7_23 | 576 | – | budget (over cap) |
| f2_g6_17 | 660 | – | budget (over cap) |
| f2_g7_29 | 1,120 | – | budget (over cap) |
| f2_g8_20 | 3,360 | – | budget (over cap) |
| f2_g8_19 | 3,584 | – | budget (over cap) |

By g: 6 / 7 at g = 6, 2 / 4 at g = 7, 1 / 3 at g = 8.

**Sibling check (soundness of class collapse).** On F73's 33 refutations
(g = 7–9), every cover's kernel was compared with the kernel of the cover
whose choices are replaced by their class representatives: **9,600 covers,
0 mismatches.**

**Equivalence on the twelfth union.** F75's 1,169 inputs through the route
with this step: **0 lost, 0 gained, 0 step changes**, max decided 6.72 s. On
F18's family (2 covers per group) class collapse is exactly F73's collapse.

## Reading

* **The raw joint-cover cap was the binding limit on family 2, not the
  work.** Applying the cap after pruning and class collapse decides 9 of
  14, in 1.5–5.1 s.
* **The remaining 5 have 576–3,584 covers after reduction.** At about
  0.02 s per kernel, that is 11–70 s. They need a larger budget or a
  per-kernel lever; raising the cap alone would not decide them in 10 s.
* **Not re-verified here.** F81's locality check covered F18's family. F83
  relies on the same locality on family 2, supported by the 0-mismatch
  sibling check, but only on F18-family inputs. F85 certifies family 2's
  refutations, and F84 freezes this step with family 2 added.
