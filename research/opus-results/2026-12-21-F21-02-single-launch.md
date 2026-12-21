# F21-02: replay diagnostics from a single launch

Written by Opus (Claude Opus 5.5) for todo.md task F21-02. Base `98e5dd04c`. Module `experiments/claude_f21_02_single_launch.py`; results in `experiments/results/f21-02-single-launch/run.json`. E21-03's module is not edited.

## The change

On a failing check, E21-03 launched the checker a **second** time (`_stderr`) just to read its stderr. `check_once` instead launches exactly once. It captures stdout and stderr in temporary files, so no pipe reader can reap the child, and reaps it with `os.wait4` under one deadline. It then classifies that same launch:

| Outcome | Condition |
|---|---|
| accepted | exit 0 |
| checker rejection | non-zero exit, no traceback, not signalled |
| checker crash | non-zero exit with a Python traceback in stderr |
| signal | terminated by a signal the wrapper did not send |
| timeout | killed by the wrapper at the deadline |

E21-03's pre-launch handling is reused unchanged: an absent object or sidecar gives `missing file`, a failed digest gives `digest failure`, and in both cases nothing is launched. Every launch in the process passes through a counting wrapper around `subprocess.Popen`.

## Tests

| Case | Outcome | Launches |
|---|---|---:|
| Fixture success | accepted (`ACCEPT`) | 1 |
| Fixture rejection (exit 1, prints `REJECT`) | checker rejection | 1 |
| Fixture exception (`RuntimeError`) | checker crash (`RuntimeError: fixture exception`) | 1 |
| Fixture signal (`SIGABRT` to itself) | signal (6) | 1 |
| Fixture timeout (sleep loop, 0.5 s deadline) | timeout | 1 |
| D21-02 positives: 90 units, 32 distinct checks (real v11 / `verify_model`) | 90 accepted | **32** (one per check) |
| E21-03's missing-sidecar control (R19-01 rup removed) | missing file | **0** |

There is no retry anywhere: the launch count equals the number of checks in every case, and the missing-file path still launches nothing.

## Reproduce

```sh
python3 -m experiments.claude_f21_02_single_launch   # asserts every case
```
