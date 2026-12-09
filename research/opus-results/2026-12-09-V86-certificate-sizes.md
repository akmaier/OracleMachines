# V86: certificate size against RUP proof size

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V86.

* **Code:** [`experiments/claude_v86_certificate_sizes.py`](../../experiments/claude_v86_certificate_sizes.py).
* **Output:** [`run.json`](../../experiments/results/claude-v86-certificate-sizes/run.json).
* **Replay:** `python3 -m experiments.claude_v86_certificate_sizes`,
  about 17 min. Most of that is CDCL hitting its 60 s cap.
* **Process note.** The first run crashed: `V74.find` was called without a
  work counter.

For each structural certificate the table compares two things: its size
and checker CPU, and a CDCL RUP refutation of the **same** instance (V36,
up to 60 CPU s) with V18's check time. Every instance is UNSAT by
construction, and every certificate checked (`ok` on all 20).

| family | instance | clauses | certificate | find / check CPU | CDCL RUP proof (≤ 60 s) |
|---|---|---|---|---|---|
| capacity (Sinz, k = 2) | weak PHP n = 4 | 161 | 9 pigeons, 4 holes, 60 proof lines | 0.002 / 0.001 s | 1,162 lemmas (0.18 s) |
| | n = 8 | 641 | 17 / 8, 116 lines | 0.005 / 0.003 s | **none** |
| | n = 16 | 2,561 | 33 / 16, 228 lines | 0.018 / 0.008 s | none |
| | n = 32 | 10,241 | 65 / 32, 452 lines | 0.07 / 0.03 s | none |
| | n = 64 | 40,961 | 129 / 64, 900 lines | 0.27 / 0.12 s | none |
| counting | PHP(7, 6) | 133 | 7 pigeons, 6 holes | < 0.001 s | 823 lemmas (0.11 s) |
| | PHP(9, 8) | 297 | 9 / 8 | 0.001 s | **none** |
| | PHP(21, 20) | 4,221 | 21 / 20 | 0.02 / 0.003 s | none |
| GF(2) | Tseitin d = 8, v = 20 | 2,560 | 20 equations | 0.006 / 0.007 s | **none** |
| | d = 14 | 163,840 | 20 equations | 0.68 / 0.83 s | none |
| Hall | mutilated m = 4 | 56 | 7 / 6 | < 0.001 s | 2 lemmas |
| | m = 8 | 344 | 31 / 30 | 0.001 s | 641 lemmas (0.07 s) |
| | m = 12 | 856 | 71 / 70 | 0.004 s | **none** |
| | m = 20 | 2,552 | 199 / 198 | 0.03 / 0.001 s | none |

The rows not shown are PHP n = 10, 12 and 16 and Tseitin d = 10 and 12.
They follow the same pattern: the certificate is found in ≤ 0.14 s, and
CDCL finds no proof.

## Findings

* **The certificates grow about linearly with the instance.** Counting and
  Hall use n+1 pigeons and n holes; GF(2) uses one equation per vertex;
  capacity uses about 14·n per-hole proof lines (900 at n = 64, with one
  proof reused across all holes). Finding and checking take
  milliseconds, and less than a second even at 164k clauses.
* **CDCL fails within 60 s** from weak PHP n = 8, PHP n = 8, mutilated
  m = 12 and Tseitin d = 8 with v = 20 onwards. That matches the known
  exponential lower bounds for resolution on pigeonhole, mutilated
  chessboard and Tseitin formulas. Where CDCL does succeed (PHP n = 6, weak
  PHP n = 4, mutilated m = 8), its proofs are already 640–1,160 lemmas,
  against 13–60 elements for the certificates.
* **This is the case for the certificate families:** each one replaces a
  proof that resolution provably cannot keep small with a check that is
  linear in the instance. The standalone verifier (V51, V64, V71) checks
  each certificate without trusting the router.
