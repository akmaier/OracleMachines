# AE5 (claim narrowly falsified): Today's new routes certify 9 of AD5's 30 undecided W6 sources, short of the claimed ≥ 10. AE3's matching models certify all 6 wphp SAT sources (2.2–3.6 s). A new Hall-set capacity route certifies 3 UNSAT sources: sched_adder_4_400 in 1.2 s, wphp_subset_4_4 in 13 s and wphp_subset_5_4 in 1,100 s. The two subset cases would be instant with v4's built-in 'subsets' hole justification instead of CDCL capacity proofs. 21 remain, mostly random / planted SAT and non-capacity UNSAT

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE5.

## Routes (`experiments/claude_ae5_new_routes_audit.py`, base `c1da0be01`)

| route | used on | what it does |
|---|---|---|
| matching | every SAT source | AE3's route; certified = the model satisfies every clause of the bytes |
| hall | every UNSAT source | X60 holes (with AE3's positive-family fallback) → per hole, the smallest capacity c with local + `at_least(lits, c + 1)` UNSAT, proved by V89 CDCL + X54 trim → capacitated matching by augmenting paths → if a pigeon stays unmatched, its alternating-reachable pigeons S and holes Q satisfy Σc(Q) < \|S\| → an oracle-cert-4 capacity_hall certificate over S and Q, verified by v4 on the bytes |

**Routes that do not apply:** AD2 (no drop_pred orderings), AD3 (no totalizer holes) and AD8 (no fragment pairs) match none of the 30 by structure.

CPU was measured at host load 19.4–20.8.

**Results file:** `run.json` `5193a956…`.

## Result

| W6 id | source | truth | route | result | CPU (build / verify) |
|---|---|---|---|---|---|
| 02535 | wphp_subset_sat_5_4 | SAT | matching | **certified** | 2.4 s |
| 02583 | wphp_sinz_sat_5_64 | SAT | matching | **certified** | 2.2 s |
| 02807 | wphp_bubble_sat_4_64 | SAT | matching | **certified** | 2.5 s |
| 02871 | wphp_order_sat_4_64 | SAT | matching | **certified** | 3.1 s |
| 02895 | wphp_adder_sat_3_64 | SAT | matching | **certified** | 3.2 s |
| 02903 | wphp_adder_sat_4_64 | SAT | matching | **certified** | 3.6 s |
| 02910 | sched_adder_4_400 | UNSAT | hall | **certified** (Hall set: 41 jobs, 10 machines, capacity 40) | 1.2 / 0.4 s |
| 02532 | wphp_subset_4_4 | UNSAT | hall | **certified** (17 pigeons, 4 holes, capacity 16) | 13.0 / 8.3 s |
| 02534 | wphp_subset_5_4 | UNSAT | hall | **certified** (21 pigeons, 4 holes, capacity 20) | 1,100.6 / 725.6 s |
| 02526 / 02524 / 02542 | sched_4_400 / sched_4_200 / sched_subset_4_400 | UNSAT | hall | matching complete: no Hall violation under the computed capacities | 3.4 / 7.8 / 6.3 s |
| 02186, 02188, 02189, 02235 | random 3-CNF n = 200 / 250, rand5_50 | UNSAT | hall | no pigeon / hole structure | — |
| 02776, 02298, 03201, 03231 | a240_k3, v47_d12, complete_q5 (×2) | UNSAT | hall | no structure | — |
| 02401, 02403, 03171, 03172, 03189, 03190, 03080, 03116, 03118, 03446 | shaped Hall sat_400, random_sat, exact4_sat, lin5_planted | SAT | matching | no pigeon / hole split | — |

* **Certified: 9 / 30.** That is 6 SAT and 3 UNSAT; the claim of ≥ 10 fails by one.
* **Subset holes.** The cost of wphp_subset_4_4 and wphp_subset_5_4 is the CDCL capacity proof of a subset hole (m = 17 / 21, at-least-(c + 1) counter): 13 s and 1,100 s, then v4's RUP check of those proofs. v4 also accepts `subsets: true`, which checks that all C(m, c + 1) negative clauses are present, with no proof. With it both would be near-instant: a route fix, not a new idea.
* **sched_* (3).** These are Hall-type UNSAT by construction (the generator restricts a job set to too few machines). Under the per-hole capacities found by the CDCL probe, the capacitated matching is complete. Either the hole split (X60) or the capacities do not match the generator's machines and capacities. This is left as found.
* **Remaining 21.** 10 SAT without pigeon structure (random, exact4, planted, shaped Hall 400), 3 sched, and 8 UNSAT without structure (random 3- / 5-CNF near the threshold, a240, v47_d12, complete_q5 ×2). These need proof-length work (AC1) or other families' routes.

## Reading

* **The new routes certify sources the union misses in 10 s.** The matching models do so for every wphp SAT source and the Hall route for one scheduling instance, all well inside the clock. With the 'subsets' fix, the Hall route would add the two subset sources at no cost.
* **The remainder that is left has no capacity or ordering structure.** Its decisions need search or proof-length progress, not recognition.

## Files

* Code: `experiments/claude_ae5_new_routes_audit.py`
* Results: `experiments/results/ae5-new-routes-audit/run.json`
