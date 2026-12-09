# V67: twenty-fifth freeze, union Hall and capacity Hall in the certified dispatch

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V67.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v67-ordered-certified/manifest.json).
  It holds 3,023 inputs plus route-file hashes, and was committed in
  `6d09d87a` before the run.
* **Replay:** `python3 -m experiments.claude_v67_ordered_certified`, about
  7 h.
* **Code:**
  * [`experiments/claude_v67_ordered_certified.py`](../../experiments/claude_v67_ordered_certified.py);
  * step implementations in [`experiments/claude_v67_step_costs.py`](../../experiments/claude_v67_step_costs.py).
* **Output:** [`run.json`](../../experiments/results/claude-v67-ordered-certified/run.json) and
  [`run.jsonl`](../../experiments/results/claude-v67-ordered-certified/run.jsonl).

## Before the freeze: step costs (the V48 lesson)

All step costs were measured on V38's 2,178 controls before freezing.

* **Union Hall step,** with V59's overlap search bounded to 20 rounds: at
  most 0.75 s.
* **Capacity step without a gate:** at most 9.2 s, and more than 1 s on 590
  of the first 1,234 controls (F114, `repair`), deciding none of them.
  Kept: [`step_costs_ungated_partial.jsonl`](../../experiments/results/claude-v67-ordered-certified/step_costs_ungated_partial.jsonl).
* **With a structural gate and a 2 s budget:** median 0.001 s, maximum
  2.4 s, 69 s in total. See [`step_costs_gated.json`](../../experiments/results/claude-v67-ordered-certified/step_costs_gated.json).
  The gate skips the step when more than 80 % of pigeon variables occur
  positively in other pigeon-only clauses. V80 later showed that noise
  defeats this gate.
* **Local search was considered and dropped.** On V56's 13 large SAT
  matching misses, WalkSAT decided 0 of 13 and matching-guided CDCL
  phases 3.

**Dispatch** (one 10 CPU s budget per input):

1. counting with 64 seeds;
2. GF(2) with width up to 12;
3. **union Hall**: colouring, then shaping, then overlap search with at
   most 20 rounds;
4. literal counting;
5. **capacity**: V74, behind the gate, with the 2 s budget;
6. CDCL.

## Results (0 wrong; every verdict certificate-checked)

**2,916 / 3,023 decided.** The slowest decided input took 9.70 s. The load
average was 3.8–6.0.

| inputs | V67 | V56 / standalone comparator |
|---|---|---|
| V56's 2,439 | **2,419** | V56 2,421: lost `ordering_15` (CDCL at 8.95 s in V56) and `sat_200_4_1` (CDCL at 9.76 s); gained none |
| V58 unique-violator attack (24) | **24** | V54 0, two-order 11 |
| V57 adversarial noise (54) | **54** | — |
| V69 timetabling (72) | **72** (UNSAT 36 by capacity) | V66 12 of 36 UNSAT |
| V70 fresh timetabling (72) | **71** (UNSAT 35) | V70 standalone 36 / 36 |
| V74 scheduling (72) | **72** (UNSAT: capacity 27, CDCL 9) | V74 standalone 27 / 36 |
| V61 capacity, subsets (44) | 36 (UNSAT 17 / 22) | V61 standalone 22 / 22 |
| V62 encoded capacity (118) | 87 (UNSAT 43 / 59) | V68 standalone 56 / 59 |
| V72 held-out encodings (128) | 81 (UNSAT 43 / 64) | V70 standalone 59 / 64 |

**Decisions by step:**

| step | decisions |
|---|---|
| CDCL, SAT | 1,673 |
| CDCL, UNSAT | 715 |
| **capacity** | **200** |
| counting | 95 |
| GF(2) | 65 |
| Hall, colouring | 51 |
| Hall, shaped | 49 |
| literal counting | 44 |
| **Hall, overlap** | **24** |

* **New coverage.** The union Hall step decides V58's attack (24 of 24),
  which V56's Hall step lost entirely. The capacity step adds 200
  certificate-backed decisions on families that CDCL cannot handle
  (weak PHP, timetabling, scheduling).
* **Cost on the old inputs:** −2. Both were CDCL decisions close to the
  limit in V56, pushed over by the new steps. All of F114 (1,489) is still
  decided.
* **The budget costs coverage on large capacity instances.**
  * Inside the dispatch, capacity decides 43 of 59 (V62) and 43 of 64
    (V72), against 56 and 59 standalone with 10 s.
  * The step gets only 2 s, after the earlier steps have also used time.
  * This matches the pre-measurement for a 2 s budget (106 of 123 on
    V62 + V72).

## Verdict and next steps

V67 is the most capable certified dispatch so far: 2,916 decided, 0 wrong.
It costs 2 of V56's inputs, both on the CDCL time limit.

* **V85**, the next freeze, adopts V81's greedy start, which made capacity
  1.2–1.8× faster on shared decisions. It also adopts V83's per-component
  budget, which is still being measured, and XOR width 16 (V76).
* **V79** emits and verifies V67's certificates with the standalone
  verifier.
