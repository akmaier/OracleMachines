# X44: one clock with a recognize-and-construct step (frozen; net negative)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X44.

## Policy (frozen before the run)

* **Manifest:** `experiments/results/x44-construct-policy/manifest.json` holds the file hashes. Base commit `19c6b4e7`, frozen at `0c45a517`.
* **Clock:** one cold process per source, RLIMIT_CPU = 10 s for everything.
* **Steps:**
  1. **construct** (3.0 s slice). X46's recovery runs with X41's six families: Sinz, totalizer, adder, bubble, commander and order. It recognizes weak-PHP structure and the family by sign-free key multisets, recovers the flips and confirms by multiset equality. It then emits oracle-cert-4 with signed refs (X43), checked by `verify_certificate_v4.py` on the source bytes.
  2. **Otherwise X1's w6order** runs in the same process on the same clock: w8 at 1.5 s, then v67 at 4.5 s, then CDCL.
* **Inputs:** W6's 3,500, in X1's full-panel order, with 3 jobs.
* **Command:** `python3 -m experiments.claude_x44_construct_policy run W6DIR 3`

## Result

| | X1 w6order | **X44 construct → w6order** |
|---|---|---|
| certified | 3,415 | **3,369** |
| of which by construct | — | 77 (max 4.2 s total, including the v4 check) |
| gained vs w6order | — | 21 (all wphp_*: Sinz, order, totalizer, bubble, commander, adder; previously open) |
| lost vs w6order | — | **67** |
| wrong / errors | 0 | 0 / 0 |

* **Net −46.** The construct step certifies 77 weak-PHP sources (21 of them new), but costs more than it gains under one clock.
* **44 losses come from the construct slice.**
  * On 108 sources the recognizer ran its full 3 s without deciding. Only 16 of them are PHP-named; the rest are large non-PHP CNFs (`clean`, `g4` … `g10`, `f2_g*`).
  * Their sign-free key multisets and the generator candidates are expensive to build at that size.
  * Those 3 s were then missing for v67 / CDCL, which X1 had needed at 5–9 s.
  * The median decline is 0.016 s and the 90th percentile 0.08 s, so the cost is concentrated in those 108 sources.
* **23 losses had the construct step decline cheaply.** They are X1 successes at 2–10 s, mostly in `v67_sample` and `late_cdcl`, and are consistent with W74's load band (1.4× CPU inflation, edge decisions flipping). They are not a policy effect; a paired rerun would settle them (W74 / X33 rule).
* **Still open after both:** 64 sources.

## Consequence

* **Recognition by regeneration is decisive on weak PHP but must not be first and unbounded.** Two frozen fixes are candidates for a follow-up (X47):
  * (a) a structural pre-filter of linear cost: the at-least-one family covers all pigeon literals, and all non-pigeon clauses fall into ≤ m/2 components of equal sign-free shape. Decline otherwise, before any regeneration.
  * (b) place construct **after** w8 with a 1.0 s slice. X41's renamed sources all recover in ≤ 3.6 s, and unrenamed ones are cheaper.
* The union of X1 w6order and X44's construct gains is 3,436 / 3,500. That is the reachable target if the slice cost is removed.

## Files

* Code: `experiments/claude_x44_construct_policy.py`
* Manifest: `experiments/results/x44-construct-policy/manifest.json`
* Results: `experiments/results/x44-construct-policy/run.jsonl`, `run.json`
