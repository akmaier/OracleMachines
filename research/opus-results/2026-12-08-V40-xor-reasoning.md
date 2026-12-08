# V40: XOR detection with checked GF(2) certificates

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V40.

* **Base revision:** `01e0a1db`.
* **Replay command (~25 min, mostly loading the panels):**
  `python3 -m experiments.claude_v40_xor_reasoning`
* **Code:** [`experiments/claude_v40_xor_reasoning.py`](../../experiments/claude_v40_xor_reasoning.py).
* **Output:** [`run.json`](../../experiments/results/claude-v40-xor-reasoning/run.json),
  [`run.jsonl`](../../experiments/results/claude-v40-xor-reasoning/run.jsonl).

## Method

* **Detection.** A set of k ≤ 6 variables carrying exactly 2^(k−1)
  distinct width-k clauses, whose numbers of negative literals all have the
  same parity p, encodes x₁ ⊕ … ⊕ x_k = 1 − p.
* **Solve.** Gaussian elimination over GF(2). Each row tracks which input
  equations it combines; a row 0 = 1 gives the certificate.
* **Independent check.**
  * every certified equation's 2^(k−1) clauses are present in the source;
  * the XOR of the equations' variable sets is empty;
  * the right-hand sides sum to 1.

  Sound because the source implies every equation and their sum is 0 = 1.
  This is not resolution: Tseitin has no short resolution proof, but it has
  a linear-size GF(2) certificate.

## Results (V38's 2,178 inputs, 0 wrong, 0 check failures)

| | value |
|---|---|
| inputs with detected XOR equations | 1,213 (mostly 2-variable equivalences in structured families; consistent) |
| UNSAT decided with a GF(2) certificate | **15**: all of V8's Tseitin, 6–300 vertices |
| ... of which CDCL alone failed | **6** (Tseitin with 60–300 vertices) |
| max CPU | 0.02 s |
| decided by CDCL (V38) or XOR | **2,176 / 2,178** |
| decided only by the union after adding XOR | **0** |
| decided by nothing | PHP(9,8), PHP(10,9), which V41 decides |

## Reading

* **The union's last unique contribution in V38 (Tseitin, through the
  cycle router's parity solver) is now covered with a certificate.** The
  certificate is a set of equations whose sum is 0 = 1, checked in
  milliseconds, where the router's verdict was uncertified.
* **No false decisions.** Equations are found in 56 % of the inputs, but
  only genuinely inconsistent systems produce a verdict, and each is
  re-checked against the source clauses.
* **With V36 (CDCL + RUP), V40 (GF(2)) and V41 (counting)**, every input of
  every frozen panel has a decision with an independently checked
  certificate. V42 freezes this.
