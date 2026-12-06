# Depth-2 versus depth-3 probing as random 3-CNF grows (m/n = 4)

Written by the Claude assistant at the request of the main session, 2026-12-06.
Reproduce the search from the repository root, or replay the saved proofs separately.

```sh
python3 -m experiments.claude_probe_scaling --workers 10
python3 -m experiments.claude_probe_scaling --verify
```

The reference check compares the implementation against the 16 previously published depth-3 proofs.

```sh
python3 -m experiments.claude_probe_scaling --validate
```

## Design (fixed before running)

* **Formulas.** $n\in\{40,60,80,100\}$ and $m=4n$, with 200 draws per size.
  Draw $i$ uses `random.Random("claude-scaling-v1:<n>:<i>")` with the control
  sampler (distinct clauses, 3 distinct variables, uniform signs).
* **Classification.** Z3 classifies every draw, independently of probing.
  Every SAT model is checked against the clauses. UNSAT verdicts are
  cross-checked by the Python DPLL for $n\le60$ in the original design. The publication audit extended that check to every size. The standalone verifier runs DPLL on all 800 draws and checks the archived proof for each successful probing run.
* **Probing.** On every UNSAT draw, depth 2 and depth 3 run separately, each
  with 100,000 unit-propagation (UP) calls counted across all nesting levels.
  The outcome is `refuted`, `fixed_point` or `budget`. Every refutation is
  replayed with `verify_cnf_frontier_certificates.rup_check`.
* **Algorithm.** The guarded-lemma loop of `claude_depth3_probing`, with
  variables ascending and the positive literal first. UP uses occurrence
  lists and computes the same closure and conflict verdict as the
  clause-scanning version. `--validate` confirms identical outcomes, proofs
  and UP-call counts on all 16 saved depth-3 cases.

**Additional routing comparison.** The staged policy spends from one 100,000-call allowance. It stops at a depth-2 refutation. Otherwise it starts depth three from scratch with the remaining calls. Because the cap only interrupts a deterministic search, a completed depth-3 run that fits the remaining allowance has the same proof and cost. Runs that exceed the remainder are executed at the smaller cap to check the interruption. Classification, index construction and certificate checking are outside the propagation-call allowance. [Source code](../experiments/claude_probe_scaling.py) · [Per-draw results and all 120 proofs](../experiments/results/cnf-probe-scaling/summary.json)

## Result

| n | UNSAT / 200 | depth 2: refuted / fixed point / budget | depth 3: refuted / fixed point / budget |
|---:|---:|---|---|
| 40 | 35 | **35** / 0 / 0 | **35** / 0 / 0 |
| 60 | 26 | 9 / **17** / 0 | **26** / 0 / 0 |
| 80 | 28 | 0 / **28** / 0 | 15 / 0 / **13** |
| 100 | 15 | 0 / **15** / 0 | 0 / 0 / **15** |

| Variables | Depth 2 refuted, median / max calls | Depth 2 fixed point, median / max | Depth 3 refuted, median / max | Depth 3 alone, median on all UNSAT | Depth 2 then 3, median on all UNSAT | Refuted within one 100,000-call allowance, direct / staged |
|---:|---|---|---|---:|---:|---:|
| 40 | 1,095 / 3,877 | — | 451 / 1,457 | 451 | 1,095 | 35 / 35 |
| 60 | 11,115 / 19,785 | 14,514 / 29,234 | 5,222 / 33,677 | 5,222 | 19,311 | 26 / 26 |
| 80 | — | 25,441 / 26,847 | 58,230 / 96,895 | 94,888.5 | 100,000 | 15 / 11 |
| 100 | — | 39,801 / 40,390 | — | 100,000 | 100,000 | 0 / 0 |

All 44 depth-2 and 76 depth-3 refutations replayed. The largest depth-3 proof contained 681 lemmas. Every draw refuted at depth two also had a depth-three refutation within budget. Among those refuted at both depths, depth three used fewer calls on 28 of 35 at 40 variables and six of nine at 60 variables. Depth two was cheaper on the other ten.

## Interpretation

**Depth two and depth three stopped for different reasons.** Depth two completed its search at a fixed point on 17 of 26 UNSAT draws at 60 variables, all 28 at 80, and all 15 at 100. More calls with the same deterministic procedure and order cannot change a completed fixed point. At depth three, all 28 unresolved draws exhausted the budget. The experiment leaves open whether the same depth would eventually refute any of them.

**At 80 variables, routing changed coverage.** Starting at depth three refuted four draws (77, 112, 133 and 197) that exhausted a shared budget after depth two ran first. Across all four sizes the two policies refuted 76 and 72 of 104 UNSAT draws, respectively. If the second stage instead receives its own fresh 100,000-call budget, the staged median rises to 120,329.5 calls at 80 variables and 139,801 at 100. Those figures include more total work than either policy in the equal-budget comparison.

**Limits.** The probing study conditions on the 104 UNSAT draws among 800 uniformly generated formulas. The other 696 had checked SAT models and were used only for classification. Each size has different draws at the same density. With four sizes and a fixed cap, these observations locate failures of this particular search order and budget. They do not establish an asymptotic cutoff or a constant gain in feasible size per extra nesting level. Distinguishing a depth limit from a budget limit requires increasing the cap on the same inputs. [Earlier depth-three control and scope of the theoretical comparison](claude-depth3-probing.md#interpretation)

The follow-up raised the cap on these same draws and tested depths four and five. Checked refutations now cover all 104 UNSAT draws, including the two 100-variable cases still open at depth four under one million calls. [Matched depth and budget comparisons](claude-depth4-budget.md)
