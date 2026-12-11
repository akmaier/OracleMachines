# X77: a shuffle-invariant hole order: partly restores shape classes

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X77 (growing-family bound, after X75).

## Method (`experiments/claude_x77_invariant_canon.py`; v4 and X66 unchanged)

Before X66's construct, each hole is put into a canonical order.

* **v1: colour refinement** on the hole's clause–variable incidence graph.
  * Pigeon and auxiliary variables start as different colours; clauses start by length.
  * Colours are re-ranked by sorted signatures, so equal holes get equal colour maps.
  * Polarity is ignored, so sign renamings do not matter.
  * Clauses are then ordered by (colour, sorted variable colours), literals by variable colour, and pigeon literals by first occurrence.
* **v2: individualize-and-refine.** While a colour class has more than one variable, give its first member its own colour and refine again.
* **v3: branching at the first individualization.** Try every member of the smallest tied cell and keep the least `canon_signed` form.
* **Development checks** on 3 mixed bases at n = 16 (class counts after transforms; target 2):

| version | sinz/order | totalizer/commander | bubble/adder |
|---|---|---|---|
| v1 | 3 | 16 | 10 |
| v2 | 3 | 2 | 9 |
| v3 | 3 | 2 | 9 |

  v3 was run in full.
* **Command:** `python3 -m experiments.claude_x77_invariant_canon W94DIR` (X75's 11 bases × 10 transforms, same seeds).

## Result: 110 / 110 verified, 0 rejected

| base | classes before → X75 → **X77** | lines X77 (X75) |
|---|---|---|
| totalizer/commander n = 16 / 32 | 2 → 16 / 32 → **2 / 2** | 304–468 / 730–967 (5.9–6.8 k / 46–49 k) |
| one order among Sinz n = 16 / 32 | 2 → 16 / 32 → **2 / 2** | 366–511 / 925–1,300 (7.5–8.2 k / 66–69 k) |
| sinz/order n = 16 / 32 | 2 → 16 / 32 → **3 / 3** | 533–641 / 1,249–1,544 |
| bubble/adder n = 16 / 32 | 2 → 16 / 32 → **9 / 17** | 2.6–2.8 k / 10.5–11.1 k |
| w76_mixed 16 / 32 / 64 | 7 → 16 / 32 / 64 → **10–11 / 15–16 / 25** | 156–187 / 503–565 / 1.9–2.1 k |

* **Class counts are fully restored on 40 / 110** (all transforms of totalizer/commander and one-order-among-Sinz).
  * These include 15 Sinz holes in one class, so the Sinz encoding itself is handled.
* **Elsewhere the counts are much reduced but not exact.**
  * sinz/order gives 3, so the order holes split into two groups.
  * In bubble/adder, the bubble holes stay singletons: n/2 + 1 classes.
  * w76_mixed gives 10–25 instead of 7.
* **Lines are 0.075× X75's at the median,** so the growing-family bound is largely recovered.
* **Build CPU:** median 1.8 s, max 22.5 s.
* **The remaining splits leave ties** that colour refinement does not resolve in a way that matches across holes, even though the holes are equal up to renaming.
  * Two causes are likely: refinement ignores polarity, and bubble / order encodings have ties whose resolution matters beyond the first level.
  * A full canonical labelling (individualization with backtracking at every level), or polarity-aware refinement that stays invariant under sign flips (for example signs relative to pigeon literals), should close them. This is left open.

## Consequence

* **Clause shuffles no longer destroy shape classes for most encodings.** Soundness was never at risk, since v4 checks each claim.
* **Exact invariance needs a complete canonical labelling.** This partial method recovers most of the bound at about 2 s build cost.

## Files

* Code: `experiments/claude_x77_invariant_canon.py`
* Result: `experiments/results/x77-invariant-canon/run.json`
