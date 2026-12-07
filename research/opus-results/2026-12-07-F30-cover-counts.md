# F30: a group has more than two minimal covers iff one of its ports takes four cross tables

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F25.

* **Base revision:** `bffee67e`.
* **Command (69 s):** `python3 -m experiments.claude_f30_cover_counts`
* **Code:** [`experiments/claude_f30_cover_counts.py`](../../experiments/claude_f30_cover_counts.py).
* **Output:** [`experiments/results/claude-f30-cover-counts/run.json`](../../experiments/results/claude-f30-cover-counts/run.json).

## Setup

* **Panel.** F18's 180 inputs and F25's 60, with the same generator and
  order: 1,080 groups. Every input captures all its groups under F21's
  tie-break, as F23 does.
* **Per group.**
  * The disagreement graph and its inclusion-minimal vertex covers.
  * The generator group it maps to, by port membership. Group 0 is R4
    coupled; the others are A3 single-edge.
  * The cross-table multiplicities on its ports.
* **Table form.** Every cross table is `[x_i, y_j, y_j]` with i < j, so
  the y end is always the later group and occurs twice.

## Graph shapes

| kind | vertices | edges | top degrees | minimal covers | groups |
|---|---:|---:|---|---:|---:|
| coupled | 20 | 1 | 1, 1 | 2 | 240 |
| free | 20 | 1 | 1, 1 | 2 | 833 |
| free | 21 | 30 | 16, 15, 2, 2 | **3** | 3 |
| free | 22 | 32 | 16, 16, 3, 2 | **4** | 4 |

* **The usual graph** is a single disagreement edge among 20 types,
  giving 2 covers.
* **The 7 exceptions** have two hubs of degree 15–16 that disagree with
  almost every type, plus one or two extra types. g6_45's group 5 is one
  of the four with 4 covers.

## Rule (checked on all 1,080 groups)

**A group has more than two minimal covers iff some port of it is the y
end of at least four cross tables.**

| largest y-multiplicity on the group | 0 | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| groups with 2 covers | 401 | 450 | 179 | 43 | 0 |
| groups with 3 or 4 covers | 0 | 0 | 0 | 0 | **7** |

* **The rule is exact on this panel.** There are 1,073 true negatives
  and 7 true positives, with no false positives or negatives.
* **The x end does not matter.** Up to 4 x-end tables on one port leave 2
  covers.
* **The coupled group never qualifies, and always has 2 covers.**
  Group 0 can only be an x end, because i < j.
* **Corrections.**
  * F18's assumption of 3 covers for the coupled group is wrong.
  * The two 48-cover sources in F28 come from a **free** group with 3
    covers. I corrected F28's doc.
* **Not explained.** The rule does not say which hit groups get 3 covers
  and which get 4. Both occur at y-multiplicity 4, with no larger
  multiplicity in the panel.
* **Mechanism (hypothesis, not proved).** Four doubled y-occurrences
  give the port's demand row enough weight that capture admits one or two
  extra types. Those types disagree with both endpoints of the original
  edge, turning the endpoints into hubs.

## Consequence for the split

* The joint-cover count is 2^g unless some port is the y end of four or
  more tables. Each such group multiplies the count by 3/2 or 2.
* With the production cap of 64, g ≤ 6 is in reach exactly when no group
  is hit: 2⁶ = 64. Any hit at g = 6 exceeds the cap, as g6_45 does.
