# V62: held-out capacity-k test with compact encodings

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V62.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v62-encoded-capacity/manifest.json)
  (118 instances, seed 20261262), committed in `d653c2cb` before the run.
* **Replay (about 1 h):** `python3 -m experiments.claude_v62_encoded_capacity`.
* **Code:** [`experiments/claude_v62_encoded_capacity.py`](../../experiments/claude_v62_encoded_capacity.py).
* **Output:** [`run.json`](../../experiments/results/claude-v62-encoded-capacity/run.json).

## Certificate

A capacity-c hole is `(V, c, local, proof)`:

* `local` is a list of source clauses: the clauses of V's connected
  component, excluding the pigeon clauses.
* `proof` is a RUP refutation, checked by V18, of `local` together with an
  at-least-(c+1) counter over V that the **checker builds itself**. The
  counter variable t_{i,j} means "at least j of the first i+1 variables are
  true".

Any assignment with c+1 true literals in V extends to that counter. So if
`local` plus the counter is unsatisfiable, the source implies at-most-c(V).
The argument is independent of how the source encodes at-most-k: subsets,
Sinz counters and totalizers are all handled by the same check. The pigeon
and hole argument is V61's.

**Search.** For each component the search finds the smallest c for which
V36's CDCL refutes `local` plus the counter, trying c = 1, 2, …. It then
runs V61's b-matching and König's alternating search.

## Results (10 CPU s each; 0 wrong; **0 certificates on 59 SAT controls**)

UNSAT instances decided by V62, V61 and V48's dispatch. Each cell lists
sizes n (or a for scheduling); ✓ = decided by V62, ✗ = budget.

| family | k = 2 | k = 3 | k = 4 | k = 5 |
|---|---|---|---|---|
| weak PHP, subsets | 4 ✓ 8 ✓ 16 ✗ | 4 ✓ 8 ✗ | 4 ✓ | 4 ✗ |
| weak PHP, Sinz | 4–32 ✓, 64 ✗ | 4–16 ✓, 32 ✗ | 4, 8 ✓, 16 ✗ | 4 ✓, 8 ✗ |
| weak PHP, totalizer | 4–32 ✓, 64 ✗ | 4–16 ✓, 32 ✗ | 4, 8 ✓, 16 ✗ | 4, 8 ✓, 16 ✗ |
| scheduling, all three encodings | a = 100, 400 ✓ | — | a = 100, 400 ✓ except subset a = 400 | — |

| | V62 | V61 (subsets only) | V48 dispatch |
|---|---|---|---|
| UNSAT decided (59) | **36** | 11 | 10 |
| Sinz / totalizer UNSAT (40) | **29** | 0 | 5 |

* **Compact encodings move the wall.** On counter-encoded weak PHP, V62
  reaches **n = 32 at k = 2** (161 pigeons × 32 holes, 21k clauses); V61's
  subset encoding ran out of room at n = 16.
* V48 decides only small instances (n = 4, and scheduling at a = 100).
  Weak PHP is hard for resolution, so CDCL cannot keep up.
* V61 remains better on the subset encoding: it decides 11 of 11 there,
  against V62's 6. Proving one hole by CDCL costs more than checking that
  its subset clauses are present.

## Where V62 fails

Every miss is the 10 s budget. Two costs grow:

* **Per-hole refutations grow with k.** A CDCL proof that a counter for k
  is inconsistent with a counter for k+1 gets longer as k grows. At k = 5,
  Sinz fails at n = 8 (3.5k clauses).
* **The number of holes multiplies the cost.** A separate proof is made for
  every hole, plus the satisfiable tries for c < k, even though all n holes
  of a weak PHP instance are identical up to renaming.

**SAT controls.** Large instances use up their budget before V62 declines:
it searches c for every component. V48 decides the small SAT controls by
CDCL.

## Follow-up

**V66:** reuse a per-hole proof across holes whose local clauses match after
canonical renaming (check by renaming, not by trust), and try c starting
from the largest literal count seen in the hole's local clauses. Then
re-measure the wall.
