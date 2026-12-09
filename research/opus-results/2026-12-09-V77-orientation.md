# V77: sign-agnostic certificate search by structural orientation

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V77.

* **Code:** [`experiments/claude_v77_orientation.py`](../../experiments/claude_v77_orientation.py).
* **Output:** [`run.json`](../../experiments/results/claude-v77-orientation/run.json).
* **Replay:** `python3 -m experiments.claude_v77_orientation`, about 4 h.
  It uses V88's renamed panels with the same seeds.

## Method

The orientation is a bijective signed renaming chosen from structure alone.

1. **Pigeon candidates.** These are clauses of length at least 2 in which
   every literal is the only occurrence of its sign. Their literals are
   oriented positive.
2. **Auxiliaries.** They are oriented by votes, in rounds. Each clause with
   exactly one unoriented variable, whose other literals are negative after
   orientation, votes for that variable's sign.
3. **Variants.** **B** leaves pure variables as they are. **C** first
   orients pure variables negative.
4. V67's steps run on the B copy; the capacity step tries B, then C.

Certificates are checked on the copy they were found on, and SAT models are
mapped back to the input's signs. Soundness rests on the checkers.

**Process.** Three orientation rules failed before this one, all
recorded in todo.md:

* majority polarity over all variables, which damages totalizers;
* single-occurrence variables, which flips Sinz's last register;
* votes without handling pure variables.

A 4×7 pilot matrix showed that **B** suits totalizer and bubble encodings,
**C** suits Sinz, and both suit subsets.

## Results (10 CPU s each; 0 wrong)

| group | V67, original | V67, renamed (V88) | **oriented, renamed** | oriented, original |
|---|---|---|---|---|
| v46 mutilated / PHP (34) | 34 | 25 | **29** | 34 |
| v52 Hall panel (26) | 26 | 23 | **26** | 26 |
| v61 capacity, subsets (44) | 36 | 27 | **31** | 31 |
| v62 encoded capacity (118) | 87 | 48 | **74** | 81 |
| v69 timetabling (72) | 72 | 61 | 60 | 60 |
| v72 held-out encodings (128) | 81 | 39 | **47** | 70 |
| **total (422)** | **336** | 223 | **267** | **302** |

**Decisions on the renamed copies, by step:**

| step | decisions |
|---|---|
| capacity | 41 (V88: 1) |
| counting | 17 |
| Hall, colouring | 7 |
| literal counting | 7 |
| CDCL, SAT | 145 |
| CDCL, UNSAT | 50 |

## Findings

* **Orientation recovers 44 of the 113 decisions lost to renaming.** The
  capacity step goes from 1 back to 41 decisions on renamed inputs. The
  V52 Hall panel is fully recovered (26 / 26).
* **It costs 34 decisions on unrenamed inputs.** These are capacity
  instances near the budget: V61 scheduling at a ≥ 200, V62 Sinz at k ≥ 3,
  large V69 / V72 instances. The extra cost is the orientation pass plus a
  second capacity attempt on the C copy, inside 10 s.
* **Still unsolved under renaming:** the V72 order, adder and commander
  encodings (V94), and part of V69, whose mixed noise defeats the vote.
* **Acceptance (renamed = original) is not met:** 267 against 336.

## Next step

Apply the orientation only when the input is not already canonical, that
is, when its pigeon candidates are not already all-positive. That alone
would remove the −34 on originals, because every original panel is
canonical. Orientations for the remaining encodings are V94, which is now
ready.
