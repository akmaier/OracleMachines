# F48: reusing replay's scan as well makes the split 2.77× faster

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F47.

* **Base revision:** `ee6cdfb4`. The fix to the scan injection is in `45c6a134`.
* **Command (642 s wall):** `python3 -m experiments.claude_f48_replay_reuse`
* **Code:** [`experiments/claude_f48_replay_reuse.py`](../../experiments/claude_f48_replay_reuse.py).
* **Output:** [`experiments/results/claude-f48-replay-reuse/run.json`](../../experiments/results/claude-f48-replay-reuse/run.json).

## Change

`replay` scans the whole CNF into demands, masks and table rows. The scan
is the loop from `demands = defaultdict(list)` to the "Absent private bit
or selector link" check. It reads only the CNF, the certificate's blocks
and the group ids. Those are identical across the joint covers of one
split. It never reads rectangles, templates, completions, repairs or
exclusions.

* **How the cached replay is built.** It is the router's own `replay`
  source, taken verbatim with only that loop replaced. The replacement is a
  memoized call keyed by (CNF object, blocks, group ids). All other names
  resolve in the router's namespace at call time, so the repair patch still
  applies. The router file is not modified.
* **Errors.** A `ValueError` raised by the scan is cached and raised again
  on reuse, so the checker rejects exactly what it rejected before.
* **Copying.** Demands are copied on every reuse; masks and tables are
  only read downstream.

## Results (F29's 12 g = 6 split refutations, 768 joint covers)

| | baseline | F47 (discover scan) | F47 + F48 (and replay scan) |
|---|---:|---:|---:|
| group-step CPU | 78.32 s | 52.94 s | **28.27 s** |
| speedup | 1 | 1.48× | **2.77×** |
| CPU per kernel | 0.102 s | 0.069 s | **0.037 s** |

* **Kernel hashes are identical** to the unmodified router on all 768
  kernels (12 / 12 inputs).
* **Verdicts are identical** in all three arms (12 / 12 refuted).
* **Replay's scan is reused 63 times per input,** once for each joint
  cover after the first.
* **Projected g = 7 cost: 5.32 s.** F46's slowest refutation took 14.74 s;
  scaled by the measured ratio, it gives 5.32 s. This is well under the
  9.5 s usable budget. g = 8 (256 covers, about 9.5 s) would sit at the
  edge.

## Next

F50 puts both reuses and a split cap of 128 into F43's dispatcher. It
checks that the g = 7 inputs are decided within 10 s, and that nothing is
lost on the 1,049 union inputs.
