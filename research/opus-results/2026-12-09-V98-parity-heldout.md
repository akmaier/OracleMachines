# V98: held-out test for the parity certificate

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V98.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v98-parity-heldout/manifest.json)
  (76 instances, seed 20261298), committed in `1c063734` before the run.
* **Replay (about 20 min):** `python3 -m experiments.claude_v98_parity_heldout`.
* **Code:** [`experiments/claude_v98_parity_heldout.py`](../../experiments/claude_v98_parity_heldout.py).
* **Output:** [`run.json`](../../experiments/results/claude-v98-parity-heldout/run.json).

## Families (truth by construction)

| family | construction | truth |
|---|---|---|
| match_sinz / ladder / commander | odd perfect matching on K_m (m = 7–21), at-most-one encoded by Sinz (k = 1), a ladder, or commanders over groups of 3; the at-least-one clause stays, but most exclusions are **no longer clauses** | m odd UNSAT, m + 1 SAT |
| exact4 | exact cover of an odd universe (n = 21–161) by random 4-element blocks, pairwise at-most-one; each block covers an even number of elements, so parity applies, but **Hall does not** | UNSAT; n + 3 with a planted partition SAT |
| renamed | random signed renaming of everything above | same |

## Routes

* **V96:** exactly-one groups must be present as clauses.
* **V96 with a RUP pre-pass:** the pairwise exclusions of each candidate
  group are derived by unit propagation (V18). This is the kind of
  derivation V45's literal counting already uses.
* **V67's dispatch** with V89's CDCL.

## Results (10 CPU s each; 0 wrong; **0 / 38 SAT certified**)

| family (UNSAT) | V96 | V96 + pre-pass | dispatch |
|---|---|---|---|
| matching, Sinz (5 + 5 renamed) | 0 | **10** | 4 (m = 7, 9) |
| matching, ladder (10) | 0 | **10** | 4 |
| matching, commander (10) | 0 | **10** | 4 |
| exact4 (4 + 4 renamed) | **8** | **8** | 4 (n = 21, 41) |
| **total (38)** | 8 | **38** | 16 |

* **V96's premise fails as predicted.** If at-most-one is not written as
  pairwise exclusions, no group is found (0 / 30).
* **The RUP pre-pass recovers every case**, renamed included. All three
  encodings are propagation-complete for at-most-one, so each exclusion
  (¬a ∨ ¬b) is RUP. The pre-pass costs at most 0.21 s (Sinz at m = 21,
  1,197 clauses).
* **A new structure that Hall cannot reach** (odd exact covers by 4-blocks)
  is decided by the unchanged V96 in ≤ 0.04 s. The dispatch stops at
  n = 41.

## Follow-up

Pre-pass certificates need the verifier to accept exclusions **by RUP**, as
`lit_counting` does. That is an `eo_xor` option to add with V99's `ek_xor`
kind (V100).
