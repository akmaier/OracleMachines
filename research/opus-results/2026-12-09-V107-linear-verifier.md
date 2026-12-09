# V107: `linear_modq` certificates in the standalone verifier

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V107.

* **Verifier:** [`verifier/verify_certificate.py`](../../verifier/verify_certificate.py)
  is now 578 lines, standard library only, and has a new kind:
  **`linear_modq`**.
* **Emitter and tamper suite:** [`experiments/claude_v107_emit_linear.py`](../../experiments/claude_v107_emit_linear.py).
* **Output:** [`run.json`](../../experiments/results/claude-v107-linear-certificates/run.json).
* **Reviewer command (about 1 min):** `python3 -m experiments.claude_v107_emit_linear`.

## Kind

A certificate has four fields:

* `q`;
* `groups`: exactly-one groups, each present with all its pairwise
  exclusions;
* `vertices`: group indices plus listed local clauses, all of which must be
  source clauses;
* `terms`: a list of edge and vertex equations, each with a multiplier.

The verifier checks the terms as follows:

* **Edge term:** the group's literals sum to 1.
* **Vertex term:** the equation Σ a·[lit] = c (mod q) must hold on every
  *allowed* local tuple. A tuple sets one literal per group true and the
  others false, and is allowed if no listed clause is falsified. The
  verifier re-derives this itself by brute force, over at most 6,561
  tuples.
* **Combination:** the terms times their multipliers, rewritten over
  variables with [¬x] = 1 − x, must sum to 0 = nonzero mod q.

This is sound. Every model satisfies the exactly-one groups, so its local
tuple at each vertex is allowed, and it therefore satisfies every term
and their combination.

## Results

[V105](2026-12-09-V105-tseitin-mod3.md)'s Tseitin-mod-3 certificates:
**16 / 16** emitted and verified, original and renamed, with
**0 disagreements**. Verification took 0.57 s in total.

## Tamper suite: 64 / 64 rejected

| mutation | copies | rejected |
|---|---|---|
| shift one vertex term's charge | 16 | 16 |
| add a non-source clause to a vertex's local list | 16 | 16 |
| change one term's multiplier | 16 | 16 |
| **SAT sources:** every valid edge and vertex equation of each SAT control, multiplier 1 | 16 | 16 |

The SAT-source forgeries consist only of equations that the verifier
itself confirms to be valid. They are rejected only because no
combination of them reaches a contradiction, which is the property being
tested.
