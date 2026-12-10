# X39: explicit certificates for X21's binomial-PHP and scheduling residual

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X39.

## The six sources

X21 labelled these one-clock-open W6 sources "no construction": their alias names no encoding.

* **v61 wphp_2_12, wphp_3_8, wphp_4_5:** weak PHP with the **binomial** at-most-k (every (k + 1)-subset of a hole forbidden; no auxiliary variables).
* **sched_4_200, sched_4_400, sched_subset_4_400:** a jobs, each on 3 random machines, with machines of capacity k = 4 (binomial). A planted set of k·q + 1 jobs has all its machines among q machines.

## Construction (`python3 -m experiments.claude_x39_binomial_sched W6DIR`; from the clauses only)

1. **Pigeons:** the all-positive clauses on distinct variables. **Holes:** variables joined through all-negative clauses. **Capacity:** clause length − 1.
   * A variable that occurs in no capacity clause (a machine with at most k edges) becomes its own hole of capacity 1. This is trivially sound, since one literal has at most one true value.
2. **Hall violator:** b-matching by max flow. If some pigeon stays unplaced, König's residual reachability from the source gives a set S of pigeons whose reachable holes H satisfy Σ_H c < |S|.
3. **Certificate:** capacity_hall over S and H, in two modes.
   * **subsets:** the verifier itself checks that every (c + 1)-subset clause of each hole is in the source. That is exactly the binomial encoding, so no proof lines are needed.
   * **w78** (PHP sources only): W78's generic UP-k-exclusive proof, with identical holes sharing it via `ref`.
   * Each certificate is checked by the standalone verifier on the source's bytes.

## Result (all checked on the W6 sources' exact bytes)

| source | clauses | mode | \|S\| pigeons / \|H\| holes / capacity | proof lines | build + verify CPU |
|---|---|---|---|---|---|
| wphp_2_12 | 27,625 | subsets | 25 / 12 / 24 | 0 | 0.05 + **0.11 s** |
| | | w78 | 25 / 12 / 24 | 278 | 0.08 + 0.24 s |
| wphp_3_8 | 101,225 | subsets | 25 / 8 / 24 | 0 | 0.24 + **0.58 s** |
| | | w78 | | 2,049 | 0.38 + 2.76 s |
| wphp_4_5 | 101,766 | subsets | 21 / 5 / 20 | 0 | 0.29 + **0.71 s** |
| | | w78 | | 5,037 | 0.48 + 8.39 s |
| sched_4_200 | 49,109 | subsets | **21 / 5 / 20** | 0 | 0.17 + 0.36 s |
| sched_4_400 | 44,561 | subsets | **41 / 10 / 40** | 0 | 0.17 + 0.30 s |
| sched_subset_4_400 | 48,553 | subsets | **41 / 10 / 40** | 0 | 0.18 + 0.28 s |

* **6 / 6 certified, each within 1 s in subsets mode.**
* **König's set is exactly the planted violator:** k·q + 1 jobs in q machines (q = 5 and 10).
* **Subsets mode is 2–12× faster to verify than W78's proof.** It replaces C(m − 1, k) proof lines with a membership check of C(|hole|, k + 1) clauses that are already in the source.
* **Why these were open.** V74's capacity search (the routes) does find holes here (X21: 5–34 components), but does not finish within the clock. A matching plus König is polynomial and finds the violator directly.

## X21 tally after X31 and X39

* Of the 81 sources open under one clock, **52** are now certified by explicit constructions on identical bytes. 49 of them fit within 10 s; the 3 over 10 s are W78's at k = 3 from X21.
* Of the other 29, CDCL with 60 s decided 8 (X21), and X34's exact cover certified 2 (random_sat_120 and its renaming).
* So **19** remain uncertified by any method:
  * the ordering principle at n = 60 (2);
  * random UNSAT (3);
  * unstructured SAT (14).

## Files

* Code: `experiments/claude_x39_binomial_sched.py`
* Result: `experiments/results/x39-binomial-sched/run.json`
