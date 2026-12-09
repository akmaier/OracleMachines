# W46: certificates for weak PHP under the commander encoding

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W46.

* **Code:** [`experiments/claude_w46_commander_proof.py`](../../experiments/claude_w46_commander_proof.py).
* **Output:** [`run.json`](../../experiments/results/w46-commander-proof/run.json).
* **Replay:** `python3 -m experiments.claude_w46_commander_proof`.

## Encoder

V72's commander at-most-k uses groups of g = k + 2 literals.

* **Commander variables:** per group, c_j for j = 1 … min(k+1, |G|), defined
  by all j-subsets.
* **Chain registers:** R_h[l] means "at least l+1 among groups 0 … h". They
  exist only at group boundaries.
* **Final unit:** (¬R_last[k]).

The verifier uses its sequential counter t[i][l].

## Certificate structure

**Explicit invariants.** At each group's last position e_h:

* L(h, l) = (¬t[e_h][l] ∨ R_h[l]), for l = 0 … k;
* finally the empty clause, from the unit t[m−1][k], L(last, k) and the
  encoder unit.

**Step proofs.** Each step from L(h−1, ·) to L(h, l) is proved by V89's CDCL
on a **gadget**:

* group h's commander and chain clauses;
* the counter clauses for the group's g positions;
* L(h−1, ·).

Its size depends only on k. The CDCL lines are emitted as (line ∨ ¬t[e_h][l]
∨ R_h[l]), so they are RUP without the assumptions. Every line is checked
by the unchanged standalone verifier inside the certificate. The search
affects only proof length, never acceptance.

**Size.** There are about m / (k+2) groups, each needing (k+1) gadget proofs
of size f(k). So the proof is O(m) lines for fixed k. The certificate is
O(|F|), with `ref` holes as in W42 / W43.

## Results

| k | n | proof lines | verified | V74 (W32) lines | verify CPU |
|---|---|---|---|---|---|
| 2 | 8 | 47 | **yes** | 84 | 0.006 s |
| 2 | 16 | 95 | **yes** | 188 | 0.019 s |
| 2 | 32 | 191 | **yes** | 420 | 0.074 s |
| 2 | 64 | 383 | **yes** | 842 | 0.31 s |
| 3 | 8 | 145 | **yes** | 249 | 0.019 s |
| 3 | 16 | 293 | **yes** | 625 | 0.063 s |
| 3 | 32 | 600 | **yes** | 1,624 | 0.24 s |
| 3 | 64 | 1,213 | **yes** | 3,040 | 0.93 s |

* **8 / 8 verified.**
* Proof lines are linear in n: 47 → 383 and 145 → 1,213 over an 8×
  increase in n.
* That is 1.8–2.7× fewer lines than V74's searched proofs.

## Status relative to W42 / W43

The **invariants** are explicit. The per-group **step proofs** are
constant-size for fixed k, but found by search rather than written out.
So this is a certificate family with explicit invariants and k-dependent
gadgets, machine-checked for k = 2, 3 and n ≤ 64. It is not a
closed-form all-k proof.

For bubble (W44 part 2) the explicit family is fully written; only its
written RUP argument is missing.
