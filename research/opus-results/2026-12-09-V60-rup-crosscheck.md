# V60: an independent cross-check of the standalone RUP checker

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V60.

* **Code:** [`experiments/claude_v60_rup_crosscheck.py`](../../experiments/claude_v60_rup_crosscheck.py).
* **Output:** [`run.json`](../../experiments/results/claude-v60-rup-crosscheck/run.json).
* **Replay:** first `python3 -m experiments.claude_v51_emit_certificates`,
  then `python3 -m experiments.claude_v60_rup_crosscheck`. The second step
  takes about 4 min.

## Reference checker

The planned comparator was drat-trim. **It was not used:** downloading and
building external code was denied in this session. The reference is instead
`naive_rup`, a checker of about 30 lines with no watches and no incremental
state, and no code shared with V18 or V51's verifier. For each lemma it
assumes the negation and re-scans every clause until no unit clause is
left. It is quadratic and used only as a reference, capped at 120 CPU s per
proof.

This is independent of the two watched-literal checkers, but not of the
proof format or of my reading of RUP. A check by drat-trim is still open
and needs a permitted way to obtain it.

## Corner-case forgeries (12, judged by all three checkers)

| case | valid? | V51 verifier (via files) | V18 | naive |
|---|---|---|---|---|
| valid baseline (2), () on the 4-clause XOR | yes | ✓ | ✓ | ✓ |
| empty clause first | no | ✓ | ✓ | ✓ |
| valid proof on a SAT sub-formula | no | ✓ | ✓ | ✓ |
| tautological lemma, then () | no | ✓ | ✓ | ✓ |
| lemma with a duplicate literal | yes | ✓ | ✓ | ✓ |
| lemma over a fresh variable | no | ✓ | ✓ | ✓ |
| lemma contradicting a level-0 unit (formula SAT) | no | ✓ | ✓ | ✓ |
| conflict already at level 0 (proof = ()) | yes | ✓ | ✓ | ✓ |
| lemma that would need a later lemma | no | ✓ | ✓ | ✓ |
| same lemmas in a valid order | yes | ✓ | ✓ | ✓ |
| no empty clause | no | ✓ | ✓ | ✓ |
| valid resolvent lemma, then a non-RUP () | no | ✓ | ✓ | ✓ |

✓ means the checker gave the correct verdict: it accepts exactly the valid
proofs.

## V48's 565 CDCL proofs

| checker | accepted | total CPU | max CPU |
|---|---|---|---|
| V51 verifier | 565 | 18.5 s | 3.2 s |
| V18 | 565 | 10.1 s | 2.9 s |
| naive reference | **564**, plus 1 that hit the cap | 183.7 s | 120 s (cap) |

**No checker rejected a proof that another accepted.** The timeout is
`v43__ordering_15`: 2,955 clauses and 11,215 lemmas, the longest proof,
which the watched checkers verify in about 3 s.

The naive checker's median is 0.007 s. Three proofs take more than 10 s.
That gap is the cost that watched literals remove.

## Verdict

The two watched-literal checkers agree with an independent reference on
564 of 565 proofs and on every corner case. The remaining proof was only
too slow for the reference, not disputed by it.
