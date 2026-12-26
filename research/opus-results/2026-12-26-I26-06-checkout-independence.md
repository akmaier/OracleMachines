# I26-06 — The reader's dependency list, independent of checkout location

Task (todo.md I26-06): compare H26-03 at the recorded base and a second checkout. Separate variable directory names and commit metadata from invariant outcomes, file digests and Git object references. Detect a changed required data file, absent history and a moved clean checkout. Preserve the existing reader and checks.

**Module and base.** [`experiments/claude_i26_06_checkout_independence.py`](../../experiments/claude_i26_06_checkout_independence.py) (`12641a6e…`), base `67ce32311`. It runs in about 20 s, and two runs gave byte-identical outputs.

**Inputs**, each pinned by sha256, read and never rewritten:

- the H26-03 reader (`13d02bf3…`);
- its controls module (`0bce8196…`), imported unchanged for its audit-hook `trace()` and `norm()`;
- the recorded dependency list `reads.tsv` (`2b3a9328…`): 26 data files, 13 modules, 9 `git cat-file -e` and 8 `git show` revisions;
- `controls.json` (`b684777e…`), whose `head` is the recorded base `ef0b9040a`.

## Three clean checkouts

Each checkout is a shared clone: `git clone --shared --no-checkout`, so objects are borrowed and the source repository is not written. Each is sparse-checked-out to exactly the 39 files in `reads.tsv`, and its `git status` is empty before and after every run.

| Checkout | Directory | Revision |
|---|---|---|
| **base** | `<tmp>/base checkout` | the recorded base `ef0b9040a` |
| **second** | `<tmp>/second/checkout at head` | HEAD of the source checkout at run time |
| **moved** | the base checkout after `mv` to `<tmp>/moved/renamed base` | `ef0b9040a` |

In each checkout, the reader's default invocation (`python3 -B -m experiments.claude_h26_03_reader`) is run directly. When it exits 0, it is run again under H26-03's audit hook. Each run is split into two parts:

| Part | Fields |
|---|---|
| **variable** | checkout directory; HEAD commit; its author date, committer date and subject; whether every working file equals its committed object |
| **invariant** | exit status; output lines, with the checkout directory masked; the sha256 and Git object id of every file on disk; the traced data files, modules and the git revisions the reader asked for |

The Git object id is computed from the file content, as `git hash-object` does, so it is also available without a repository. With history, each id is checked against `git rev-parse HEAD:<path>`.

## Comparison

| Case | Exit | Last line | Invariant differences | Variable fields differing |
|---|:---:|---|---|---|
| **second vs base** | 0 | `OK` | **none** | author date, checkout, committer date, head, subject |
| **moved vs base** | 0 | `OK` | **none** | **checkout only** |
| **changed required data file**: one byte appended to F25-08 `companion.csv` | 2 | `INCOMPLETE: a pinned file is missing or changed …` | `companion.csv` sha256 and object id; exit; output; trace not taken | working files no longer equal HEAD |
| **absent history**: `GIT_DIR` set to an empty directory | 2 | `INCOMPLETE: the companion check did not run` | exit; output (`companion … UNAVAILABLE: it compares the eight logs with their D25-02 history revisions (git show) …`); trace not taken | head and metadata unavailable |
| changed receipts file: midnight `replay.json`, receipt 0 result `rejected` | 2 | `INCOMPLETE: a pinned file is missing or changed …` | `replay.json` sha256 and object id; exit; output | working files no longer equal HEAD |

**What the three clean checkouts agree on:**

- the exit status (0) and all seven output lines, from `companion directory: …` to `OK`;
- the sha256 of all 39 files, which also equal `reads.tsv`;
- the Git object id of each file;
- the traced set: data files plus modules equal the 39 listed;
- the 17 git revisions the reader asked for, which equal `reads.tsv`.

The reader's default output names only repository-relative directories, so nothing in the output depends on where the checkout sits. **A moved checkout differs only in its directory name.** The second checkout differs from the base only in its commit and commit metadata.

**What changes are detected:**

- **Changed data file.** It shows up as a digest and object difference on exactly that file. The reader reports it as a pin mismatch (exit 2), with the file named.
- **Changed receipts file.** It is caught the same way. The midnight `replay.json` is itself a pinned reviewed original, so the reader stops at the pin check (exit 2) rather than reporting a content failure.
- **Absent history.** The files are unchanged, and the reader reports the companion check unavailable (exit 2).

After each detection the file is restored with `git checkout`, and the second checkout is rerun to confirm it is back to its original state.

## Outputs

In `experiments/results/i26-06-checkout-independence/`:

| File | sha256 | Holds |
|---|---|---|
| [`comparison.csv`](../../experiments/results/i26-06-checkout-independence/comparison.csv) | `932b2978…` | the five comparisons: expected result, invariant differences, exit, last line, variable fields that differ |
| [`dependencies.csv`](../../experiments/results/i26-06-checkout-independence/dependencies.csv) | `17671dff…` | the 39 files (recorded sha256, sha256 in all three checkouts, Git object id) and the 17 history revisions |
| [`runs.json`](../../experiments/results/i26-06-checkout-independence/runs.json) | `15786b84…` | every run, split into `variable` and `invariant`; temporary paths written as `<tmp>` |

**`runs.json` records the second checkout's HEAD and its commit metadata**, at this run `6a48f293f`, the I26-06 in-progress commit. Those values are variable by design, so a rerun after HEAD moves changes `runs.json` only in those fields. `comparison.csv` and `dependencies.csv` contain no variable values, so they reproduce at any later HEAD that leaves the 39 files unchanged.

## Preservation

- **Source checkout untouched.** Its HEAD and tracked status are asserted unchanged after the run.
- **H26-03 files unchanged.** Its reader, controls, `reads.tsv` and `controls.json` are read and pinned, never rewritten.
- **Disposable clones.** All edits happen in the temporary clones, which are removed afterwards.

Reproduce from the repository root: `python3 -B -m experiments.claude_i26_06_checkout_independence`.
