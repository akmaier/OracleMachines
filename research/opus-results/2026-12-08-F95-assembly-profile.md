# F95: where the split's time goes after assembly

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F92.

* **Base revision:** `76355b40`.
* **Replay command (~5 min):** `python3 -m experiments.claude_f95_assembly_profile`
* **Code:** [`experiments/claude_f95_assembly_profile.py`](../../experiments/claude_f95_assembly_profile.py).
* **Output:** [`run.json`](../../experiments/results/claude-f95-assembly-profile/run.json).

## Setup

* **Profiled.** One cProfile per input of F92's group step (cap 1,024, F72
  memo, F58 hoisted, F42 rule).
* **Inputs.** F76's 18 g = 10 refutations and F83's 9 decided family-2
  refutations.
* **What is reported.** Cumulative CPU per part, as a share of the step.
  The profiler roughly doubles absolute times.
* **Overlap.** `physical_normalize` is called both on each assembled kernel
  and inside the selector, so its share overlaps with the selector's.

## Results

| part | g = 10 (2,486 kernels) | family 2 (1,425 kernels) |
|---|---:|---:|
| group capture (`capture_all`) | 6.7 % | 6.6 % |
| probe pass (`probe_all`: one full replay per cover index) | 10.0 % | 11.6 % |
| joint-state search (`F70.search`) | 0.0 % | 0.4 % |
| kernel assembly + refutation (`assembled_unsat`) | **69.7 %** | **67.2 %** |
| · of which `physical_normalize` (all calls) | **49.2 %** of the step | **49.0 %** |
| · of which `selector_route` | 25.5 % | 22.7 % |
| rest (joint enumeration with pruning, step code) | 13.5 % | 14.2 % |
| profiled ms per kernel | 25.3 | 18.3 |

## Reading

* **Normalization is now the dominant cost, about half of the group step.**
  It runs once on each assembled kernel and again inside the selector.
  * `physical_normalize` is the common normalizer
    (`cnf_residual_dag.normalize`) with stable variable labels. It is a
    whole-CNF pass, so it does not decompose per group the way the
    replay did.
* **The other parts are small.**
  * The probe pass (10–12 %) is per split, not per kernel.
  * Capture is 7 %, and the joint enumeration with pruning about 14 %.
* **Candidate levers, in order of how invasive they are:**
  1. **Avoid normalizing twice.** Check whether the selector's own
     normalization makes the first one redundant for the verdict. The
     kernel hashes (certificates) would still use the first one.
  2. **Cheap pre-normalization.** Deduplicate the assembled clause list
     before normalizing, since many tables give identical clauses.
  3. **Incremental normalization** across neighbouring covers. Hard,
     because the normalizer is global.
* **F97** is added to measure levers 1 and 2, with identical verdicts
  required.
