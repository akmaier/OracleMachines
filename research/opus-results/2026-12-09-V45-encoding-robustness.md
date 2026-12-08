# V45: encoding robustness — literal-level counting and a pre-pass close the gaps; one detector limit remains

Written by Opus (Claude Opus 5.5), 2026-12-09, for todo.md task V45.

* **Base revision:** `f17a968e`.
* **Replay command (~25 min):** `python3 -m experiments.claude_v45_encoding_robustness`
* **Code:** [`experiments/claude_v45_encoding_robustness.py`](../../experiments/claude_v45_encoding_robustness.py).
* **Output:** [`run.json`](../../experiments/results/claude-v45-encoding-robustness/run.json),
  [`run.jsonl`](../../experiments/results/claude-v45-encoding-robustness/run.jsonl).
* **Process note.** The first run stalled while generating 8-regular graphs
  by rejection sampling. Graphs now come from networkx's
  `random_regular_graph`.

## New certificate: literal-level counting

This generalizes V41 and is invariant under signed renaming.
* **Pigeons:** source clauses whose literals lie on distinct variables,
  also across pigeons.
* **Holes:** sets of literals pairwise excluded by a clause (¬ℓ₁ ∨ ¬ℓ₂).
  That clause is either in the source or, **with the pre-pass**, RUP from
  the source; RUP-ness is re-checked by V18's engine.
* **Condition:** every pigeon literal lies in exactly one hole, and
  |P| > |H|.

**Pre-pass.** For auxiliary-variable encodings, exclusions between pigeon
literals are derived by UP (assume both true; a conflict follows) and added
to the exclusion graph.

## Results (all instances UNSAT, 0 wrong)

| family (sizes) | GF(2) (V40) | counting, positive (V41) | counting, literal | counting, literal + pre-pass | CDCL (V36) |
|---|---|---|---|---|---|
| PHP, pairwise AMO (n = 4–12) | 0/5 | **5/5** | **5/5** | **5/5** | 2/5 |
| PHP, sequential-counter AMO (auxiliaries) | 0/5 | 0/5 | 0/5 | **5/5** | 2/5 |
| PHP, pairwise, signed renaming | 0/5 | 0/5 | **5/5** | **5/5** | 2/5 |
| Tseitin, 4-regular (20–120 vertices) | **3/3** | 0 | 0 | 0 | 0/3 |
| Tseitin, 4-regular, split into 3-XOR chains | **3/3** | 0 | 0 | 0 | 1/3 |
| Tseitin, 6-regular | **3/3** | 0 | 0 | 0 | 0/3 |
| Tseitin, 6-regular, split | **3/3** | 0 | 0 | 0 | 0/3 |
| Tseitin, 8-regular | **0/3** | 0 | 0 | 0 | 0/3 |
| Tseitin, 8-regular, split | **3/3** | 0 | 0 | 0 | 0/3 |

**CPU at the largest size:**
* PHP(13,12) with the pre-pass: 1.4–3.5 s.
* Tseitin with 120 vertices by GF(2): 0.006–1.6 s.
* CDCL stops on the budget on all of these at the largest size.

## Reading

* **Both encoding gaps V44 exposed for counting are closed.**
  * Literal-level holes make the certificate signed-invariant.
  * The RUP-justified pre-pass recovers the at-most-one structure hidden
    behind sequential-counter auxiliaries.
  * The certificate stays independently checkable: each derived exclusion
    is a RUP line.
* **GF(2) survives auxiliary-variable splitting.** Each 3-XOR link is
  detected on its own.
* **GF(2) misses directly encoded XORs of more than 6 variables.** That is
  the detector's width limit, since a k-XOR needs 2^(k−1) clauses. The
  split encoding of the same constraint is decided. Raising the limit costs
  2^(k−1) clauses per check. Gaussian elimination on XORs recovered from
  long clause groups is the general fix.
* **CDCL decides almost none of these.** They are the resolution-hard cases
  (PHP for n ≥ 8, Tseitin on expanders). That is exactly where the
  non-resolution certificates are needed.
