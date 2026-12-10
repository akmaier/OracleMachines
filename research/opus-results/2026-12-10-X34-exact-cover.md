# X34: exactly-one-heavy SAT sources — local search fails, exact-cover search works at small n

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X34 (SAT witnesses, after X28).

## Setup

* **Sources (18):**
  * X21's 6 open exactly-one-heavy SAT sources: exact4_sat_164 and random_sat_120 / 198, each with its renaming;
  * 12 fresh instances from the same generators (seed 34034): V98.exact4 at n = 84, 164 and V101.random_family at n = 120, 198, three each.
* **Arms:** each is one cold process under RLIMIT_CPU = 10 s, with the model check on the original bytes inside.
  * **walksat:** X28's.
  * **group:** a group-preserving WalkSAT, as the task specified. It keeps exactly one member of each detected exactly-one group true, on a variable-disjoint subset of the groups.
  * **exact_cover:** Knuth's Algorithm X, added after the first run's diagnosis.
* **Command:** `python3 -m experiments.claude_x34_group_walksat run W6DIR WORKDIR 2`

## Diagnosis: these are pure exact-cover problems

| instance | variables | clauses | exactly-one groups | groups per variable | clauses outside groups | disjoint groups keepable |
|---|---|---|---|---|---|---|
| exact4_sat_84 (fresh) | 252 | 6,152 | 84 | **4** (every variable) | **0** | 9 |
| random_sat_120 (fresh) | 360 | 4,858 | 120 | **3** | **0** | 18 |
| exact4_sat_164 (X21) | 492 | 11,818 | 164 | **4** | **0** | 18 |

* Every clause is an at-least-one or a pairwise exclusion of some group.
* Every variable lies in 3 or 4 groups. So a model is an exact cover: one variable per group, by sets of size 3 or 4.
* A group-preserving move can keep only 9–18 of the 84–164 groups intact (a variable-disjoint subset). The other groups are broken exactly as in plain WalkSAT.
* Local search over exact cover is known to be weak, and backtracking with constraint propagation is the standard tool.

## Result (54 cold processes; 0 invalid models, 0 wrong)

| arm | X21's 6 | fresh 12 | certified |
|---|---|---|---|
| walksat (X28) | 0 | 0 | 0 |
| group-preserving walksat | 0 | 0 | 0 |
| **Algorithm X (exact cover)** | **2** (random_sat_120 and its renaming; 1.3–1.8 s, 69–115k nodes) | **5** (exact4_84 × 3, 0.6–1.0 s; random_sat_120 seeds 0, 1, 2.8 / 6.7 s) | **7 / 18** |

* **Algorithm X:**
  * **Model encoding.** Columns are the groups and rows are the literals (each variable occurs with one sign in all its groups, renamings included). The chosen literals are true and all others false.
  * **Scope.** It applies only when the formula is a pure exact cover, and checks this. One fresh instance (random_sat_198 seed 2) is not pure exact cover, and the arm declined it safely.
  * **Still open (10):** exact4 at n = 164 (5, including X21's two) and random_sat at n = 198 (4, including X21's two), plus random_sat_120 seed 2. These time out at 10 s, after hundreds of thousands of nodes.
* **New SAT witnesses:**
  * 2 of X21's open residual (random_sat_120 and its renaming), which no earlier arm had certified;
  * 5 fresh instances.
* **The group-preserving local search proposed in the task does not help** (0 / 18). The negative result has a structural reason: groups overlap on every variable, so no move preserves them all.

## Files

* Code: `experiments/claude_x34_group_walksat.py` (all three arms)
* Result: `experiments/results/x34-group-walksat/run.json`
