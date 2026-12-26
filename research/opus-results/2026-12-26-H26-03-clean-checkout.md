# H26-03 — The corrected reader, checked from a clean checkout

Task (todo.md H26-03): after H26-01 and 02, combine the corrections and run both checks on the reviewed originals and on temporary copies. Demonstrate success, invalid content and unavailable history as separate outcomes. No traceback or silent fallback. Check for changes to tracked files. Document exactly which files and revisions it reads.

**Files.** Base `c7d16d33e`. The modules are in commit `ef0b9040a`, which the clean checkout uses.

| File | sha256 | Holds |
|---|---|---|
| [`experiments/claude_h26_03_reader.py`](../../experiments/claude_h26_03_reader.py) | `13d02bf3…` | the corrected reader |
| [`experiments/claude_h26_03_controls.py`](../../experiments/claude_h26_03_controls.py) | `0bce8196…` | the trace, the clean checkout and the cases |
| [`h26-03-reader/controls.json`](../../experiments/results/h26-03-reader/controls.json) | `b684777e…` | 18 cases: where each ran, arguments, environment, exit status, stdout and stderr |
| [`h26-03-reader/reads.tsv`](../../experiments/results/h26-03-reader/reads.tsv) | `2b3a9328…` | every file read, with its size and sha256, and every history revision |

The controls take about 15 s. Two runs gave byte-identical outputs.

## The command

```sh
python3 -B -m experiments.claude_h26_03_reader                                    # reviewed originals
python3 -B -m experiments.claude_h26_03_reader --companion DIR --receipts DIR     # supplied copies
```

**What it combines.** Three modules are pinned by sha256 and imported unchanged:

- **Arguments:** [H26-01](2026-12-26-H26-01-reader.md)'s strict parser (`7b33e9ee…`). Space or equals syntax, either order, each option at most once. Anything else is a usage error and nothing is checked.
- **Receipts:** [H26-02](2026-12-26-H26-02-receipt-counts.md)'s check (`d24816d2…`). The strict structural pass runs first; then G26-02's links and its exact recount.
- **Pins and history:** G26-08's (`2114312c…`). It pins G26-01, G26-02, F25-08 and F25-06, the four reviewed originals and the D25-02 history list.

The companion check is G26-01's, as before.

**One outcome per exit status:**

| Exit | Last line | Meaning |
|---:|---|---|
| 0 | `OK` | Every check ran and passed. |
| 1 | `FAILED` | A check ran and found invalid content; each error is printed. If another check could not run, a final line `INCOMPLETE as well: …` says which. |
| 2 | `INCOMPLETE: …` | No invalid content was found, but a check could not run, and it is marked `UNAVAILABLE` with the reason. The causes are: Git history unavailable; a pinned file missing or changed; or a pinned source (for example a log against its history revision) unreadable or different. |
| 3 | (stderr) `usage error: …` | Nothing was checked. |
| 4 | `ERROR: …` | A checker raised an unexpected exception. It is reported in one line, with no traceback, and is not a verdict. It never occurred in the controls. |

**Reference sources are loaded separately from the check.** For the companion, F25-08's reference rows are rebuilt from the pinned sources before G26-01's check runs. For the receipts, G26-02's pinned records are loaded before H26-02's check runs. A missing or changed reference therefore reports `UNAVAILABLE` (exit 2) and is not counted as invalid content.

**No fallback.** A check never switches to another directory. The first two output lines name each check's directory, and every result line repeats it.

## Cases in a clean checkout

**Why a sparse checkout.** The tracked tree at HEAD is about 33 GB, so the controls do not make a full checkout. Instead:

1. **Clone.** A shared clone (`git clone --shared --no-checkout`) borrows the source repository's objects and writes nothing to the source repository.
2. **Check out the traced files.** The clone is detached at `ef0b9040a` and sparse-checked-out to exactly the 39 traced files (below).
3. **Keep it clean.** Its `git status --porcelain --untracked-files=all` is asserted empty before and after every case. Two cases change a file and restore it with `git checkout`, and the clone is still clean afterwards.

The reader passes on that sparse set, which shows that the trace is complete. Rerun inside the clean checkout, the trace gives the same data files, modules and git calls.

**Bad copies.** These are temporary copies outside the clone:

- a companion copy with `"originals": 215.0`;
- receipts copies with `results['alternate SAT'] = true`, with `receipts[0].id = ["00003"]`, and with `receipts[0].result = "rejected"`.

| Outcome | Case | Exit | Result (abridged) |
|---|---|---:|---|
| success | default invocation | 0 | companion and receipts `OK` on the reviewed originals |
| success | good copies, space syntax | 0 | both `OK` at `<copies>/…` |
| success | good copies, equals syntax, receipts first | 0 | both `OK` |
| success | default invocation in the source checkout | 0 | `OK` |
| invalid content | companion copy: float count | 1 | `summary summary.originals: float 215.0, recomputed int 215`; receipts `OK` |
| invalid content | receipts copy: boolean count | 1 | `$.results['alternate SAT']: bool True, expected int`; `not checked: links and counts …` |
| invalid content | receipts copy: list-valued id | 1 | `$.receipts[0].id: list ['00003'], expected str`; no traceback |
| invalid content | receipts copy: changed result | 1 | `result 'rejected', the line links to 'accepted'` |
| invalid content | both copies invalid | 1 | both errors, each at its own path |
| unavailable | no Git history (`GIT_DIR` set to an empty directory), defaults | 2 | `history: 9 of 9 … unavailable`; companion `UNAVAILABLE`; receipts `OK` |
| unavailable | no Git history, good copies | 2 | companion `UNAVAILABLE` at the copy's path; receipts `OK` |
| unavailable | no Git history, invalid receipts copy | 1 | receipts errors; `FAILED`; `INCOMPLETE as well: the companion check did not run` |
| unavailable | a plain export of the 39 traced files, without `.git` | 2 | as with no history; receipts `OK` |
| unavailable | pinned original missing (`f25-08-companion/companion.csv`) | 2 | `pins: … is missing`; `INCOMPLETE: … nothing was checked` |
| unavailable | one log changed against its history revision (`d17-01-ag1-repeats/runs.jsonl`, one byte appended) | 2 | companion `UNAVAILABLE: a pinned F25-08 source could not be read or differs (AssertionError: d17-01-ag1-repeats/runs.jsonl)`; receipts `OK` |
| usage | `--receipts=` | 3 | `usage error: --receipts has an empty directory` |
| usage | `--receipt DIR` | 3 | `usage error: unknown option '--receipt' …` |
| usage | `--receipts A --receipts B` | 3 | `usage error: --receipts given more than once` |

**What every case asserts:**

- the exit status and the final outcome line;
- the directories named;
- no traceback;
- stdout empty for a usage error, and stderr empty otherwise.

The copies are hashed before and after each case and are unchanged.

**Tracked files.** In the source checkout, HEAD and `git status --porcelain --untracked-files=no` are equal before and after the controls. In the clean checkout, the status is empty after every case.

## Exactly what it reads

The trace ran the default invocation under an audit hook. The hook recorded every repository file opened (symlinks resolved), every imported repository module and every `git` command. Everything is listed in [`reads.tsv`](../../experiments/results/h26-03-reader/reads.tsv), with sizes and sha256 at `ef0b9040a`.

**13 modules (199,194 bytes):**

- this reader, H26-01, H26-02 and G26-08;
- G26-01, G26-02, F25-08 and F25-06;
- the helpers they import: E25-02, F25-01, F25-02, F25-03 and F25-04.

**26 data files (3,313,519 bytes):**

| Used by | Files |
|---|---|
| receipts (reviewed originals) | midnight `replay.json`, F25-05 `locations.tsv` |
| companion (reviewed originals) | F25-08 `companion.csv`, `summary.json` |
| pins and history list | D25-02 `recovery_export.json` |
| G26-02 records | C25-07 `manifest.json`, Dec 16 `proof-audit.jsonl`, Dec 23 noon `replay.json`, Dec 24 noon `extra.json`, Dec 25 early `audit.json`, E25-01 `members.tsv`, F25-06 `member_bytes.tsv` |
| F25-08 sources | the eight logs (`d17-01`, `d17-02`, `k20-20`, `r19-02`, `s19-02` `runs.jsonl`; `k20-21`, `k20-22`, `t19-15-23` `run.json`), E25-05 `positions.csv`, `timing_companion.csv` and `companion.json`, E25-06 `exit_witness.json`, Dec 23 evening `audit.json`, `e21-01-timer-deposit/k20-21.tar.gz` |

**History revisions:**

| Call | Count | What |
|---|---:|---|
| `git cat-file -e <commit>:<path>` | 9 | All nine D25-02 history references, at full commits `04466ac3d…`, `13f524a01…`, `19d14586c…`, `ad0395385…` (two paths: `claude_t19_15_23.py` and `t19-15-23/run.json`), `ce3bc2e98…`, `da8e5cc9f…`, `e98aae10d…` and `e990a4ff9…`. |
| `git show <commit>:<path>` | 8 | The eight logs, each at its D25-02 revision, compared byte for byte with the checked-out log. `claude_t19_15_23.py` is checked to exist but is not read. |

**Writes.** The command writes no files of its own. The default receipt check links the two reviewed files into a temporary directory and removes it afterwards (G26-08's behaviour, kept).

## Limits

- **Sparse, not full.** The clean checkout holds the 39 traced files at `ef0b9040a`, with history borrowed from this repository. A different checkout of the same commit reads the same files; files it does not read are irrelevant to the result.
- **The table checks only.** The answer verifiers were run by the reviews, the midnight replay and G26-07. No producer, solver or answer verifier was run here.

Reproduce from the repository root: `python3 -B -m experiments.claude_h26_03_controls`.
