# W29: canonical labelling with backtracking for hole classes

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W29.

* **Code:** [`experiments/claude_w29_canonical_search.py`](../../experiments/claude_w29_canonical_search.py).
* **Output:** [`run.json`](../../experiments/results/w29-canonical-search/run.json).
* **Replay:** `python3 -m experiments.claude_w29_canonical_search`.

## Change

W28 showed that W13 individualizes a single vertex per tie. That is not
canonical when colour refinement leaves non-automorphic auxiliaries tied.

W29 searches instead:

* at each tie it branches over every member of the smallest tied class;
* it keeps the order with the smallest V66 key;
* it stops after CAP leaves, then follows W13's single path.

CAP = 512 was set before the full run, from a pilot on W28's trap: 64
leaves left 3 keys, 512 left 1. Soundness never depends on the search,
because equal keys still mean identical positional clause sets.

## Results (0 wrong)

### W28's constructions: 37 components × 20 isomorphic copies

| | canonical components | trap (hexagon + 2 triangles) | CPU |
|---|---|---|---|
| W13 | 36 / 37 | 15 keys | 6.4 s |
| **W29** | **37 / 37** | **1 key** | 12.4 s |

### V81 capacity alone on W13's 825 W12 presentations

| | W13 | W29 | CPU W13 / W29 |
|---|---|---|---|
| originals (75) | 72 | 72 | 144 / 142 s |
| shuffles (750) | 719 | 717 | 1,453 / 1,468 s |

W29 decides 1 input W13 does not. It loses 3 shuffles of `wphp_sinz_5_32`,
which take 9.4–9.8 s under W13 and 10.0–10.3 s under W29: near-limit
inputs, given the search's small extra cost.

## Findings

* **The search closes W28's gap.** The trap goes to 1 key, and every
  component tested is canonical.
* **On the real panels it changes nothing.** No encoder component needs it
  (W28), the CPU difference is about 1 %, and the decision differences are
  near-limit noise.
* **Recommendation:** keep W13's single path, behind W26's guard, as the
  default. Keep W29 as the canonical fallback for encoders whose
  auxiliaries are WL-equivalent but not automorphic, if such encoders turn
  up.
