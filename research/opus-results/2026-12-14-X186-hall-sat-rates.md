# X186: shaped-Hall SAT at a = 400: adaptive probSAT degrades between noise rate 1 and 1.5 (5 / 5 → 4 / 5 → 0 / 5 within 120 s), V89 CDCL between 0.5 and 1 (2 / 5 → 0 / 5), and a complete Hall-pruned matching search finds no model at any rate; none of the W6 rate ≥ 1 sources is reachable inside the 10 s clock

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X186.

## Setup (`experiments/claude_x186_hall_sat_rates.py`, base `17afd722`)

**Instances.** `V54.sat_instance(a = 400)`: a planted perfect matching plus two random extra edges per left vertex, with at-most-one per right vertex. Plus `V54.noise` at rates 0.5, 1, 1.5, 2: rate × 400 random 3-clauses consistent with the planted matching. 5 seeds per rate (`x186:<rate>:<i>`), 20 instances, hashes in `run.jsonl`. Plus W6's four uncertified a = 400 sources (`sat_400_1_0 / 1_1 / 2_0 / 2_1`).

**Methods.** Each runs in its own process with 120 s CPU; every model is checked on every clause:

* **probsat:** X160's adaptive-weight probSAT (seed `x186:<id>`);
* **cdcl:** V89 CDCL;
* **hall:** a complete search over the matching structure recovered blind by X151's recognizer:
  * branch on the left vertex with the fewest live edges;
  * unit-propagate the noise clauses and the exactly-one / at-most-one structure;
  * **prune every node at which the live edges admit no perfect matching** (an augmenting-path check, i.e. Hall's condition, which CDCL does not see).

**Results files:** `run.jsonl` (`488027de…`), `run.json` (`4dec3073…`).

## Result: models found within 120 s (0 bad models)

| noise rate | probSAT (CPU to model) | CDCL | Hall-pruned search |
|---|---|---|---|
| 0.5 | **5 / 5** (1.2, 3.2, 6.6, 9.5, 23.1 s) | 2 / 5 (4.7, 61.9 s) | 0 / 5 |
| 1 | **4 / 5** (14.6, 15.5, 43.5, 75.8 s) | 0 / 5 | 0 / 5 |
| 1.5 | 0 / 5 | 0 / 5 | 0 / 5 |
| 2 | 1 / 5 (85.7 s) | 0 / 5 | 0 / 5 |
| W6 sat_400_1_0 / 1_1 / 2_0 / 2_1 | 1 / 4 (**sat_400_1_1 in 84.9 s**) | 0 / 4 | 0 / 4 |

**Where each method stops:**

* **probSAT:** degrades between rate 1 and 1.5. Its CPU to a model already grows from ≤ 23 s (rate 0.5) to 15–76 s (rate 1), and from rate 1.5 on it is mostly beyond 120 s.
* **CDCL:** degrades between rate 0.5 and 1.
* **Hall-pruned search:** never finds a model, not even at rate 0.5. In the 120 s it explores 56,000–120,000 nodes, of which Hall's condition prunes about 35–40 % (smoke test on W6 a = 400 sources). Without clause learning, chronological backtracking cannot cover the remaining space.

**W6:** `sat_400_1_1` was found by probSAT in 84.9 s under this run's seed (AB8's seed found none in 120 s). The other three resist all methods.

## Reading

* **The rate-≥ 1 shaped-Hall SAT sources** are beyond the 10 s clock for every method here: the fastest model at rate 1 takes 14.6 s.
* **The Hall structure does not by itself make the search easy.** Feasibility pruning removes a third of the nodes, but the noise clauses are what make the instance hard, and a complete search without learning is far slower than probSAT's local search.
* **This closes AB8's SAT challenge as a measured frontier:** time to model grows steeply between noise rate 1 and 1.5 at a = 400 for local search, and earlier for CDCL.
* **A matching-aware method would need learning** (e.g. CDCL with Hall-violation explanations as learned clauses) to compete. That is not attempted here.

## Files

* Code: `experiments/claude_x186_hall_sat_rates.py`
* Results: `experiments/results/x186-hall-sat-rates/run.jsonl`, `run.json`
