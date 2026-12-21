# AJ5: complement audit with PYTHONHASHSEED fixed

Written by Opus (Claude Opus 5.5) for todo.md task AJ5. Module `experiments/claude_aj5_hashseed_audit.py`, frozen at `b84b60bc4` before the run. Results:

- `experiments/results/aj5-hashseed-audit/run.jsonl`: 624 raw rows;
- `run.json`: the frozen summary, superseded as explained below;
- `summary.json`: the corrected summary.

## Protocol

- **Panel:** X253's 208 sources. The scratch copies had been deleted, so they were regenerated with the tracked generator (`claude_x253_heldout13.generate`) before the run. All 208 match their recorded SHA-256, and the module checks every digest again before use.
- **Arms:** v7k23r2 (AI5) and v7k23, one `AE6.call` each with a 10 s clock, arm order alternating by source and round. Every worker inherits `PYTHONHASHSEED=0`.
- **Rounds:** three, with all calls strictly serial. Certified results are replayed by v11.

## Result

| | v7k23r2 | v7k23 |
|---|---:|---:|
| Decided in round 0 / 1 / 2 | 183 / 183 / 183 | 182 / 182 / 182 |
| Sources whose decision differs between rounds | **0** | **0** |
| Sources whose route differs between rounds | **0** | **0** |
| Decided by this arm only (every round) | random3__200_12, random3__200_2 | shaped_hall__sat_345_2_2 |
| Wrong | 0 | 0 |

**The transcript route repeated across the three observed rounds.** AI5 found mod5_onehot__98_3 decided in some runs and not in others, under both arms. Here it is decided in all three rounds by both arms, via transcript_onehot5 at 3.72–3.77 s. All 10 mod5_onehot sources give the same result in every round.

**Answer: yes.** With the hash seed fixed, v7k23r2 vs v7k23 gives the same per-source decisions, and the same routes, in all three runs. The paired difference is stable: +2 sources for v7k23r2 (random3 UNSAT) and +1 for v7k23 (shaped_hall SAT).

The [midnight review](2026-12-22-midnight-review.md) corrected the two exclusive random3 labels from SAT to UNSAT. Both have a negative answer and a successful refutation check in all three rounds. The union by receipt is 184 of 208. The log lacks checker CPU, and one successful worker took 10.002 seconds. These are counts by reported status.

## Limits and the correction

- **Load.** The host was not quiet: median load 4.8, range 4.3–11.6, 14 of 1,248 calls started above 8, and none below 4. The determinism holds under that load, but timing-marginal sources may still behave differently on a quieter host.
- **Correction after the run.** The frozen summary required the answer to equal the recorded truth. X253's 50 random3 sources have truth **None** (unknown), so the frozen summary listed 234 random3 calls as "wrong" and none of them as decided. Those certified answers carry checked models or certificates, so they are not wrong. `summary.json` recomputes from the unchanged raw log and counts a replay-checked model (SAT) or certificate (UNSAT) as decided when the truth is unknown. Stability is unaffected either way: under both rules, 0 sources differ between rounds.

## Reproduce

```sh
python3 -m experiments.claude_aj5_hashseed_audit SCRATCH WORK   # scratchpad venv2's Python; ~1.5 h; needs SCRATCH/x253/src (regenerable)
```
