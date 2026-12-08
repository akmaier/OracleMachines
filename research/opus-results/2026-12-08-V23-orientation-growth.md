# V23: how orientation proofs grow with the number of groups

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V23.

* **Base revision:** `e8f5b34b`.
* **Replay command (~30 min):** `python3 -m experiments.claude_v23_orientation_growth`
* **Code:** [`experiments/claude_v23_orientation_growth.py`](../../experiments/claude_v23_orientation_growth.py).
* **Output:** [`run.json`](../../experiments/results/claude-v23-orientation-growth/run.json),
  [`run.jsonl`](../../experiments/results/claude-v23-orientation-growth/run.jsonl).

## Setup

* **Generators**, run with new seeds:
  * F18 base plus F30 cross tables (`f18`);
  * F80's family 2 (`f80`);
  * F101's family 3 (`f101`).
* **Sizes.** g ∈ {6, 8, 10, 12}, 8 sources each, so 96 sources. Truth by
  Z3.
* **Per source:**
  * all 2^g orientation leaves, tested by V18's engine;
  * for UNSAT sources, V15's proof (with cover-split leaves) and V18's
    check.

## Results

**Groups.** All g groups are recovered on all 96 sources.

| family | g | UNSAT / 8 | leaves UP-refuted, UNSAT sources | leaves UP-refuted, SAT sources | proofs accepted | cover-split leaves | max lines | max check CPU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| f18 | 6 | 0 | – | 90.4 % | – | – | – | – |
| f18 | 8 | 2 | 100 % | 95.1 % | 2 / 2 | 0 | 3,583 | 0.79 s |
| f18 | 10 | 0 | – | 97.2 % | – | – | – | – |
| f18 | 12 | 1 | 100 % | 98.7 % | 1 / 1 | 0 | **59,344** | **20.6 s** |
| f80 | 6 | 0 | – | 84.2 % | – | – | – | – |
| f80 | 8 | 1 | 96.9 % | 93.8 % | 1 / 1 | **8** | 4,101 | 0.17 s |
| f80 | 10 | 0 | – | 95.3 % | – | – | – | – |
| f80 | 12 | 2 | 99.4 % | 95.0 % | 2 / 2 | **48** | **65,841** | **28.1 s** |
| f101 | 6 | 1 | 100 % | 88.2 % | 1 / 1 | 0 | 974 | 0.27 s |
| f101 | 8–12 | 0 | – | 94–98 % | – | – | – | – |

* **All 7 UNSAT sources** have an accepted proof.
* **No leaf failed to close.**
* **UNSAT is rare at these generator settings:** 7 of 96 sources.

## Reading

* **Growth law.** The proof has 2^g leaves, plus merges with about
  (minus ports per group) lines each. So the size is Θ(2^g · m), where m is
  about 10–20 minus ports per group.
  * Measured: about 1k lines at g = 6, about 4k at g = 8, and 59–66k at
    g = 12. That is the ×16 per +4 groups the law predicts.
  * Check CPU at g = 12 is 7–28 s, beyond the 10 s deadline.
  * The split, in contrast, grows with the number of surviving joint
    covers. That is also exponential in g, but with a base set by the
    covers per group rather than 2.
* **The all-leaves-UP property is false in general.** On family 2 (F80),
  4-cover groups leave 8 leaves at g = 8 and 48 leaves at g = 12 that UP
  does not refute. All of them close by one group's cover split. So the
  provable statement is "every leaf closes by UP after at most one group's
  cover split", which held on all 7 UNSAT sources here and all 221 in V20.
  It is measured, not proved.
* **UNSAT sources are almost fully UP-refuted** (96.9–100 % of leaves),
  and SAT sources reach 84–99 %. Leaf share alone does not separate the
  two truths.
* **Next.** To keep g ≥ 12 within the deadline:
  * merge orientation leaves whose refutation does not depend on some
    group's orientation (prune the tree);
  * or check only the leaf set and let the merges be implied.
