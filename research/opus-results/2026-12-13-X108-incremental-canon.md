# X108: X87's canonical search, 6–10× faster at m ≥ 65 with identical output; the cost was bookkeeping, not refinement

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X108 (growing-family bound, after Z1 / X96).

## Finding before the change: refinement was already incremental

* **What the task asked.** The row asked to replace "the per-child full refinement by an incremental one".
* **What a profile shows.** On Z1's adder hole (m = 65), X87's refinement is already seeded with only the individualized cell, and it costs 0.6 s of 4.5 s. The rest is search bookkeeping:
  * a Python-level copy of the whole cell dictionary for every child;
  * re-checking every stored automorphism against the whole path at every node, 1.9 M generator steps;
  * a scan of all cells for the target cell.

## Change (`experiments/claude_x108_incremental_canon.py`; X87 unchanged)

`order_hole` is X87's: the same graph, colours, refinement, split-log traces, orbit pruning, back-jumps, leaf keys and emitted order. Two bookkeeping changes alter no decision:

* **Undo trail.** A child's refinement writes cells in place and records (start, old cell). These are undone when the child returns or is trace-cut. `col` is still copied, as a C-level list copy.
* **Inherited fixing set.** The automorphisms fixing path + (pick) are the parent's fixing set filtered by π(pick) = pick, plus newly found ones checked against the whole path. This is the same set in the same order as X87's.

The target-cell scan is unchanged.

**Identity check.** For every input, both arms run one after the other in interleaved order. The emitted order, the local form and all stats counters (refinements, leaves, automorphisms, jumps, pruned, trace cuts) are compared.

**Inputs:**
* Z1's first holes, full search with no early exit: totalizer, adder, modulo totalizer and Sinz, n = 4–64;
* renamed adders: X75's transform at seeds 108108–108110, every hole ordered with X87's early-exit set, k = 2, 3 and n = 8–64. These are untouched bytes, not used by X96.

**Run:**
* **command:** `python3 -m experiments.claude_x108_incremental_canon`;
* **base:** `b73f4192`;
* load about 20, about 25 min.

**Results files:**
* `run.jsonl` sha256 `3123046f…67f2`;
* `run.json` sha256 `286382b9…2f81`.

## Result: 44 / 44 identical outputs and counters; one shape class per instance in both

| input | m | X87 CPU | X108 CPU | speed-up |
|---|---|---|---|---|
| Z1 totalizer, first hole | 33 / 65 / 129 | 0.11 / 2.0 / 27.3 s | 0.06 / 1.5 / 2.8 s | 1.8 / 1.3 / 9.9× |
| Z1 adder, first hole | 33 / 65 / 129 | 0.31 / 7.9 / 75.4 s | 0.18 / 1.0 / 7.5 s | 1.7 / 7.8 / 10.1× |
| Z1 mto, first hole | 33 / 65 / 129 | 0.16 / 3.7 / 35.3 s | 0.09 / 0.6 / 4.7 s | 1.9 / 6.1 / 7.6× |
| Z1 Sinz (control) | 9–129 | ≤ 0.03 s | ≤ 0.03 s | 0.75–1.7× |
| renamed adder k = 2, all holes | 33 / 65 / 129 | 0.7–1.9 / 17.5–18.6 / 143–147 s | 0.44–0.45 / 2.7–4.0 / 16.5–20.6 s | 1.5–4.2 / 4.4–7.0 / 7.1–8.7× |
| renamed adder k = 3, all holes | 49 / 97 / 193 | 2.4–3.7 / 29.1–29.6 / 216–224 s | 0.9–2.1 / 6.2–6.5 / 35.7–36.2 s | 1.2–4.0 / 4.5–4.8 / 6.0–6.3× |

* **Load.** CPU was measured at load about 20 with interleaved arms. The X87 times are 2–3× Z1's at the same m, from the load, so the ratios are the reliable numbers.
* **The growth exponent drops from about 4 to about 2.7–2.9.** Fitted on Z1's tree holes between m = 33 and 129, X87 gives 3.9–4.0 under this load and X108 gives 2.7–2.9. That matches Z1's bound: at most m(m+1)/2 refinements, each now O(|hole|) = O(m) without the per-child O(N) copy.
* **Order CPU vs the 10 s clock** (ordering only, all holes of a renamed instance):

  | | X87 fits | X108 fits | X108 misses |
  |---|---|---|---|
  | k = 2 | m ≤ 33 | m = 65 (2.7–4.0 s) | m = 129 (17–21 s) |
  | k = 3 | m ≤ 49 | m = 97 (6.2–6.5 s) | m = 193 (36 s) |

## Consequence and what was not measured

* **The search is now near Z1's refinement bound.** With the per-child copy and the per-node automorphism re-check gone, the remaining cost is split between refinement (about 0.65 s at m = 65), leaf emission plus `canon_signed` (about 0.84 s) and the target-cell scan (about 0.5 s).
* **One clock of ordering now reaches about twice the hole width.**
* **Not measured: the largest renamed size certified by v7b's gate in one clock.** That needs X108 wired into a policy (a v7d module, with v7b's manifest left frozen) and a paired cold run. Ordering plus the shape build must fit together in the clock, so the order CPU above is an upper bound on reach. This is a natural next row.

## Files

* Code: `experiments/claude_x108_incremental_canon.py`
* Results: `experiments/results/x108-incremental-canon/run.jsonl`, `run.json`
