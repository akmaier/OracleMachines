# V94: orient only non-canonical inputs

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V94.

* **Code:** [`experiments/claude_v94_canonical_orientation.py`](../../experiments/claude_v94_canonical_orientation.py)
  and [`experiments/claude_v77_orientation.py`](../../experiments/claude_v77_orientation.py).
* **Output:** [`run.json`](../../experiments/results/claude-v94-canonical-orientation/run.json) (part 2)
  and [`run_part1.json`](../../experiments/results/claude-v94-canonical-orientation/run_part1.json) (part 1).
* **Replay:** `python3 -m experiments.claude_v94_canonical_orientation`.

## Question

V77's structural orientation recovered 44 of the decisions lost under
signed renaming, but cost 34 on unrenamed inputs. V94 orients an input only
if it is not already **canonical**, and otherwise sends it straight to
V67's dispatch.

## Two versions of the canonical test

* **Part 1:** an input is canonical iff every pigeon candidate is
  all-positive.
  * This judged most originals non-canonical. Sinz's first-column binary
    clauses (−x ∨ s) also qualify as candidates.
  * The same defect explains part of V77's Sinz failures.
* **Part 2:** two changes to V77's candidate step.
  * Candidates are processed longest first, and a candidate that
    contradicts an orientation already set is skipped. Without this, the
    ALO clauses of a Sinz encoding conflict with its register clauses.
  * An input is canonical iff that step flips nothing.

## Results (0 wrong)

There are 246 V62 / V72 inputs, original and signed-renamed. The four arms
are V67 and V94, each on originals and on renamed copies.

| panel | V67 orig | V94 orig | V67 renamed | V94 renamed |
|---|---|---|---|---|
| V62 (118), part 1 | 87 | 82 | 49 | **74** |
| V62 (118), part 2 | 86 | 84 | 48 | **74** |
| V72 (128), part 1 | 82 | 70 | 38 | 48 |
| V72 (128), part 2 | 82 | 70 | 38 | 47 |
| **total (492), part 2** | 254 | **275** | | |

The canonical test judges 199 of 246 originals canonical in part 2, up
from 94 in part 1. It judges 64 renamed inputs canonical, too: order and
adder encodings, where no pigeon candidate is found in either
presentation.

## Findings

* **Renamed copies: +35 decided** (26 on V62, 9 on V72):
  * totalizer, 12;
  * bubble, 7;
  * Sinz, 6;
  * subset, 4;
  * SAT siblings, 8.
* **Originals: −14 net.** 15 are lost and 1 is gained (`wphp_sinz_sat_3_32`).
  Every loss is an original judged *non-canonical* and then oriented into a
  timeout. V67 decides them in 0.2–3.4 s.
  * `wphp_commander`, 9 UNSAT losses, plus the SAT sibling
    `wphp_commander_sat_3_32`;
  * `sched_sinz` (2), `sched_commander` (2) and `sched_subset` (1).
  * The commander encoding's group clauses, and the scheduling families'
    job clauses mixed with auxiliaries, still produce candidates whose
    orientation disagrees with the presentation.
* **Net: +21 over V67** (275 against 254 of 492). Part 2 equals part 1
  overall; it fixes the Sinz detection but not commander or scheduling.

## Consequence

* Canonical orientation is a net gain under renaming. It is not neutral
  on originals.
* A cheap guard would remove the 14 losses: run V67's dispatch with a short
  slice **before** orienting a non-canonical input. This is V93's slice
  idea applied to orientation.
* W10 tests the orientation on held-out sizes and encodings. It should use
  this guarded form.
