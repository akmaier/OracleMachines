# V4: a non-selector decision under the common budget

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V4.

* **Base revision:** `9231fdd9`.
* **Replay command (~45 min):** `python3 -m experiments.claude_v4_backdoor_route`
* **Code:** [`experiments/claude_v4_backdoor_route.py`](../../experiments/claude_v4_backdoor_route.py).
* **Output:** [`run.json`](../../experiments/results/claude-v4-backdoor-route/run.json),
  [`run.jsonl`](../../experiments/results/claude-v4-backdoor-route/run.jsonl).

## Route

* **The added step.** The cheapest route that R3 and F8 justify is R3's
  `weak_sat` arm:
  * a depth-2 backdoor search;
  * R3's frozen occurrence ordering;
  * unit propagation per branch;
  * it stops at the first leaf whose residual is SAT by a polynomial
    terminal.

  It can only decide SAT.
* **Two terminals.**
  * `horn_krom`: R3's terminal, where each component must be Horn or Krom.
  * `rhorn`: F8's terminal, where each component must be Krom or renamable
    Horn.
* **Composite.** F106's frozen route runs first. Only if it declines does
  the backdoor search run, inside the **same** `trial()` and the same
  10 CPU s `ITIMER_PROF` budget. Recognition, failed branches and lifting
  are all charged. Lifting means completing the model with false and
  checking it on every original clause in `trial()`.
* **Panels.**
  * Every F106 input that F106's route does not decide: 111 (74 SAT,
    37 UNSAT; no fallback-only inputs).
  * A seeded regression sample of 100 F106-decided inputs.

## Results

**R3's two model witnesses.** Archive 978 and 1447 are re-derived in both
arms, and **each model holds on the original clauses**, not only on the
normalized form.

| | horn_krom | rhorn |
|---|---|---|
| **new-only** (decided, F106 union not) | **2 SAT** (978, 1447) | **4 SAT** (978, 1447, 1410, pert_202_48_2_0) |
| old-only | 0 | 0 |
| overlap | 0 | 0 |
| unknown | 72 SAT + 37 UNSAT | 70 SAT + 37 UNSAT |
| changes on F106-decided inputs | 0 (regression 100 / 100 same verdict and step) | 0 (100 / 100) |
| backdoor runs (F106 declined with budget left) | 84 | 84 |
| backdoor CPU, total | 345.8 s | 537.7 s |
| **CPU per gain** | **172.9 s** | **134.4 s** |
| completed declines turned into budget stops | 11 | **77** |
| largest search | 9,121 leaves | 6,913 leaves |

**The gains.** Total CPU is charged inside the 10 s budget.

| input | arm | total CPU | backdoor CPU | leaves |
|---|---|---:|---:|---:|
| archive_978 | horn_krom / rhorn | 0.75 / 0.98 s | 0.15 / 0.37 s | 462 |
| archive_1447 | horn_krom / rhorn | 5.06 / 5.63 s | 0.36 / 0.92 s | 713 |
| archive_1410 | rhorn | 5.11 s | 0.61 s | 509 |
| pert_202_48_2_0 (B4 holdout) | rhorn | 8.75 s | 4.15 s | 3,309 |

## Reading

* **A non-selector decision is recovered under the common budget.** It
  gives 2 (Horn/Krom) or 4 (renamable Horn) new SAT sources. F106's frozen
  panel would go from 666 to 668 or 670 direct SAT decisions.
  * Nothing is lost. By construction the new stage runs only after F106
    declines, and the regression sample confirms it.
  * One gain is new beyond R3/F8: **pert_202_48_2_0**, a perturbed B4
    holdout source, decided only by the renamable-Horn terminal, 1.25 s
    under the budget.
* **The cost.** About 135–175 CPU s is spent per gain across the 84
  undecided inputs that reach the stage.
  * The renamable-Horn terminal turns 77 of the 84 completed declines into
    budget stops. Its 2-SAT renaming test runs at every leaf.
  * Horn/Krom turns only 11.
  * A completed decline (a definite "not mine") becomes a timeout, which
    weakens the dispatcher's own non-recognition evidence (V8).
* **UNSAT: none.** The weak backdoor cannot decide UNSAT, and R3 found no
  strong depth-2 tree on the archived UNSAT misses.
* **Recommendation.**
  * Horn/Krom is the cheaper per-input addition: it adds 2 gains and keeps
    most completed declines.
  * Renamable Horn doubles the gains at a large timeout cost.
  * Neither changes the UNSAT picture. Whether +2 or +4 SAT is worth the
    extra worst-case CPU is a dispatcher policy choice. These figures are
    the measured trade-off.
