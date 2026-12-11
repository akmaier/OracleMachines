# X38: a bound on component solves for the SAT matching models

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X38 (growing-family bound, after X6 / X24).

## Setting

* **Instances.** Tight weak-PHP siblings PHP(kn, n): m = kn pigeons and n holes of capacity k, where every pigeon clause has one literal in every hole. Holes are encoded by W112's adder or W111's modulo totalizer, at k = 2.
* **Unit of cost.** One "solve" is one V89 call on a single hole's clause component, with some of its occupying literals fixed. Its own cost depends on CDCL and is not bounded here.

## Bounds

* **X6 matching: solves ≤ n·(⌈log2(m + 1)⌉ + 1).** This holds for any instance, with no assumption.
  * The capacity probe is a binary search for the largest t in [0, |occ_h|] (|occ_h| = m) such that "first t occupying literals true, the rest false" is satisfiable. That takes at most ⌈log2(m + 1)⌉ solves per hole.
  * Reconstruction is one solve per hole.
  * Recovery and max flow call no solver.
* **X24 oracle matching: exactly m oracle calls on a tight instance with symmetric holes.** "Symmetric" means a hole's component with S true and its other occupying literals false is satisfiable iff |S| ≤ k.
  * Pigeons are placed in order, each trying its literals in least-loaded-hole order.
  * **Invariant:** hole loads differ by at most 1. Before pigeon p (0-based) is placed, the total load is p < kn, so the least-loaded hole has load below k.
  * Pigeon p has a literal in every hole, so its first try targets that hole. S ∪ {l} then has size at most k, so it is feasible by symmetry, and it is accepted with **one** call.
  * The final reconstruction reads the cached models of the last accepted sets, with no further calls.
  * Hence calls = m. The invariant needs symmetry only. Perturbations that break symmetry can make a first try fail, which triggers swaps and extra calls.

## Measured (`python3 -m experiments.claude_x38_matching_bound`)

**Originals** (adder and modulo totalizer, n = 16–128):

| family, n | m | X6 solves (bound) | X24 calls (= m?) |
|---|---|---|---|
| adder / mto, 16 | 32 | 96 (112) | 32 ✓ |
| adder / mto, 32 | 64 | 224 (256) | 64 ✓ |
| adder / mto, 64 | 128 | 512 (576) | 128 ✓ |
| adder / mto, 128 | 256 | 1,152 (1,280) | 256 ✓ |

* **8 / 8 within the X6 bound.** In fact it is exactly n·⌈log2(m + 1)⌉: the binary search takes ⌈log2(m + 1)⌉ − 1 probes per hole, plus the reconstruction.
* **8 / 8 have exactly m oracle calls.**

**X24's perturbed instances** (160, at n = 16 and 32):

* **X6:** 160 / 160 within its bound, as expected, since that bound needs no assumption.
* **X24:**
  * exactly m calls on 136;
  * **above m on 24**, up to 3.41 × m;
  * 9 of those 24 still found a model; the other 15 are where X24's augmentation is incomplete (X24 / X30).
* **First violated assumption:** adder n = 16, perturbed6 (100 calls for m = 32). The one-literal perturbation makes a hole asymmetric (X20), so the least-loaded first try fails, and swaps follow.

## Consequences

* **On symmetric tight instances the SAT side has a linear solve count:** m component solves for X24, and n·O(log m) for X6. Total cost is linear in the instance times the cost of one component solve.
* **The symmetry assumption is the precise boundary.** Perturbations that break it cost up to 3.4× more calls, and can defeat the greedy augmentation altogether (X30).

## Files

* Code: `experiments/claude_x38_matching_bound.py`
* Result: `experiments/results/x38-matching-bound/run.json`
