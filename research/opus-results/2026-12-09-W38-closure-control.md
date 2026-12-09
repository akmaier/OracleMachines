# W38: negative control for the closure pre-pass

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W38.

* **Code:** [`experiments/claude_w38_closure_control.py`](../../experiments/claude_w38_closure_control.py).
* **Output:** [`run.json`](../../experiments/results/w38-closure-control/run.json).
* **Replay:** `python3 -m experiments.claude_w38_closure_control`.

## Premise and construction

**Premise (W16 / W19).** One propagation per literal (closure) finds the
exclusions the modular step needs.

**Construction where it cannot.** Count_q in which every pair exclusion of
an element group is **split**: the clauses (¬a ∨ ¬b ∨ y) and
(¬a ∨ ¬b ∨ ¬y), with y fresh.

* This is equivalent to (¬a ∨ ¬b).
* Unit propagation from {a, b} together conflicts.
* From a alone, or b alone, nothing follows.

**Sizes and arms.** q = 3, 5; n = 31 / 51 UNSAT and 30 / 50 SAT; original
and renamed. The arms are W8b's blind step with the full pre-pass, with the
closure pre-pass, and V89's CDCL, at 10 CPU s each.

## Results (0 wrong)

| instance | groups, full | groups, closure | full | **closure** | CDCL |
|---|---|---|---|---|---|
| q = 3, UNSAT (×2) | 31 | **0** | decided | **declined** | decided |
| q = 5, UNSAT (×2) | 51 | **0** | decided | **declined** | decided |
| SAT siblings (×4) | 30 / 50 | 0 | — | — | decided |

**W19's controls lost by closure.** On the 6 V38 controls that the full
pre-pass decides and closure does not, there are 988–1,984 candidate pairs
per input that only joint propagation excludes. That is about 7 % of the
13,500–27,000 pairs left open after closure.

## Findings

**The premise fails exactly as designed.** Closure finds no group, the full
pre-pass finds every element group, and only the full pre-pass decides.
Soundness is unaffected, since closure only declines.

**W19's control losses are consistent with the same mechanism.** Those
inputs carry exclusions that need both literals assumed together. That these
pairs are the ones the lost decisions needed was not checked.

**Consequence.** In the next freeze, closure should not replace the full
pre-pass outright.

* Closure goes first, in the blind eo_modq step (W19 / W35).
* The full pre-pass stays in the eo_xor_rup step's 1 s slice. That step
  already exists in V85 and covers this family's parity variant.
* A full-pre-pass fallback for eo_modq, when closure yields no candidate
  modulus, would cover this construction. It was not tested here.
