# V41: cardinality reasoning with checked counting certificates

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V41.

* **Base revision:** `01e0a1db`.
* **Replay command (~25 min, mostly loading the panels):**
  `python3 -m experiments.claude_v41_cardinality`
* **Code:** [`experiments/claude_v41_cardinality.py`](../../experiments/claude_v41_cardinality.py).
* **Output:** [`run.json`](../../experiments/results/claude-v41-cardinality/run.json),
  [`run.jsonl`](../../experiments/results/claude-v41-cardinality/run.jsonl).

## Method

**Certificate (P, H):**
* **pigeons P:** all-positive source clauses, pairwise variable-disjoint;
* **holes H:** sets of variables, each pairwise excluded by negative binary
  source clauses, covering every pigeon variable exactly once;
* |P| > |H|.

**Soundness.** At least |P| of the pigeon variables are true, and at most
|H| can be. That is a counting argument, outside resolution: PHP has no
short resolution proof (Haken), but it has a linear certificate here.

**Search:**
* a greedy clique over pairwise-conflicting pigeons, seeded by conflict
  degree;
* a greedy hole cover, with at most one variable per pigeon in a hole.

**Independent check.** Every condition above is re-verified on the source.

## Results (0 wrong, 0 check failures)

| inputs | decided with a counting certificate | notes |
|---|---:|---|
| PHP(n+1, n), n = 2 … 20 | **19 / 19** | at most 0.04 s (n = 20: 21 pigeons, 20 holes) |
| V8's PHP family, n = 2 … 9 | **8 / 8** | includes PHP(9,8) and PHP(10,9), which no other route decides |
| V3's PHP controls | 2 / 2 | |
| V31's UNSAT clique colourings | 16 / 32 | **exactly one presentation of every base**, for k = 3 and 4 and every L |
| V31's perturbed UNSAT | 3 / 6 | |
| all SAT inputs on every panel | 0 | no false certificate |
| F114, V13, chains | 0 | no pigeonhole structure |

**Presentation sensitivity.** On V31 the certificate exists in both
presentations (they are isomorphic), but the greedy clique search finds it
in only one. The search order follows labels. More seeds, or V17's
canonical relabelling, would remove that.

## Reading

* **The remaining V38 inputs are closed.** PHP(9,8) and PHP(10,9) defeated
  the union (by decline) and CDCL (by budget). Both are decided with a
  checked counting certificate in milliseconds, and the method scales to
  n = 20 at least.
* **With V36 (CDCL + RUP), V40 (GF(2)) and V41 (counting), all 2,178 inputs
  of every frozen panel are decided with independently checked
  certificates.**
* **V42** freezes the dispatch: cardinality, then XOR, then CDCL. It is
  tested on growing held-out families.
