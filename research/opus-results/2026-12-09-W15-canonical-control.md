# W15: negative control for V94's canonical test

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W15.

* **Code:** [`experiments/claude_w15_canonical_control.py`](../../experiments/claude_w15_canonical_control.py).
* **Output:** [`run.json`](../../experiments/results/w15-canonical-control/run.json).
* **Replay:** `python3 -m experiments.claude_w15_canonical_control`.

## Setup

**Premise under test:** an input is canonical, and needs no orientation, iff
V77's pigeon-candidate step flips nothing. A **candidate** is a clause in
which every literal is the only occurrence of its sign.

**Base inputs:** weak PHP under six encodings (Sinz, totalizer, bubble,
commander, order, adder), with k = 2, 3, n = 8, 16, UNSAT and SAT. That is
8 inputs per encoding for each construction. Truth is unchanged by every
construction.

**Constructions:**

| construction | orientation needed? | what changes |
|---|---|---|
| original | — | as generated |
| **pigeon_neg** | **yes** | every pigeon variable is negated in every clause |
| **decoy** | **no** | 4 satisfiable pairs (−a ∨ b), (a ∨ −b) over fresh variables are added |

**Arms:** V67 and V94, 10 CPU s each.

## Results (0 wrong)

Each cell gives inputs judged canonical, then decided by V67, then by V94.

| encoding | original | pigeon_neg | decoy |
|---|---|---|---|
| Sinz | 8 · 8 · 8 | **0** · 4 · **8** | **0** · 8 · 8 |
| totalizer | 8 · 8 · 8 | 0 · 4 · **8** | 0 · 8 · 8 |
| bubble | 8 · 8 · 8 | 0 · 3 · **8** | 0 · 8 · 8 |
| commander | **0** · 8 · **4** | 0 · 4 · 4 | 0 · 8 · **4** |
| order | 8 · 8 · 8 | **8** · 3 · 3 | 0 · 8 · 8 |
| adder | 8 · 6 · 6 | **8** · 2 · 2 | 0 · 6 · 6 |
| **total (48)** | 40 · 46 · 42 | 16 · 20 · **33** | 0 · 46 · 42 |

## Findings

**The premise fails in both directions.**

* **False "needs orientation".** All 48 decoy inputs are judged
  non-canonical: four harmless clause pairs over fresh variables are enough.
  * This costs nothing except on commander. Flipping fresh variables
    leaves the rest of the formula intact.
  * Commander originals are misjudged even without decoys: 336
    auxiliary flips across its 8 originals, and V94 halves its decisions
    (8 → 4).
  * The rule at fault is the single-occurrence candidate rule. It accepts
    binary implication clauses between auxiliaries, such as (−37 ∨ 44) in
    commander or the decoy pairs.
* **False "canonical".** Pigeon-negated order and adder inputs are judged
  canonical. V77's step flips nothing on them: pigeon_flips = 0 for both encodings.
  Why no candidate qualifies there was not examined. So the orientation that would be
  needed is never applied, and they stay at 3 / 8 and 2 / 8.
* **Where the test fires correctly, orientation works.** On pigeon-negated
  Sinz, totalizer and bubble inputs, V94 decides 24 of 24, against 11 for
  V67.

## Consequence

The canonical test should not rely on single-occurrence clauses.

* **First fix:** require candidates to be long, with length ≥ 3, or to have
  variables that also appear in at-most-k structure. That rejects implication
  chains and decoys.
* **For order and adder:** recognizing pigeons through the hole
  components (V74) would be needed, not through occurrence counts.
* **Meanwhile, use W10's guard:** V67 runs first, so a wrong verdict costs
  only the 2 s slice.
