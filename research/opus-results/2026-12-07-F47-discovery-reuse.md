# F47: reusing discovery's scan makes the split 1.49× faster

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F37.

* **Base revision:** `4aea9016`.
* **Command (652 s wall):** `python3 -m experiments.claude_f47_discovery_reuse`
* **Code:** [`experiments/claude_f47_discovery_reuse.py`](../../experiments/claude_f47_discovery_reuse.py).
* **Output:** [`experiments/results/claude-f47-discovery-reuse/run.json`](../../experiments/results/claude-f47-discovery-reuse/run.json).

## Change

In `cnf_two_center_router.discover`, everything before the per-group
`bounds_from_demands` call reads only the CNF, never the forced ports:

* the scope/owner scan;
* the port and orientation scan;
* the block classification;
* the connected port groups.

`cached_discover` memoizes that scan per CNF object (identity-checked,
tuples only). It then runs the unchanged per-group `bounds_from_demands`,
looked up on the router at call time so that the repair patch still
applies. The router file is not modified.

## Results (F29's 12 g = 6 split refutations, 768 joint covers)

| | without reuse | with reuse |
|---|---:|---:|
| strong-kernel hashes identical | — | **768 / 768** (12 / 12 inputs) |
| verdicts identical | — | 12 / 12 (all refuted) |
| group-step CPU | 78.87 s | **52.90 s** |
| CPU per kernel | 0.1027 s | **0.0689 s** |
| scan reuses per input | — | 64 |

* **The speedup is 1.49×.** The scan accounted for about a third of the
  split's cost.
* **The projected g = 7 cost is 9.89 s.** F46's slowest refutation took
  14.74 s; scaled by the measured ratio it gives 9.89 s. That is under 10 s
  but **over the 9.5 s usable budget**, so g = 7 is not yet safely inside.
* **F17's certificates are unaffected.** The kernels are identical, so
  the certificates still replay.

## Next

`replay` performs a similar whole-CNF scan (demands, masks, tables). It
depends only on the CNF and the certificate's blocks and group ids, which
are identical across joint covers. F48 memoizes it. The aim is to bring
g = 7 under 9.5 s; a dispatcher freeze would then need the cap raised to
128.
