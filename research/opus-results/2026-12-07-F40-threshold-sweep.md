# F40: the threshold four is where the hit port's pair takes over the template

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F36.

* **Base revision:** `0452d3cc`.
* **Command (about 1 min):** `python3 -m experiments.claude_f40_threshold_sweep`
* **Code:** [`experiments/claude_f40_threshold_sweep.py`](../../experiments/claude_f40_threshold_sweep.py).
* **Output:** [`experiments/results/claude-f40-threshold-sweep/run.json`](../../experiments/results/claude-f40-threshold-sweep/run.json).

## Sweep

* **Base.** F18's base with g = 2: group 0 is R4 coupled, group 1 is A3
  single-edge.
* **Tables.** For every x (group 0's port) and y (group 1's port) in
  {a0, a1, N, P}, and k = 0…6, add k copies of `[x_0, y_1, y_1]`. One more
  case per y uses four tables with four **different** x ports.
* **Capture.** Under F21's tie-break.

## Result

| y (hit port) | k = 0…3 | k = 4…6 | 4 tables, 4 different x |
|---|---|---|---|
| a0, a1 | 20 types, 1 edge, 2 covers | 21 types, 30 edges, **3 covers** | 3 covers |
| N, P | 20 types, 1 edge, 2 covers | 22 types, 32 edges, **4 covers** | 4 covers |

* **The threshold is k = 4 for all 16 (x, y) pairs.** The x port and
  repeated tables make no difference.
* **Group 0, the x end, stays at 2 covers throughout.**
* **This reproduces F30 and F36 exactly in isolation:** the threshold four,
  the N/P → 4 and a0/a1 → 3 split, and the graph shapes.

## Mechanism: the anchor moves

Capture anchors each group at `preferred_template`, the most frequent
demand/complement pair.

| k | size of the hit port's class | base template pair (anchor at k = 0) | anchor |
|---:|---:|---|---|
| 0 | 1 | 6 + 2 = 8 | base pair |
| 3 | 7 | 8 | base pair |
| 4 | 9 | 8 | **the hit port's class** |
| 5 | 11 | 8 | the hit port's class |

* **How the counts grow.** Each table adds the y port twice, so the hit
  port's class grows by 2 per table: 1 + 2k.
* **When the anchor moves.** It overtakes the base pair's 8 members
  exactly when 1 + 2k > 8, that is, k ≥ 4. There is never a tie, because
  1 + 2k is odd.
* **This is a threshold of capture, not of the generator.** The generator
  only adds copies. The template-frequency choice in the router moves the
  anchor.
* **What the new anchor does to the graph.** With the anchor on the hit
  port's pair, the old template's two types become hubs that disagree with
  almost every type (F30's shape). One or two further types are admitted:
  one for a0/a1 and two for N/P. That gives 3 or 4 minimal covers.

## Consequence

The F30/F36 rule follows from the router's template choice. In this family
it is exact because the base pair always has 8 members. For another base,
the threshold is the smallest k with 1 + 2k above that group's base pair
count. A generalized predictor (F39) should compare class sizes, not use a
fixed four.
