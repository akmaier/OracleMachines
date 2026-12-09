# V61: Hall certificates with capacity-k holes

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V61.

* **Code:** [`experiments/claude_v61_capacity_hall.py`](../../experiments/claude_v61_capacity_hall.py).
* **Output:** [`run.json`](../../experiments/results/claude-v61-capacity-hall/run.json) and
  [`run.jsonl`](../../experiments/results/claude-v61-capacity-hall/run.jsonl).
* **Replay:** `python3 -m experiments.claude_v61_capacity_hall`, about 8 min.
* **Inputs:** generated from seed 20261261, with truth known by
  construction. This is a first exploration and was not frozen; the
  held-out test is V62.

## Certificate and search

* **Certificate.** It consists of pigeons and holes `[(literals, c)]`:
  * the pigeons are source clauses with pairwise disjoint variables;
  * every pigeon literal lies in some hole;
  * for each hole, every (c+1)-subset of its literals has its negation
    clause in the source;
  * the capacities sum to less than the number of pigeons.
* **Why it is sound.** A model makes one literal true per pigeon, each on a
  different variable. A hole holds at most c true literals, so
  |P| ≤ Σ c, which contradicts the certificate. With c = 1 this is V46's
  rule.
* **Search.** A hole is a connected component of the all-negative clauses
  of one length L that contains all C(|V|, L) subsets; its capacity is
  L − 1. The search then runs a maximum b-matching (augmenting paths that
  shift assignments) and a König alternating search from a free pigeon.

## Families (truth by construction)

* **wphp[k, n]:** k·n + 1 pigeons and n holes of capacity k (UNSAT). The
  SAT control has k·n pigeons. n grows until the encoding exceeds 400k
  clauses.
* **sched[k, a]:** a jobs and a machines; each job has 3 random machines,
  each machine capacity k. A planted set of k·q + 1 jobs has all its
  machines among q machines (UNSAT). The SAT control has a planted perfect
  assignment.

## Results (10 CPU s each; 0 wrong; **0 certificates on 22 SAT controls**)

| family | sizes | V61 | V48 dispatch | V59 (capacity 1) |
|---|---|---|---|---|
| wphp k = 2 | n = 3, 5, 8, 12, 16 (≤ 87k clauses) | **5 / 5** (≤ 0.37 s) | 1 / 5 (n = 3) | 0 |
| wphp k = 3 | n = 3, 5, 8 (≤ 101k) | **3 / 3** (≤ 0.51 s) | 1 / 3 | 0 |
| wphp k = 4 | n = 3, 5 (≤ 102k) | **2 / 2** (≤ 0.71 s) | 0 / 2 | 0 |
| sched k = 2 | a = 50 – 400 | **4 / 4** (≤ 0.013 s) | 3 / 4 | 0 |
| sched k = 3 | a = 50 – 400 | **4 / 4** (≤ 0.04 s) | 2 / 4 | 0 |
| sched k = 4 | a = 50 – 400 | **4 / 4** (≤ 0.32 s) | 2 / 4 | 0 |
| **UNSAT total** | | **22 / 22** | 9 / 22 | 0 / 22 |

**SAT controls.** V48 decides 18 of the 22 by CDCL; the other 4 are large
weak-PHP instances that hit the budget.

**V48's misses.** Its literal counting cannot express capacity above 1, and
CDCL fails on weak PHP from n = 5. Pigeonhole formulas are hard for
resolution, so CDCL's RUP proofs grow exponentially on them.

**First failure.** V61 did not fail anywhere in range. The limit is the
**encoding**: listing all (k+1)-subsets reaches 400k clauses at n = 24
(k = 2), n = 12 (k = 3) and n = 8 (k = 4). Larger instances need compact
at-most-k encodings (sequential counters, totalizers), which this detector
does not recognize. That is V62, together with a frozen held-out test.

## Use

Capacity-k Hall extends the Hall family to a new CNF class that the
dispatch cannot otherwise decide. Its cost (≤ 0.71 s at 100k clauses) is
low enough for a dispatch step. The V51 verifier would need a
`capacity_hall` kind before such certificates can be emitted.
