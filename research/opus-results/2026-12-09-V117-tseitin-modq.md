# V117: Tseitin mod q at higher degree

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V117.

* **Code:** [`experiments/claude_v117_tseitin_modq.py`](../../experiments/claude_v117_tseitin_modq.py).
* **Output:** [`run.json`](../../experiments/results/claude-v117-tseitin-modq/run.json).
* **Replay (about 10 min):** `python3 -m experiments.claude_v117_tseitin_modq`.

This scales V105's family to edge values in Z_q, with one-hot exactly-one
groups and forbidden-tuple vertex constraints. Instances are UNSAT iff
Σc ≢ 0 (mod q). The certificate is V110's `linear_modq` for prime q,
checked in-run; the comparator is V89's CDCL. Each run had 10 CPU s.

| q, d | local tuples per vertex | v = 20 | 50 | 100 | 200 | CDCL |
|---|---|---|---|---|---|---|
| 3, 5 | 243 | ✓ 0.46 s | ✓ 1.1 s | ✓ 2.3 s | ✓ 4.6 s (34k clauses) | 0 / 4 |
| 3, 6 | 729 | ✓ 3.9 s | ✓ 9.9 s | budget | budget | 0 / 4 |
| 5, 3 | 125 | ✓ 0.13 s | ✓ 0.32 s | ✓ 0.65 s | ✓ 1.4 s | 0 / 4 |
| 5, 4 | 625 | ✓ 2.7 s | ✓ 6.9 s | budget | budget | 0 / 4 |

* **CDCL decides 0 of 16**, even at v = 20. The certificate decides **12
  of 16**, with 0 wrong answers and 0 of 16 SAT controls certified.
* The cost is about linear in v, times the local brute force q^d. It
  reaches the budget at q^d ≥ 625 with v ≥ 100. There each vertex's
  allowed-tuple system has 600–700 rows, and the per-vertex nullspace in
  pure Python dominates.
* An obvious speed-up exists but is not done: the vertex constraints of
  this family are all the same up to renaming, so their equations could be
  computed once, as V66 did for capacity holes.
