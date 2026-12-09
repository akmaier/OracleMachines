# W13: order-invariant hole classes

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W13.

* **Code:** [`experiments/claude_w13_invariant_holes.py`](../../experiments/claude_w13_invariant_holes.py).
* **Output:** [`run.json`](../../experiments/results/w13-invariant-holes/run.json).
* **Replay:** `python3 -m experiments.claude_w13_invariant_holes`.

## Change

W12 found that V74 numbers auxiliary variables by first occurrence in a
hole's local clause list. A shuffle therefore turns 1 isomorphism class into
8, and costs 5–10×.

W13 puts each component's local clauses into a canonical order before V74
sees them:

1. **Fixed colours** for hole variables, by position.
2. **Colour refinement** of the auxiliaries by the sorted signatures of
   their clauses.
3. **Individualization** of the smallest tied class, then refinement again,
   until every auxiliary has its own colour.
4. **Clause order:** sort by colour.

Only the line that builds `local` in V74's `find_pass` changes. The hole
stores the reordered list, so V68's in-run check and the standalone
verifier's `ref` rule see the same form. **No verifier change was needed.**

## Results (0 wrong)

V81's capacity step alone, 10 CPU s, without (v81) and with (w13) the
patch:

| inputs | n | V81 | **W13** | gained | lost | CPU V81 | CPU W13 |
|---|---|---|---|---|---|---|---|
| W12's 10 shuffles of 75 originals | 750 | 537 | **709** | **+172** | 0 | 3,169 s | **1,502 s** |
| W12 originals | 75 | 73 | 72 | 0 | 1 | 80 s | 152 s |
| W5 growth, shuffled | 24 | 17 | **23** | +6 | 0 | 101 s | 43 s |
| W5 growth, original | 24 | 24 | 23 | 0 | 1 | 12 s | 44 s |
| W5 growth, renamed | 24 | 0 | 0 | 0 | 0 | 268 s | 264 s |

**Certificates.** W13's capacity certificates for `shuffle0` were emitted
and checked by `verifier/verify_certificate.py`: 71 emitted, **71 verified**,
`ref` holes included.

## Findings

* **Clause order no longer matters for hole classes.** Shuffled
  presentations gain 172 of the 213 shuffles that V81 misses, and total CPU halves.
* The 41 shuffles still missed are 4 sources × 10 shuffles, plus one Sinz
  shuffle:
  * `wphp_subset_5_4`, also undecided in its original;
  * `wphp_totalizer_5_32`;
  * `wphp_bubble_4_32`;
  * `wphp_adder_4_32`.

  These are near the 10 s limit even in original order.
* **Cost on originals.** Refinement roughly doubles CPU on originals (80 →
  152 s; W5 12 → 44 s). It pushes two near-limit originals past 10 s:
  `wphp_bubble_4_32` (2.2 → 10.4 s) and `bubble_3_64` (3.6 → 10.4 s).
  A cheaper refinement would fix that, for example refining only when the
  first-occurrence keys of two components differ but their hole sizes and
  clause counts agree.
* **Renamed copies are untouched (0 / 24).** Sign changes are an
  orientation problem (V94 / W10 / W25), not a clause-order one.

## Consequence

W13 is a sound, verifier-compatible fix for clause order. With a cost guard
on originals it belongs in the next freeze's capacity step.
