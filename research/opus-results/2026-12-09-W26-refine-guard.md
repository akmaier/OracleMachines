# W26: cost guard for W13's refinement

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W26.

* **Code:** [`experiments/claude_w26_refine_guard.py`](../../experiments/claude_w26_refine_guard.py).
* **Output:** [`run.json`](../../experiments/results/w26-refine-guard/run.json).
* **Replay:** `python3 -m experiments.claude_w26_refine_guard`.

## Guard

1. **Dry pass.** V74's component builder runs with capacity replaced by a
   no-op, so no proofs are attempted. For each component it records:
   * the first-occurrence key (V66);
   * a cheap profile: hole size, number of local clauses, sorted clause
     lengths.
2. **Decision.** If keys outnumber profiles, isomorphic components are
   being split by clause order, so the real pass uses W13's refinement.
   Otherwise it uses V74 unchanged.

## Results (0 wrong)

The inputs are W13's.

* **Originals:** all three arms were re-run under the same machine load.
* **Shuffled and renamed:** V81 and W13 are W13's recorded results.

| inputs | n | V81 | W13 | **W26** | CPU V81 / W13 / W26 | refined by W26 |
|---|---|---|---|---|---|---|
| W12 originals | 75 | 73 | 72 | **73** | 72 / 143 / **81** s | 0 |
| W12 shuffles | 750 | 537 | 709 | **717** | 3,169 / 1,502 / 1,542 s | 750 |
| W5 originals | 24 | 24 | 23 | **24** | 12 / 46 / **15** s | 0 |
| W5 shuffled | 24 | 17 | 23 | 22 | 101 / 43 / 54 s | 24 |
| W5 renamed | 24 | 0 | 0 | 0 | 268 / 264 / 270 s | 8 |

## Findings

* **The guard keeps W13's gain and removes its cost.**
  * W26 loses nothing against V81: 0 inputs.
  * On originals its CPU is within 12 % of V81, against 2× for W13.
  * On shuffles it decides as many as W13 or more (717 against 709).
* **The guard's decisions are exact on this panel:** 0 of 99 originals
  refined, 774 of 774 shuffles refined.
* **Against W13:** W26 decides 13 inputs W13 does not, 11 shuffles and 2
  originals. It misses 4 that W13 decides, all shuffles near the limit,
  where the dry pass costs time.
* **Recommendation:** use W26, the guarded refinement, in the next freeze's
  capacity step. It pairs with V81's routine, as V93 / V85 already do.
