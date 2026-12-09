# V81: a faster capacity search at 200k+ clauses (measured alternative)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V81.

* **Code:** [`experiments/claude_v81_fast_capacity.py`](../../experiments/claude_v81_fast_capacity.py).
* **Output:**
  * [`run.json`](../../experiments/results/claude-v81-fast-capacity/run.json): the final run.
  * [`run_first.json`](../../experiments/results/claude-v81-fast-capacity/run_first.json):
    the first run, which had no retry.
* **Replay:** `python3 -m experiments.claude_v81_fast_capacity`, about
  45 min. It runs on V62's and V72's frozen panels and checks each hash.

## Profile: the expensive operation

I profiled V72's bubble encoding at k = 4, n = 64 (244k clauses), running
V74's route without a budget. It took 98 s in total:

* **89 s in `V68.direct_proof`**: about 74k RUP tests, at roughly 1.2 ms of
  propagation each;
* everything else, including normalization, Engine construction and
  component building, took under 10 s.

The cause is the capacity search. It tries c = 1, 2, … upwards, and **every
c below the true capacity is a satisfiable problem**, so the candidate-lemma
sweep runs in full for both counters before it fails. The task assumed the
cost was input handling; it is not.

## Alternative

1. Compute a **greedy bound** m. Set the hole's variables true one by one,
   keeping each as long as unit propagation over the local clauses finds no
   conflict.
2. Try the direct proof at c = m, with both counters.
3. If that fails, use V68's upward search.

Any proved c is sound. A capacity that is too loose only weakens the
counting, and the certificate is checked as before. Unit propagation is
complete for the subset, Sinz, totalizer, bubble and order encodings, so
there m is the true capacity.

**Process notes:**

* **Loose capacities on the adder.** Unit propagation is incomplete on the
  adder's XOR bits, so m overestimates the capacity. The proof at m
  succeeds, the counting then fails, and in the first run all 14 adder
  instances were lost. The route now **retries with V68's upward search**
  when the greedy route finds no certificate.
* **A timing race in `trial()`.** The CPU timer can fire inside `trial()`'s
  own cleanup when a route returns at the limit. That crashed one rerun,
  and the measurement code now counts it as a budget stop.

## Results (10 CPU s each; 0 wrong; **0 certificates on SAT inputs**)

| panel (UNSAT) | V74 | V81 | only V81 | only V74 | CPU when both decide |
|---|---|---|---|---|---|
| V62 (59) | 56 | **57** | Sinz k = 5, n = 64 | none | 61.9 → **33.6 s** |
| V72 (64) | 59 | **60** | bubble k = 4, n = 64; order k = 4, n = 64 | adder k = 4, n = 32 | 57.1 → **48.0 s** |

* **Net +2**, and inputs decided by both run **1.2–1.8× faster**.
* **The cost moved to SAT inputs**, 252.8 → 317.2 s in total, because
  inputs without a certificate now pay for the greedy pass and the retry.
* The adder instance was lost because the retry has to redo the search
  after the greedy pass inside the same 10 s.

## Verdict

Adopt the greedy start, with the retry, in the next freeze (V85). Bound its
extra cost on SAT inputs with V83's per-component budget, which is being
measured now.
