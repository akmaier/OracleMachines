# X255 (mixed, not adopted as is): shape-first with its canonical ordering gains 3 stable wphp points (grid + panels) but loses 2 stable W6 bubble sources, where no ordering applies and construct is faster. X249's negative came from its patch, not from missing preparation

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task X255.

## Arm

**Module:** `experiments/claude_x255_canon_shape_first.py`, frozen at `d0cc5076b` before any run. The harness slice was fixed at `7c11ba504`, before the measured runs.

### Why X249's shape-first lacked `+canon`

X249 wrapped `X125.inv_key` and tested the caller's frame name (`artificial_split`). The chain then calls `X191.install()`, which puts a relabelling memo **on top** of that wrapper, and this happens more than once in the chain. So the caller X249 saw was always the memo, never `artificial_split`. Two consequences:
- the split test received hole-unique keys too, returned False, and **no route ordered the holes**: the log shows `shape_first` and `tree`, never `+canon`;
- a memo above the wrapper could also cache those keys.

X249's reading that "tree+canon prepares the holes" does not hold. The ordering was simply switched off.

### v7k22c = v7k22g (X248) with the same widened step-2b test, installed safely

- After **every** `X191.install`, `inv_key` is re-placed outermost, so every memo below it stores real invariants only.
- It returns a hole-unique key for commander / bubble-sized holes (X213.hole_size, k = 2–8), **except while `artificial_split` runs**. A shared flag set by a wrapper of `artificial_split` makes that exception.
- v7j's shape slice (8 s) therefore runs first. Inside it, `shape()` applies `X87.order_hole` + `X122.walk` exactly as shape+canon does in v7k22g.
- Spot check, commander k = 2, n = 32: `shape_first+canon` certifies in 1.02 s, against 1.26 s for v7k22g (tree+canon → construct → shape+canon).

## Runs

The arms ran paired against v7k22g, the comparator X249 used. The harnesses were X249's / X248's pairing (one run, then two more for changed verdicts) and X238's W6 harness. Before the runs:
- the venv was repaired (the scratch wipe at midnight removed networkx, and a first grid run errored in both arms and was discarded);
- every source was regenerated where needed and digest-checked against its record:
  - X246 grid: 90 / 90;
  - panels' wphp: 180 / 180;
  - W6: 3,500 / 3,500.

| Set | v7k22c | v7k22g | stable gains / losses | wrong / replay failures |
|---|---:|---:|---|---|
| X246 grid, run 1 (`grid-run1/`) | **54** | 52 | 1 / 0 (+1 unstable) | 0 / 0 |
| X246 grid, run 2 (in `panels.json`) | **54** | 52 | 1 / 0 (+1 unstable) | 0 / 0 |
| panels' wphp (X195–X243, 180) | **126** | 124 | **2 / 0** | 0 / 0 |
| **W6 (3,500)** | 3,470 | **3,472** | **0 / 2** | 0 / 0 |

### Grid

**Stable gain:** bubble k = 3, n = 48, which v7k22c certifies in 9.1–9.5 s while v7k22g times out every time.

**Unstable:** bubble k = 2, n = 80, which v7k22c certifies at 7.7–8.0 s. v7k22g sits on its 10 s edge: one replay certified at 10.02 s, one timed out.

**Speed:** every commander / bubble point both arms certify is 13–26 % faster in v7k22c. Examples:

| Point | v7k22c | v7k22g |
|---|---:|---:|
| commander k = 2, n = 96 | 6.88 s | 9.29 s |
| bubble k = 2, n = 64 | 5.38 s | 6.88 s |

### Panels

The two stable gains are both `shape_first+canon`:
- x195 `wphp__bubble_2_80`: 7.8–7.9 s, against v7k22g timing out;
- x239 `wphp__commander_4_36`: 9.1–9.2 s, against v7k22g timing out.

### W6

The two stable losses are W6's **untransformed** bubble wphp:

| Source | v7k22c | v7k22g (construct) |
|---|---|---|
| 02798 `wphp_bubble_3_64` | timeout ×3 | 8.86 s |
| 02804 `wphp_bubble_4_32` | timeout ×3 | 3.98 s |

Nothing else changed.

**Over 9.5 s:** only x211 `wphp__totalizer_3_88`, in both arms (9.73 / 9.71 s).

**Not comparable to X248:** the v7k22g count here (3,472) differs from X248's run of the same code (3,474). That is a different run on a loaded host. Only the paired difference within this run is used.

## Why W6 loses: shape-first fires where no ordering applies

Stage logs on 02798, one run each:

| Arm | Stages | Total |
|---|---|---|
| v7k22c | `shape_first` (no `+canon`): 7.61 s | certified at **9.99 s** (on the edge; the W6 runs timed out) |
| v7k22g | tree declines (1.79 s) → `construct` certifies (4.09 s) | 7.76 s |

On 02804, v7k22c's shape slice did not finish in the clock at all, while v7k22g's construct certified in 1.5 s.

**The cause:** W6's bubble sources are not renamed. Their holes have a single canonical class, so `artificial_split` is False and no ordering is applied. The widened test still sends them to the shape slice first because of hole *size* alone. Unordered, that slice is slow, and it displaces construct, the route that certifies these inputs.

## Reading

**Not adopted as is:** +3 stable wphp gains on grid / panels, −2 stable on W6.

**The data point to a narrower gate:** widen the step-2b test only when `artificial_split` holds, i.e. only when shape-first will run *with* the ordering. That keeps every gain here, which are all `shape_first+canon` on renamed inputs. On W6's unrenamed bubble sources it falls back to v7k22g's order. This is a different arm and is not measured here. It is added to the queue as X259.

**On the earlier diagnosis:** X249's correction to X246 ("the tree / construct time before shape+canon is not waste") needs revising. The time before shape+canon is waste on renamed commander / bubble inputs, because shape+canon with the ordering applied up front is faster.

## Files

- **Code:** `experiments/claude_x255_canon_shape_first.py`.
- **Results** (`experiments/results/x255-canon-shape-first/`):

  | File | sha256 |
  |---|---|
  | `grid-run1/panels.jsonl` | `1a1270e9…` |
  | `grid-run1/panels.json` | `a7efc0ae…` |
  | `panels.jsonl` (grid run 2 + panels) | `1fd59a76…` |
  | `panels.json` | `c92bbdfd…` |
  | `w6/run.jsonl` | `5196ff15…` |
  | `w6/run.json` | `1b85ffd1…` |
  | `w6/replay.jsonl` | `41b805a5…` |

**Label mapping in `w6/run.json`** (reused harness): `v7k18a` = v7k22c, `v7k17` = v7k22g.

## Reproduce

```sh
python3 -m experiments.claude_x255_canon_shape_first grid X246WORK                       # regenerate + digest-check the 90 grid sources
python3 -m experiments.claude_x255_canon_shape_first pair WORK X246WORK x195-heldout2=DIR ... x243-heldout11/j1=DIR   # panels regenerated with each claude_x2NN_heldoutK.generate
python3 -m experiments.claude_x255_canon_shape_first w6 W6DIR WORK
```
