# F86: clean-checkout reproduction of the twelfth union

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F82.

* **Base revision of the clone:** `939bc932`.
* **Path list:** [`2026-12-08-F86-reviewer-paths.txt`](2026-12-08-F86-reviewer-paths.txt)
  (218 tracked files, 30.6 MB).
* **Tracer:** [`experiments/claude_f86_trace_opens.py`](../../experiments/claude_f86_trace_opens.py).

## What happened

1. **A full fresh clone was not feasible on this machine.**
   * The repository needs about 37 GB: 7 GB of `.git` and 32.4 GB of
     tracked results (F88).
   * The clone filled the disk to 99 % (16 GB free), so I stopped it and
     deleted the partial copy. It was in my scratch directory only; nothing
     in the repository was touched. Free space went back to 64 GB.
2. **Tracing what the replays actually use.** I ran both replay commands
   in the working checkout under a Python audit hook that records every
   repository file opened (`F82` and `F75`), then mapped `.pyc` back to
   `.py`.
   * Both runs reproduced their results while traced: 227 / 227, and F75's
     counts.
   * Together they use **218 tracked files (30.6 MB)**: 177 Python
     sources and 41 result files.
3. **Clean reproduction in a sparse clone of `origin`** with a fresh venv
   that has no system site-packages.

## Reviewer setup (tested)

```sh
git clone --filter=blob:none --no-checkout <origin-url> repo
cd repo
git sparse-checkout init --no-cone
git sparse-checkout set --no-cone --stdin < research/opus-results/2026-12-08-F86-reviewer-paths.txt
#   (the path list must first be fetched, for example with
#    `git show origin/main:research/opus-results/2026-12-08-F86-reviewer-paths.txt > paths.txt`)
git checkout main
python3 -m venv venv
venv/bin/python -m pip install networkx z3-solver
venv/bin/python -m experiments.claude_f82_certificate_replay     # about 27 min
venv/bin/python -m experiments.claude_f75_union                  # about 25 min
```

* **Size of the clone:** 51 MB (21 MB of `.git`), 218 files.
* **Python:** 3.15.1.
* **Dependencies:** networkx 3.7 and z3-solver 5.5.0. The working
  machine's system z3 is 5.3.1; the version difference changed nothing.
  * The repository has no requirements file. These two packages are the
    only third-party imports on these paths. z3 enters through
    `claude_selector_conflicts`.

## Results in the clean clone

| command | result | wall / CPU |
|---|---|---|
| `claude_f82_certificate_replay` | **227 / 227 accepted, missing []**; per step identical to F82 | 1,614 s / 1,608 s |
| `claude_f75_union` | **summary identical to F75; all 1,169 rows identical in decided / step / status**; max decided 6.63 s | 1,487 s / 1,481 s |

The load average was 5.4–6.3 (other jobs).

**Side effect to know about:** F82's command rewrites its own
`experiments/results/claude-f82-certificate-replay/run.json`, which
includes CPU times. A reviewer will see it as modified.

## Reading

* The twelfth union and its certificates reproduce from a clean environment
  with two pip packages and a 51 MB sparse checkout.
* **Suggestion for the main agent:** add a `requirements.txt` (networkx,
  z3-solver) and point reviewers to this path list. F88 covers the
  repository-size question.
