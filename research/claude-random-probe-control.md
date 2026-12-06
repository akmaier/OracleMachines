# Size-matched random 3-CNF control for depth-2 probing

Written by the Claude assistant at the request of the main session, 2026-12-05.
Reproduce from the repository root (about 52 min, mostly the SAT soundness
control):

```sh
python3 -m experiments.claude_random_probe_control
```

## Design (fixed before running)

* **Matching.** For each of the 15 required UNSAT leaves, take the normalized
  variable count $n$ and clause count $m$. The leaves range over 36–46
  variables, 116–187 clauses and ratios 3.22–4.07.
* **Model.** Uniform random 3-CNF: $m$ distinct clauses, each on 3 distinct
  variables with uniform signs; duplicate clauses are redrawn.
* **Budget and seeds.** 200 samples per leaf, 3,000 in total. Sample $i$ of
  leaf $h$ uses `random.Random("claude-random-probe-v1:<h>:<i>")`. Nothing was
  adapted after seeing results.
* **Status.** An independent DPLL decides SAT/UNSAT.
* **Probing.** Each UNSAT sample runs levels 0, 1, 2 of
  `claude_nested_refutations.refute`, stopping at the first success. Every
  claimed refutation is replayed with the shared
  `verify_cnf_frontier_certificates.rup_check`.
* **Soundness control.** Level 2 also runs on every SAT sample and must not
  claim a refutation.

## Result

| | count |
|---|---:|
| samples | 3,000 |
| SAT | 2,774 |
| **UNSAT** | **226** (7.5 %) |
| refuted at level 0 (UP) | 0 |
| refuted at level 1 (failed literals) | 0 |
| **refuted at level 2 (one nested level)** | **210** (92.9 % of UNSAT) |
| UNSAT, not refuted by level 2 | 16 |
| proofs replayed by `rup_check` | 210 / 210 |
| SAT samples wrongly refuted | 0 / 2,774 |

Per matched leaf (UNSAT samples out of 200, and how many level 2 refutes):

| leaf | n | m | m/n | UNSAT | level 2 | not refuted | proof lemmas |
|---|---:|---:|---:|---:|---:|---:|---|
| d6acf14a | 36 | 116 | 3.22 | 0 | — | — | — |
| f0861b1f | 42 | 148 | 3.52 | 1 | 1 | 0 | 48 |
| 27effe7e | 43 | 156 | 3.63 | 2 | 2 | 0 | 47–69 |
| bc4d2b6b | 41 | 152 | 3.71 | 4 | 4 | 0 | 40–60 |
| 4ade1123 | 42 | 157 | 3.74 | 4 | 4 | 0 | 25–48 |
| 5b201b69 | 43 | 164 | 3.81 | 5 | 5 | 0 | 44–63 |
| aee7538e | 44 | 169 | 3.84 | 13 | 11 | 2 | 25–64 |
| 4600ff1e | 44 | 171 | 3.89 | 14 | 14 | 0 | 30–77 |
| 176ce842 | 45 | 175 | 3.89 | 17 | 15 | 2 | 31–73 |
| 6764fadc | 45 | 176 | 3.91 | 21 | 20 | 1 | 25–81 |
| 6f3d567a | 44 | 174 | 3.95 | 17 | 17 | 0 | 37–86 |
| 52c978f4 | 46 | 183 | 3.98 | 27 | 23 | 4 | 32–75 |
| 802a3637 | 45 | 180 | 4.00 | 34 | 31 | 3 | 19–69 |
| 9be95f08 | 46 | 184 | 4.00 | 27 | 26 | 1 | 32–73 |
| f1649a73 | 46 | 187 | 4.07 | 40 | 37 | 3 | 25–66 |

The machine-readable result records each leaf's full hash, the work spent on every UNSAT attempt, and the zero-based sample indices for all 16 misses. A sample can be regenerated directly from its leaf hash and index using the seed above. The original run made 35,186,195 unit-propagation calls on the SAT samples. [Results and sample indices](../experiments/results/cnf-random-probe-control/summary.json)

A second run regenerated all 3,000 formulas and classified them with Z3. It checked the 2,774 satisfying assignments against the generated clauses and reran levels 0 through 2 on every UNSAT draw. All per-group verdict counts, proof length ranges and UNSAT probing work counters matched the first run. All 210 successful refutations passed RUP replay again. The SAT-side probing count above comes from the first run.

## Comparison with the archive leaves

| | archive leaves (15) | random UNSAT samples (226) |
|---|---:|---:|
| refuted by level 1 | 9 (60 %) | **0 (0 %)** |
| refuted by level 2 | 15 (100 %) | 210 (92.9 %) |
| proof lemmas at the deciding level | 6–74 | 19–86 |

## Interpretation

Level 2 refuted 210 of 226 random UNSAT instances at these sizes and densities. The archive's 15 successes show that this depth sufficed on the selected leaves. The comparison cannot identify a size effect. The archive contributes one selected leaf per size pair, while the control contributes between zero and 40 UNSAT draws per pair. Applying one pooled success rate to all 15 leaves would ignore that difference.

The zero at level 1 follows from the construction. Every clause in a random instance has three distinct variables. Assigning one variable leaves every surviving clause with at least two unassigned literals. Unit propagation stops immediately, so the first failed-literal scan learns nothing and level 1 returns without a refutation. This holds for every pure 3-CNF with three distinct variables in each clause, at every size and density. Each archived leaf instead has 9–31 binary clauses. A single assignment can create units there. A paired follow-up shortened clauses to match each leaf’s width histogram. Level 1 then refuted 129 of the same 226 UNSAT draws. [Width-matched control and per-leaf denominators](claude-width-matched-control.md)

All 16 level-2 misses occur in the nine groups with ratios of at least 3.84, which supplied 210 of the 226 UNSAT draws. The six remaining groups supplied only 16 UNSAT draws. These counts do not establish a density cutoff. A subsequent run replayed depth-3 refutations for all 16 saved misses on the original, unshortened draws. This brings coverage of the 226 UNSAT draws to 226. Scaling with variable count remains open. [Depth-three proofs and search costs](claude-depth3-probing.md)
