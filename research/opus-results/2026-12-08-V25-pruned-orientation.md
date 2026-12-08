# V25: pruned orientation trees — proofs of tens of lines

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V25.

* **Base revision:** `2732f7d8`.
* **Replay command (~30 min):** `python3 -m experiments.claude_v25_pruned_orientation`
* **Code:** [`experiments/claude_v25_pruned_orientation.py`](../../experiments/claude_v25_pruned_orientation.py).
* **Output:** [`run.json`](../../experiments/results/claude-v25-pruned-orientation/run.json),
  [`attempts.jsonl`](../../experiments/results/claude-v25-pruned-orientation/attempts.jsonl).

## Change

The orientation tree is now built adaptively instead of expanding all
2^g leaves.

* **A node** holds a partial orientation p. If source + O(p) is
  UP-refuted, the node emits its clause L(p) and stops.
* **Otherwise it branches** on the unoriented group whose two children are
  UP-refuted most often. The children are merged with V15's lemmas:
  * L(p) ∨ ¬m for each minus port m of that group;
  * then L(p).
* **Fully oriented, unrefuted nodes** are closed by one group's cover
  split, as in V15.

**Orientation lists.** These now come straight from F17's group recovery
(each group's orientation map), equal to V15's lists on every source
compared. F17's `make_certificate` enumerated all joint covers (4^12 at
g = 12, about 185 s), which this avoids.

## Results

**V23's UNSAT sources (full tree from V23 → pruned):**

| source | lines | check CPU (V18) |
|---|---|---|
| f18_g8_3 | 3,470 → **15** | 0.79 → 0.09 s |
| f18_g8_6 | 3,583 → **15** | 0.75 → 0.14 s |
| f18_g12_3 | 59,344 → **45** | 20.57 → 0.14 s |
| f80_g8_2 | 4,101 → **633** | 0.17 → 0.13 s |
| f80_g12_0 | 65,841 → **5,110** | 7.09 → 0.31 s |
| f80_g12_7 | 65,808 → **33** | 28.06 → 0.19 s |
| f101_g6_4 | 974 → **15** | 0.27 → 0.09 s |

**Checking.** All pruned proofs are accepted by V18's checker, and the
g ≤ 8 ones also by F45's.

**Cold 10 s deadline (V2's harness).** 224 sources were run:
* V20's 218 split refutations, with the route;
* F113's three and V23's three g = 12 sources, proof only.

| | value |
|---|---|
| certified within 10 s | **224 / 224** |
| total CPU (min / median / max) | 0.64 / 1.40 / 6.70 s |
| proof lines (min / median / max) | 15 / 17 / 5,110 |
| median pruned / full lines | 0.038 (about 26× fewer) |
| F113's three unknowns (proof only) | 1.05–1.09 s, 17–44 lines |

## Reading

* **Most orientation leaves are redundant.** A partial orientation of 1–2
  groups already makes UP refute the source in most cases. The typical
  proof has 15–45 lines, against 900–66,000 for the full tree, and g = 12
  is no longer a problem.
* **The exceptions are family 2's 4-cover groups**, which keep hundreds to
  thousands of lines because their leaves need cover splits. Even those
  check in at most 0.31 s.
* **The proof-carrying arm** (route, orientation proof, watched-literal
  check) now fits the cold deadline with a median of 1.4 s, about 3.6 s
  below V20's. Most of what remains is imports, loading and the route.
