# V8: where F114's finite collection of routers stops covering a growing family

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V8.

* **Base revision:** `b9049543`.
* **Replay command (~10 min):** `python3 -m experiments.claude_v8_growing_families`
* **Code:** [`experiments/claude_v8_growing_families.py`](../../experiments/claude_v8_growing_families.py).
* **Output:** [`run.json`](../../experiments/results/claude-v8-growing-families/run.json),
  [`run.jsonl`](../../experiments/results/claude-v8-growing-families/run.jsonl).

## What is quantified over

* **Routers.** F114's frozen route `claude_f114_union.route`, which is the
  union of:
  * c3, then r6 parity, then f3 mixed;
  * R1's separator step and the group step (F110's split, cap 3,072),
    ordered by R1's largest component;
  * the cycle-repair router (including its parity solver).
* **Budget.** `trial()` with the 10 CPU s `ITIMER_PROF` budget.
* **Outcomes.** Three outcomes are kept apart:
  * **decided:** the verdict is checked against truth, and the model on the
    source;
  * **declined:** every step returned None before the budget. This is
    non-recognition by the stated rules.
  * **budget:** the timer fired inside a step. This is a timeout, not a
    non-recognition result.
* **Truth.** Z3 on the original clauses. Tseitin (odd total charge) and
  PHP(n+1, n) are UNSAT by construction. A first run that used Z3 for
  Tseitin was stopped after Z3 ran over 12 CPU minutes at 100 vertices.

## Results

| family | width parameter | sizes | decided | declined | budget | first not decided |
|---|---|---|---:|---:|---:|---|
| **php[n]** = PHP(n+1, n) | grows with size | n = 2–9 (6–90 vars) | 2 | **6** | 0 | **n = 4: 20 vars, 45 clauses, declined in 0.03 s** |
| tseitin[v], 3-regular, connected | grows with size | v = 6–300 (9–450 vars) | **15** | 0 | 0 | none (max 2.5 s at v = 80; 0.10 s at v = 300) |
| chain_len[k], separator width 2 | fixed | k = 2–64 (22–766 vars), 3 seeds | 16 | 0 | 2 | k = 64, seeds 1 and 2: budget (seed 0 decided in 4.3 s) |
| chain_wide[s], 4 blocks | grows (s = 2–10) | 46–70 vars, 3 seeds | 18 | 0 | 0 | none (max 1.5 s) |
| random 3-CNF, ratio 4.26 | – | n = 20–140, 3 seeds | 3 | 6 | 9 | n = 40: declined (2.0 s); n ≥ 80: all budget |

**Steps.**
* PHP n = 2, 3: cycle-repair router.
* Tseitin: cycle-repair router, with one input decided by R1.
* chain_len: R1 up to k = 8, then the cycle-repair router.
* chain_wide: R1 at s = 2, then the cycle-repair router.

## Reading

* **A family that defeats the whole union: pigeonhole.** Every
  PHP(n+1, n) with 4 ≤ n ≤ 9 is **declined**, in 0.03–1.1 s, so every step
  gives up rather than timing out. This is a measured non-recognition
  result for n = 4–9. The first counterexample to "the union covers PHP" is
  PHP(5,4), with 20 variables and 45 clauses.
* **All sizes, conditionally.** By Haken's theorem every resolution
  refutation of PHP(n+1, n) has size 2^Ω(n).
  * Several steps produce verdicts with resolution certificates: DPLL
    leaves, unit-propagation kernels, 2-SAT/Horn terminals, and the F17/F85
    split certificates, whose kernels are refuted by DPLL.
  * Any such step whose running time is at least the size of the
    certificate it implicitly builds cannot decide PHP(n+1, n) within a
    fixed budget for large n. This is a lower bound for those stated rules.
  * The parity steps (r6, the cycle-repair router's parity solver) are not
    resolution-bounded. They do not apply to PHP, which has no XOR
    structure, and they decline it.
  * This is not a proof that every F114 step declines PHP at every n. It
    rests on the measured range plus the resolution bound for the
    resolution-based steps.
* **Tseitin is not a defeating family.**
  * It is resolution-hard on expanders.
  * The cycle-repair router's parity solver decides it in time roughly
    linear in size (0.1 s at 450 variables).
  * So "resolution-hard" does not imply "hard for this union". Gaussian
    elimination is outside resolution.
* **Fixed width, growing size (chain_len): a timeout, not non-recognition.**
  * The separator width stays 2.
  * The first failure is at k = 64 (766 variables): 2 of 3 seeds hit the
    budget inside the cycle-repair router, and the third is decided in
    4.3 s.
  * R1 stops being the deciding step after k = 8, because R1 splits on one
    separator and solves the remaining large component by DPLL.
  * Recursive separator decomposition would keep this family polynomial. As
    stated, the union only times out.
* **Growing width, near-constant size (chain_wide):** all decided up to
  separator width 10.
  * Every instance is UNSAT, and one UNSAT block already suffices (the same
    ratio issue as V3).
  * So this tests little about width.
* **Random 3-CNF:** declined from n = 40, then budget from n = 80. This is
  the known residue (F65), now with the declined / timeout split.
* **For V10.** PHP(n+1, n) for n ≥ 4 and random 3-CNF at threshold with
  n ≥ 40 are concrete members of the union's complement, both with
  independently known truth.
