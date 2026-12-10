# W95: the propagation-guided emitter on false hole claims (negative control)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W95.

* **Code:** [`experiments/claude_w95_emitter_false_claims.py`](../../experiments/claude_w95_emitter_false_claims.py)
* **Command:** `python3 -m experiments.claude_w95_emitter_false_claims`
* **Output:** [`run.json`](../../experiments/results/w95-emitter-false-claims/run.json)

## Design

The row asked for satisfiable PHP(kn, n). That is no test of the hole
emitter: its holes still hold at most k, so every hole claim is true, and
only the Hall count fails.

**The real negative control is a false hole claim.** We ask the emitter to
prove capacity k − 1 for an at-most-k encoding. An assignment with k true
literals satisfies the hole's clauses, so no refutation exists.

* **Adder:** V72's adder at k = 2 and 3, claimed at k − 1, with W92's
  emitter.
* **Totalizer:** V62's totalizer at k = 2 and 3, claimed at k − 1, with
  W93's emitter.
* **Sizes:** n = 8, 16 and 32.

## Results

| encoding | k → claim | n | outcome | time to failure | valid lines emitted before failure |
|---|---|---|---|---|---|
| adder | 2 → 1 | 8 / 16 / 32 | **raised** ×3 | 0.03 / 0.07 / 0.17 s | 293 / 702 / 1,623 |
| adder | 3 → 2 | 8 / 16 / 32 | **raised** ×3 | 0.06 / 0.17 / 0.56 s | 833 / 2,042 / 4,843 |
| totalizer | 2 → 1 | 8 / 16 / 32 | **raised** ×3 | ≤ 0.007 s | 32 / 64 / 128 |
| totalizer | 3 → 2 | 8 / 16 / 32 | **raised** ×3 | ≤ 0.016 s | 63 / 127 / 255 |

**12 of 12 raised. 0 returned a proof, so 0 certificates were accepted.**

* **Totalizer.** Every node lemma (¬R_N[v] ∨ r_N[v]) is still a true
  statement and is emitted. The failure is the final empty clause: the
  root register cannot contradict an encoding that allows k true literals.
* **Adder.** The failure comes at a node lemma
  (¬R_N[v] ∨ S_N ≠ u) that is false under the weaker claim. The emitter
  could not close a branch, so it raised.
* **Lines emitted before the failure are sound.** Every one was checked by
  unit propagation, the verifier's RUP test, before being kept.
* **Failure is fast:** under 0.6 s even at n = 32. The emitter does not
  search; it stops at the first branch that unit propagation cannot close.

## Reading

* The emitter cannot be made to claim a false capacity. Its only outputs
  are lines that unit propagation justifies, and it raises when the target
  does not follow.
* The verifier remains the final check (W91), but here it was never
  needed: no proof was returned.
