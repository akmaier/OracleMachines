# V9: the seventeenth freeze reconciled with original-source proof coverage

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V9.

* **Base revision:** `18260ba6`.
* **One command rebuilds every total (seconds, no route runs):**
  `python3 -m experiments.claude_v9_reconcile`
* **Code:** [`experiments/claude_v9_reconcile.py`](../../experiments/claude_v9_reconcile.py).
* **Output:**
  * [`rows.jsonl`](../../experiments/results/claude-v9-reconcile/rows.jsonl):
    **one row per unique source** (1,480), unknowns included;
  * [`summary.json`](../../experiments/results/claude-v9-reconcile/summary.json).

## Sources reconciled

* **F114 and F106 on the same inputs.** The run files of both unions over
  the same 1,489 presentations.
* **The review's independent replays** of both unions
  (`cnf-opus-dec08-review/f1{06,14}-replay.jsonl.gz`).
* **F115's certificate replay:** 292 / 292 accepted, 0 missing. Each UNSAT
  verdict is assigned its proof source by F115's own rule. **The assignment
  reproduces F115's per-source accepted counts exactly, which the command
  asserts.**
* **V1.** The strict separator checker accepts all 27 of F114's R1 tables.
* **V2.** Charged-deadline outcomes for the 33 F111 sources.

**Fields per row.**
* sha256 and the alias list (presentations with the same normalized
  source);
* truth;
* F106 and F114 decision, step, CPU and status;
* fallback;
* the review replay status;
* proof source and description;
* replay outcome;
* route within the deadline, and proof within the deadline.

## Totals (unique sources; matches the review's normalized counts exactly)

| | direct-only | overlap | fallback-only | unknown |
|---|---:|---:|---:|---:|
| SAT (1,156) | 665 | 417 | 0 | 74 |
| UNSAT (324) | 255 | 35 | 0 | 34 |

* **Sources and presentations.** 1,480 unique sources from 1,489
  presentations. The 9 alias pairs are 8 selector pairs (c1 / c3 names)
  and g3_1 / g3_57.
* **F114 against F106:** 3 gained, 0 lost.
* **Review replay.** It agrees with the decision on every decided source:
  0 disagreements.
* **Unknowns, kept as rows.** 84 presentations end declined and 24 on the
  budget. The review's replay saw 17 of the 24 budget stops end as declined
  instead, which is load near the edge (F61). None of these is decided by
  either run.

### Decisions by stage and truth (unique sources)

| stage | SAT | UNSAT | UNSAT proof source (unique; presentations if different) |
|---|---:|---:|---|
| c3 | 214 | 14 | F38 |
| r6_parity | 16 | 1 | F38 (15 unique c3 + r6 = 17 presentations) |
| f3_mixed | 24 | 0 | – |
| r1_separator | 158 | 27 | F77 RUP (V1: 27 / 27 tables also accepted by the strict checker) |
| f7_states | 619 | 26 | F35 |
| f16_split | 0 | 218 | F49 120, F53 11, F57 12, F74 10, F85 9, F94 20, F107 33, F113 3 |
| cycle_repair_router | 51 | 4 | F45 RUP |
| **all decided** | **1,082** | **290** | **290 / 290 with an accepted replay** |

* **SAT proofs.** Every SAT decision's model was checked on every original
  clause by `trial()` in the run, and again by the review's replay.

## Deadline

* **Routes.** Every decided source was decided within 10 CPU s in the
  F114 run. The review replay also reports every decision within budget.
* **Proofs.** The UNSAT proof checks above are **offline**: replayed from
  saved artifacts, not produced and checked within the source's deadline.
  * For the 33 F111 sources, V2 measured the charged deadline: **1 of 33**
    is certified within 10 s (f3_g6_10), and 32 time out in emission or
    checking.
  * The other 257 UNSAT proofs are not measured under a deadline and are
    labelled "not measured (offline check)" in their rows.

## Reading

* **Every one of F114's 290 unique UNSAT decisions has an accepted
  original-source proof.** Every SAT decision has a model checked twice.
  Nothing decided lacks evidence.
* **No union certification relies on R1's old separator checker (V1).**
* **The gap is the deadline.** Proof coverage holds offline. Within the
  10 s deadline it is established only for 1 of the 33 sources measured.
  V5's compositional proofs, and emitting proofs from the route's own
  work (V2), are the routes to close it.
