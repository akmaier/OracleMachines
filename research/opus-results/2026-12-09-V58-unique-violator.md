# V58: unique-violator attack on V54's overlap heuristic

Written by Opus (Claude Opus 5.5), 2026-12-09, for todo.md task V58.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v58-unique-violator/manifest.json)
  (24 instances, seed 20261258), committed in `466de024` before the run.
* **Replay (~3 min):** `python3 -m experiments.claude_v58_unique_violator`
* **Code:** [`experiments/claude_v58_unique_violator.py`](../../experiments/claude_v58_unique_violator.py).
  **Output:** [`run.json`](../../experiments/results/claude-v58-unique-violator/run.json).

## Construction (fixes V57's design flaw)

* **Base:** deficient S (s = max(3, a/10) rows, 3 edges each into s − 1
  right vertices); every other row has a private planted partner outside
  N(S) plus 2 random edges. Kept only if removing any single S row leaves a
  left-perfect matching (networkx) — so every Hall violator uses all of S.
* **Noise:** per S row, k clauses (x, f, g), x a variable of that row, f, g
  fresh, each in its own fresh exclusion triangle {f, d1, d2}. Not a pigeon
  set, satisfiable on its own; prepended. Each S row overlaps its k noise
  clauses, each noise clause one row (plus noise sharing x).
* UNSAT by construction. a = 50 / 100 / 200, k = 1 / 2 / 4 / 8, 2 seeds.

**V58 two-order** (new): V54; on failure, a greedy independent set that keeps
the most-overlapping candidate first (ties: earlier clause) and drops its
neighbours, then V55's `find`; V46's checker on the full source.

## Results (0 wrong)

| k (noise per S row) | V53 | V54 | V58 two-order | V48 dispatch |
|---|---|---|---|---|
| 1 | 0 / 6 | 0 / 6 | 0 / 6 | 6 / 6 |
| 2 | 0 / 6 | 0 / 6 | 0 / 6 | 6 / 6 |
| 4 | 0 / 6 | 0 / 6 | 5 / 6 | 6 / 6 |
| 8 | 0 / 6 | 0 / 6 | 6 / 6 | 6 / 6 |

* **The attack works:** V54 (and V53) decide **0 / 24**. V54 drops each S
  row (higher overlap) and the violator disappears. This is the negative
  control V57 failed to be.
* Two-order recovers 11 / 24, once S rows clearly out-overlap the noise
  (k ≥ 4). At k = 1 rows and noise tie and the earlier (prepended) noise is
  kept; at k = 2 noise clauses sharing x tie with their row in some S row,
  and one lost S row suffices to lose the violator.
* The dispatch still decides all 24 (literal counting 6, CDCL 18; max
  2.9 s): the heuristic failing costs time, not soundness or coverage here.
* Regression on V54's frozen panel: two-order 40 / 40 noisy, 0 / 40 SAT
  certified. Max CPU 0.021 s.

## Verdict

Greedy overlap ordering is exploitable both ways (V54's drop-hubs loses to
this attack; keep-hubs loses to V54's random noise unless tried second).
Selecting variable-disjoint pigeons is a set-packing choice; a principled
fix tries to find a Hall violator directly over overlapping candidates
(e.g. a matching where each candidate clause is a left vertex and
overlapping candidates are resolved inside the matching), proposed as V59.
