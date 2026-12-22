# G22-07: F21-02 counts six kinds of process failure as checker rejections, misreads one real rejection as a crash, accepts a silent exit 0, and lets a failed launch escape. A strict exit convention separates all 24 cases

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task G22-07.

- **Module:** `experiments/claude_g22_07_diagnostic_boundaries.py`, frozen at `b31e6bded` before the recorded run.
- **Results:** `experiments/results/g22-07-diagnostic-boundaries/run.json`, which records per fixture the intended class, F21-02's outcome, the strict outcome, and the raw exit and last lines.
- **F21-02's `check_once` is imported unchanged.** All children are inert: `python -c` snippets, a missing script or executable, or tiny temporary inputs to the real checkers.

## Supported exit conventions

These were read from the checkers' source.

| Checker | accept | semantic rejection |
|---|---|---|
| v11 (`verify_certificate_v11.py`) | stdout `ACCEPT`, exit 0 | stdout `REJECT: <why>`, exit 1 |
| verify_model (F21-02's `-c` wrapper) | stdout `None`, exit 0 | stdout `<why>` (non-empty, not `None`), exit 1 |

Python itself behaves as follows:
- an uncaught exception prints a traceback on stderr and exits 1;
- `sys.exit("msg")` prints msg on stderr and exits 1;
- an invalid invocation (missing script, bad option) prints a message on stderr and exits 2;
- a signal gives a negative status.

**The strict classifier** (`strict()` in the module) applies these rules:

| Class | Condition |
|---|---|
| accepted | exit 0 **and** the checker's acceptance line on stdout |
| semantic rejection | exit 1 **and** a verdict line on stdout **and** no traceback *header* (a line starting `Traceback (most recent call last):`) on stderr |
| checker crash | a traceback header on stderr |
| invalid invocation | exit 2 with empty stdout, or the launch itself failed (OSError) |
| signal, timeout | as in F21-02 |
| process failure | everything else, e.g. exit 0 or 1 without a verdict line, other exit codes, stderr-only messages |

**A process failure is never counted as a rejection.**

## Result (24 inert cases, one launch each)

| Case | Intended | F21-02 | strict |
|---|---|---|---|
| accept v11-style / model-style | accepted | accepted | accepted |
| **exit 0 without output** | process failure | **accepted** | process failure |
| **exit 1 without output** | process failure | **checker rejection** | process failure |
| rejection v11-style / model-style | semantic rejection | checker rejection | semantic rejection |
| rejection naming "Traceback" on stdout | semantic rejection | checker rejection | semantic rejection |
| **rejection with the word "Traceback" on stderr** | semantic rejection | **checker crash** | semantic rejection |
| exception; exception after a REJECT line | checker crash | checker crash | checker crash |
| **`sys.exit("fatal …")`** | process failure | **checker rejection** | process failure |
| **stderr message, exit 1** | process failure | **checker rejection** | process failure |
| **`os._exit(3)`** | process failure | **checker rejection** | process failure |
| **missing script (exit 2)** | invalid invocation | **checker rejection** | invalid invocation |
| **bad interpreter option (exit 2)** | invalid invocation | **checker rejection** | invalid invocation |
| **missing executable** | invalid invocation | **FileNotFoundError escapes `check_once`** | invalid invocation |
| SIGABRT / SIGSEGV / SIGTERM | signal | signal | signal |
| sleep past a 0.5 s deadline | timeout | timeout | timeout |
| real verify_model: valid model | accepted | accepted | accepted |
| real verify_model: falsified clause / wrong cnf hash | semantic rejection | checker rejection | semantic rejection |
| real v11: a JSON file that is not a certificate | (observed) | checker crash | checker crash (v11 raises) |

**Strict matches the intended class in 24 / 24 cases.** F21-02's failures fall into four groups:

- **Process failures counted as rejections (6):**
  - a silent exit 1;
  - `sys.exit(msg)`;
  - a stderr-only message;
  - an unconventional exit code;
  - the two invalid invocations.

  F21-02's rule is "exit ≠ 0 and no Traceback": anything that is not a crash becomes a rejection.
- **A real rejection counted as a crash (1):** F21-02 searches stderr for the bare word "Traceback", not for a traceback header.
- **A silent exit 0 counted as accepted (1):** F21-02 does not require the acceptance line.
- **A failed launch (1):** the `OSError` from `Popen` propagates instead of being classified.

## Does this change an earlier result?

No, on the evidence available:

- **E21-04:** all 229 recorded mutant rejections carry a verdict line:
  - 103 v11 `REJECT: …`;
  - 126 model reasons;
  - none with a traceback.

  All 229 intact witnesses printed their acceptance line (`ACCEPT` / `None`). They meet the strict convention.
- **F21-02's own 90 D20 positives** are all accepted, and replays of tracked bundles always launch the repository's own verifiers.

The mislabels above would matter only for a checker that fails as a *process*. Under F21-02, such a failure would have been reported as a semantic rejection.

## Reproduce

```sh
python3 -m experiments.claude_g22_07_diagnostic_boundaries   # repository only, ~10 s
```
