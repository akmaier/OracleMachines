# Probing depth and call budgets on the 43 UNSAT scaling draws

The Claude assistant ran the primary experiment. The main session audited it and ran the follow-up on the two remaining draws on 2026-12-06.
Reproduce the two experiments and replay the saved refutations from the repository root.

```sh
python3 -m experiments.claude_depth4_budget --workers 10 --save
python3 -m experiments.claude_depth4_budget --workers 8 --followup
python3 -m experiments.claude_depth4_budget --verify
```

## Setup

* **Inputs.** The 43 UNSAT draws at $n=80$ (28) and $n=100$ (15) of the fixed-density scaling run. They use $m=4n$ and
  seeds `claude-scaling-v1:<n>:<i>`, and are re-identified by Z3. [Original scaling run](claude-probe-scaling.md)
* **Searches.** Each draw runs four independent searches, depth 3 and depth 4
  at 100,000 and at 1,000,000 UP calls, counted across all nesting levels.
  All use `claude_probe_scaling.run_depth`, with the same probe order and
  guarded lemmas, and every refutation is replayed with `rup_check`.
* **Determinism check.** Any run that ends within 100k must give the same
  outcome, operation counts and proof at 1M. Every draw passes. The depth-3 100k outcomes
  match every corresponding record and proof in the saved scaling run. The report pins that archive by SHA-256. [Per-draw results](../experiments/results/cnf-depth4-budget/summary.json) · [Compressed refutations](../experiments/results/cnf-depth4-budget/proofs.json.gz)

## Result

**No search at depth 3 or 4 reached a fixed point.** Every failure is a budget
exhaustion. All 112 successful runs produced replayable refutations. Across budgets they share 73 distinct draw/depth proofs. The medians below use the mean of the middle two observations for an even-sized group.

| n | search | refuted | budget | refuted UP calls (median / max) | proof lemmas (max) |
|---:|---|---:|---:|---|---:|
| 80 | depth 3, 100k | 15 | 13 | 58,230 / 96,895 | 681 |
| 80 | depth 3, 1M | **28** | 0 | 94,888.5 / 572,041 | 681 |
| 80 | depth 4, 100k | 24 | 4 | 28,133.5 / 82,618 | 2,329 |
| 80 | depth 4, 1M | **28** | 0 | 29,605 / 126,459 | 2,329 |
| 100 | depth 3, 100k | 0 | 15 | — | — |
| 100 | depth 3, 1M | 4 | 11 | 815,411.5 / 962,470 | 724 |
| 100 | depth 4, 100k | 0 | 15 | — | — |
| 100 | depth 4, 1M | **13** | 2 | 431,177 / 828,655 | 3,855 |

### Which extra resource recovers each case

Each draw is assigned to the first budget class it satisfies.

| n | refuted by depth 3 within 100k | recovered by more budget at depth 3 (≤ 1M) | only depth 4 refuted within 1M | open at both depths within 1M |
|---:|---:|---:|---:|---:|
| 80 | 15 | **13** | 0 | 0 |
| 100 | 0 | 4 (draws 45, 75, 120, 192) | **9** (draws 27, 28, 32, 36, 70, 139, 145, 146, 150) | **2** (draws 38, 109) |

With 80 variables, depth three refuted every draw that had exhausted its original budget, using 104,566 to 572,041 calls on those 13 draws. At 100 variables, the four depth-three successes required 541,628 to 962,470 calls. Depth four also refuted nine additional draws within one million calls. Proofs reached 3,855 lemmas at depth four and 724 at depth three in the primary experiment.

## What the comparison establishes

Starting directly at depth four used fewer propagation calls on 31 of the 32 draws that both depths refuted within one million calls. Draw 192 used 541,628 calls at depth three and 821,051 at depth four. Including exhausted runs in the cost gives this comparison.

| Variables | Depth-three refutations | Depth-four refutations | Total calls at depth three | Total calls at depth four |
|---:|---:|---:|---:|---:|
| 80 | 28 / 28 | 28 / 28 | 4,108,980 | 1,194,760 |
| 100 | 4 / 15 | 13 / 15 | 14,134,921 | 8,277,214 |

The depth-three median at 100 variables uses only the four successful draws. Comparing it with the median on all 28 successes at 80 variables cannot establish a tenfold growth law. These experiments show that the same recursive rule can close additional cases when allowed another level or more calls. When depth three exhausts its allowance and depth four succeeds, depth three may still refute the same draw with additional calls. The measurements count propagation calls. Proof length, verification work and clause visits measure different costs.

## The last two draws

Draws 38 and 109 were the only cases still open at both depths after one million calls. We ran depth three and depth four with five million calls each and depth five with one million. After draw 109 exhausted that last allowance, we repeated depth five for **both** draws with five million calls. All runs start from the original clauses. [Follow-up counts](../experiments/results/cnf-depth4-budget/followup.json) · [Refutations](../experiments/results/cnf-depth4-budget/followup-proofs.json.gz)

| Draw at 100 variables | Depth 3, 5M | Depth 4, 5M | Depth 5, 1M | Depth 5, 5M |
|---:|---|---|---|---|
| 38 | Budget exhausted | Refuted in 1,411,251 | Refuted in 195,889 | Same proof in 195,889 |
| 109 | Budget exhausted | Budget exhausted | Budget exhausted | Refuted in 2,295,655 |

Draw 38's depth-five proof contains 6,836 lemmas, compared with 2,376 at depth four. Fewer propagation calls can therefore produce a longer certificate. Draw 109's depth-five proof contains 5,848 lemmas. Every successful follow-up was replayed against the regenerated input.

All 43 UNSAT draws at 80 and 100 variables now have checked probing refutations. Combined with the existing proofs at 40 and 60 variables, this covers all 104 UNSAT draws in the 800-formula panel. Draw 109 distinguishes the tested search procedures under the same five-million-call allowance. Both shallower runs stopped at their budgets, so its minimum sufficient depth remains unknown. Total coverage here is a property of the sampled formulas under the stated budgets. The finite-scheme question for arbitrary growing CNFs remains open.
