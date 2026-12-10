# W72: held-out at-most-k encodings for W69 (sorting and selection networks)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W72.

* **Code:** [`experiments/claude_w72_network_amk.py`](../../experiments/claude_w72_network_amk.py)
* **Command:** `python3 -m experiments.claude_w72_network_amk`
* **Output:** [`run.json`](../../experiments/results/w72-network-amk/run.json)

## Encodings

Neither encoding had been used before in this repository.

* **Sorting:** Batcher's odd-even merge sort over the hole literals, with
  half (upward) comparators (¬a ∨ hi), (¬b ∨ hi), (¬a ∨ ¬b ∨ lo), and the
  unit (¬y_{k+1}).
* **Selection:** the same network pruned to the comparators that can
  reach the top k + 1 outputs.

Both are correct at-most-k encodings. On a hole of 11 literals, unit
propagation conflicts exactly when more than k literals are true; this
was checked exhaustively.

## Results

* **Sizes:** k = 2, 3 with n = 8, 16, 32.
* **Certificates:** W69's generic proof, checked by the standalone
  verifier.
* **Comparators:** the capacity route (V81) and CDCL (V89), 10 CPU s each.

| encoding | k | n | UP-k-exclusive | W69 lines | verified | verify CPU | capacity route | CDCL |
|---|---|---|---|---|---|---|---|---|
| sorting | 2 | 8 / 16 / 32 | yes | 323 / 1,155 / 4,355 | yes | 0.04 / 0.33 / 5.0 s | 0.10 / 0.34 / 2.7 s | — |
| sorting | 3 | 8 / 16 / 32 | yes | 5,573 / 40,521 / 309,137 | yes | 2.3 / 142 / **9,776 s** | 0.23 / 0.95 / 5.2 s | — |
| selection | 2 | 8 / 16 / 32 | yes | 323 / 1,155 / 4,355 | yes | 0.03 / 0.34 / 5.1 s | 0.07 / 0.23 / 1.2 s | — |
| selection | 3 | 8 / 16 / 32 | yes | 5,573 / 40,521 / 309,137 | yes | 2.4 / 157 / **11,123 s** | 0.16 / 0.67 / 4.0 s | — |

0 wrong.

* **Held out:** both networks are UP-k-exclusive, so W69's theorem
  applies. **All 12 certificates verify.**
* **The capacity route decides all 12 within 5.2 s. CDCL decides none.**
* **W69's O(m^k) proof is impractical at k = 3, n = 32:** 309,137 lines
  and 2.7–3.1 hours of verification.
* **W96 rebuilt the same instances with W78's shorter proof:** 17,345
  lines at k = 3, n = 16, verified in 7.8 s, against 142–157 s here.
  Network certificates should therefore use W78.
* **No aligned verifier counter exists for networks** (W97), so they stay
  at O(m^k). The capacity route's own certificates are far smaller in
  practice: its proof search stops once its lemmas suffice.
