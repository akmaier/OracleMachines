# Y6: the cost that grows on renamed SAT witnesses is X88's per-class capacity probe; one UP check per hole fixes it (39 / 39)

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y6 (December 12 review, after X104).

## Inputs and arms (`experiments/claude_y6_renamed_witness_cost.py`)

* **Bases.**
  * X104's five timeout bases: `wphp_sinz_sat_4_64`, `_5_64`, `wphp_totalizer_sat_5_64`, `wphp_bubble_sat_4_64`, `wphp_commander_sat_4_64`.
  * Eight size-matched successes from the same families: k = 2, 3 at n = 64; k = 4, 5 at n = 32.
* **Three presentations of each base:**
  * untransformed;
  * X75's transform at seed 104104 (X104's first);
  * a **broken-equivalence near-miss**: one encoding clause of hole 5 dropped before that same transform. It stays SAT, but hole 5 is no longer isomorphic to the others.
  * That makes 39 inputs.
* **Arms.** Each runs as one cold process with RLIMIT_CPU = 10 s for the whole arm, reporting per-step CPU for holes (X60), capacity, placement, completion (V89 with the hole literals fixed) and check (`verify_model`):

| arm | capacity step |
|---|---|
| `x88` | X88 as is: one UP probe per `canon_signed` class |
| `iso` | probe hole 0; every other hole reuses hole 0's capacity **only after its isomorphism to hole 0 is certified** (X87 canonical form equal, early exit on the known form), else it is probed. The isomorphism CPU, i.e. the cold cost of proving it, is reported. |
| `verify` | probe hole 0; every other hole must accept that capacity in one UP-consistency test (c literals true, the rest false), else it is probed |

* **Run:**
  * load about 20, 3 jobs, about 15 min;
  * **command:** `python3 -m experiments.claude_y6_renamed_witness_cost W6DIR WORKDIR`;
  * **base:** `12ecfbd8`.
* **Results files:**
  * `run.jsonl` sha256 `2587acbe…eafeab`;
  * `run.json` sha256 `d5b74de7…ae7bd`.

## Result: every model produced is checked; 0 models rejected

| arm | untransformed (13) | transformed (13) | near-miss (13) |
|---|---|---|---|
| `x88` | 13 | 6 (7 timeouts) | 5 (7 timeouts, 1 failed completion) |
| `iso` | 3 (10 timeouts) | 3 | 2 (1 failed completion) |
| **`verify`** | **13** | **13** | **13** |

**Per-step work.** Capacity CPU (probes) for each base and presentation; "—" marks a timeout before the capacity step finished:

| base | x88 untransformed | x88 transformed | verify untransformed | verify transformed | iso transformed |
|---|---|---|---|---|---|
| sinz_2_64 | 0.10 s (1) | 2.5 s (64) | 0.35 s | 0.47 s | 2.8 s (iso 2.7 s) |
| sinz_3_64 | 0.16 s (1) | 5.5 s (64) | 0.63 s | 0.85 s | 6.7 s (iso 6.6 s) |
| totalizer_4_32 | 0.09 s (1) | 2.3 s (32) | 0.31 s | 0.38 s | — |
| sinz_5_32 | 0.26 s (1) | 4.1 s (32) | 0.59 s | 0.73 s | 4.3 s (iso 4.1 s) |
| sinz_4_64 (X104 timeout) | 0.35 s (1) | — | 1.30 s | 1.46 s | — |
| bubble_4_64 (X104 timeout) | 0.65 s (1) | — | 2.31 s | 2.96 s | — |

* **The cost that grows is the capacity probe, confirming X104's inference.**
  * Untransformed, every base has one class and one probe (0.1–0.7 s).
  * Transformed, `canon_signed` splits the holes into one class each, so X88 probes 32–64 times. Its capacity step alone costs 2.3–6.2 s where it finishes, and all five X104 timeout bases plus `bubble_3_64` and `commander_3_64` time out.
  * Placement, completion and check stay small (complete ≤ 2.5 s, check ≤ 0.9 s, by the per-step events).
* **One UP check per hole removes the growth.** `verify` produces a checked model on all 39 inputs, including all five X104 timeout bases transformed, at a CPU ratio of 1.2–1.4 transformed to untransformed (e.g. `bubble_4_64` 6.4 → 8.8 s).
* **Certifying the isomorphism first is the expensive way to reuse.** X87's canonical form for each hole costs 2.4–6.9 s at n = 32–64 (the iso CPU column). That is too slow for tree-like holes; `iso` times out on every totalizer, bubble and commander base, even untransformed.
* **The near-miss shows what each arm trusts.**
  * `iso` detects the broken hole: 2 probes instead of 1, because hole 5's canonical form differs.
  * `verify` accepts hole 5 with hole 0's capacity. That is sound here, because dropping a clause only loosens the hole, and the transported model is checked against every original clause anyway.
  * On `sinz_5_32` the broken hole's own UP probe returned a larger capacity. The matching then over-filled it, and the completion failed for `x88` and `iso`, while `verify` (capacity c₀ everywhere) found a model.
  * **The model check, not the capacity reuse, is what guarantees soundness.** Every model in every arm was checked by `verify_model`.

## Consequence

* **Recommendation for X88 / any policy pre-step:** probe one hole, then accept each other hole by a single UP-consistency test at that capacity. This costs O(holes × |hole|), is invariant under renaming, and closes X104's 25 misses without proving any isomorphism.
* **An isomorphism-gated reuse is correct but costs X87's canonical search per hole** (Z1: about m² refinements). It pays off only when the canonical form is needed for other reasons, for example the shape classes of a refutation.

## Files

* Code: `experiments/claude_y6_renamed_witness_cost.py`
* Results: `experiments/results/y6-renamed-witness-cost/run.jsonl`, `run.json`
