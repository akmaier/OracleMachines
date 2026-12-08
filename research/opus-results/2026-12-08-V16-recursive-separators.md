# V16: recursive separator decomposition

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V16.

* **Base revision:** `747c5037`.
* **Replay command (~40 min):** `python3 -m experiments.claude_v16_recursive_separators`.
  `--summarize` rebuilds `run.json` from `run.jsonl`; the first run's
  summary step crashed on a `sorted(default=)` bug after all rows were
  written.
* **Code:** [`experiments/claude_v16_recursive_separators.py`](../../experiments/claude_v16_recursive_separators.py).
* **Output:** [`run.json`](../../experiments/results/claude-v16-recursive-separators/run.json),
  [`run.jsonl`](../../experiments/results/claude-v16-recursive-separators/run.jsonl).

## Route

**`rsolve` runs these steps on a formula:**
1. Unit propagation.
2. Connected components, each solved independently.
3. A component of ≤ 128 variables, or one without a cut, goes to DPLL.
4. Otherwise it finds a **balanced small cut** S of at most 4 vertices: a
   minimum vertex cut across the middle band of a double-sweep BFS axis.
   R1's own 2-separator search is gated at 128 variables and is cubic,
   which is why R1 stops applying at 16 blocks.
5. For each boundary value it recurses, with results memoized by clause
   set.

**In the dispatcher.**
* `recursive_route` runs first on sources with more than 128 variables and
  a cut.
* Otherwise, F114's frozen route runs in the rest of the same 10 CPU s
  `trial()` budget.
* SAT models are checked on the original clauses.
* For each UNSAT verdict, the **top-level** refutation table is checked by
  **V1's strict checker** (rows refuted by Z3).

## Results (260 inputs, 0 wrong)

| family | inputs | F114 decided | **with V16** | gained | lost |
|---|---:|---:|---:|---:|---:|
| chain, ratio 4.4 (V8's), k = 8–256 | 18 | 9 | **18** | 9 | 0 |
| chain, ratio 3.2 (near threshold), k = 8–256 | 18 | 3 | **17** | 14 | 0 |
| V13 sepchain_k16 | 16 | 2 | **16** | 14 | 0 |
| V13 sepchain_k32 | 16 | 0 | **16** | 16 | 0 |
| V13 sepchain_k4 / k8, portstar g4 / g8 / g12 | 80 | 79 | 79 | 0 | 0 |
| V13 perturbed families | 112 | 44 | 42 | 0 | **2** |
| **all** | 260 | | | **53** | **2** |

**First size not decided**

| chain family | F114 | with V16 |
|---|---|---|
| ratio 4.4 | k = 64 | none up to k = 256 (3,070 vars), max 5.7 s |
| ratio 3.2 | k = 16 | k = 256: 1 of 3 seeds on budget; the others decided in 4.7 / 5.8 s |

**CPU.** Chains of 16 / 32 / 64 / 128 / 256 blocks take about
0.1 / 0.4 / 1.2 / 2.5 / 5 s. That is roughly linear in size, with 1–24
splits and memo hits on repeated boundary states.

**Certification.** **46 / 46** top-level UNSAT tables are accepted by V1's
strict checker. All SAT models are checked by `trial()`.

**The two losses**, both V13 `sepchain_k16_*_perturbed`:
* The cross-block clauses leave a cut, but of 4 vertices, with large
  DPLL leaves.
* The recursion uses the whole budget, where F114's cycle router had
  decided them.

## Reading

* **Recursion removes the separator rule's size limit on chain-like
  sources.**
  * The near-threshold held-out families (V13 k = 16 / 32) go from 2 of 32
    to **32 of 32** decided.
  * V8's chain family is decided to 256 blocks in at most 5.8 s.
  * V8's timeout at 64 blocks was a property of the stated rule (one
    split), not of the family.
* **Cost of the order.** Running the recursion before the existing steps
  costs 2 perturbed inputs.
  * A fix is to cap the recursion's budget share, or to require cuts of at
    most 2 vertices.
  * That is a policy choice to make before any freeze.
* **The certification gap.** Only the top-level table is checked by V1.
  Nested tables are trusted to the recursion, and each table row is refuted
  by Z3 rather than by a proof. Per-level tables or RUP rows would close
  this.
