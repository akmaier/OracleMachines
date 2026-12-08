# F58: hoisting replay's cover-independent prefix

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F56.

* **Base revision:** `9c68dd71`.
* **Replay command (~13 min wall):** `python3 -m experiments.claude_f58_replay_prefix`
* **Code:** [`experiments/claude_f58_replay_prefix.py`](../../experiments/claude_f58_replay_prefix.py).
* **Output:** [`run.json`](../../experiments/results/claude-f58-replay-prefix/run.json).
* **Load.** The run went alone; the machine's load average was 5–6 from other
  users.
* **Router file:** not modified.

## What is hoisted

A variant of the router's `replay` is built from its own source. Only
these pieces change:

* **Prefix.** The block validation, the group-membership validation and
  F48's CNF scan run once per (CNF identity, block tuples, group ids,
  `bounds`). The results come back without copies.
  * `Layer.demands` is only read (`lift`, plus one assertion in
    `measure_cnf_covered_templates`), so the F48 per-call copy is dropped.
  * The prefix's work counters are replayed.
* **Table checks.** The all-disabled-row and forbidden-singleton checks
  read only the CNF and the blocks. Their outcome is cached with the
  prefix: either the list of active tables or the first error.
  * The error is raised at the same point of `replay` as before, after
    the group loop, so the order of rejections is unchanged.
* **Per kernel, what remains:**
  * the mode and witness checks;
  * the exclusion checks;
  * terms and diagonal through F52's per-group memo;
  * the strong/weak clause build and its normalization.

## Results (F52 memo vs F52 + F58, group step, F42 rule)

| set | inputs | kernels | hashes identical | verdicts identical | F52 CPU | F52 + F58 CPU | speedup | s / kernel | max input |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F46 g = 7 refutations (cap 128) | 11 | 1,408 | 11 / 11 | 11 / 11 | 27.45 s | 18.07 s | **1.52×** | 0.0128 | 1.75 s |
| F55 g = 8 refutations (cap 256) | 12 | 3,072 | 12 / 12 | 12 / 12 | 65.86 s | 43.55 s | **1.51×** | 0.0142 | 3.96 s |

* **Every strong-kernel hash matches the unmodified router** (4,480
  kernels), and every verdict is identical. The prefix is reused on all
  but the first kernel of each input (255 of 256 at g = 8).
* **g = 8 group step:** at most 3.96 s, down from 5.3–5.8 s with F52 alone.
  With about 1.2 s of front steps, a g = 8 refutation should take about
  5–5.5 s inside the dispatcher. That leaves a margin of 4.5 s even at
  F55's loaded-machine inflation.
* **Projected g = 9:** 512 × 0.0142 = **7.3 s** for the group step. Per-kernel
  cost grows slowly with g (0.0128 → 0.0142 from g = 7 to g = 8), so expect
  7.5–8 s; with the front steps that is 8.7–9.5 s. That is at the edge of
  the budget, so g = 9 is not proposed without a further lever.

## Cumulative split cost per kernel (g = 6 / 7 / 8)

| stage | s / kernel |
|---|---:|
| original split (F37) | 0.104 |
| + F47 discover-scan reuse | 0.070 |
| + F48 replay-scan reuse | 0.037 |
| + F52 per-group memo | 0.018–0.021 |
| **+ F58 prefix hoist** | **0.013–0.014** |

That is about 7.5× overall. What remains is the strong/weak clause build,
kernel normalization (F56: about a quarter of the time before F58) and the
selector refutation.

## Next

F59 freezes F55's dispatch with F58's replay as the tenth union, on an
idle machine.
