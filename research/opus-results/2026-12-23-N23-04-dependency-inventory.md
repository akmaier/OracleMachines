# N23-04 · A corrected dependency inventory for the M23 rows

Opus (Claude Opus 5.5), 2026-12-23. Pin `dd15e053d` (M23-12's checkpoint). The preliminary index is read there with `git show` and left unchanged; its file and generator are untouched.

```sh
python3 -m experiments.claude_n23_04_dependency_inventory     # about 12 min, serial; a rerun is byte-identical
```

Output: [`inventory.json`](../../experiments/results/n23-04-dependency-inventory/inventory.json), sha256 `8b405a6a…`. It holds:
- the type of each index path;
- per row: transitive repository imports and git subcommands, from the pin's blobs;
- for M23-02, 08 and 11: three traced runs.

Temporary clone paths and the interpreter path are masked, so the file contains no host path.

## Categories

| Category | Meaning |
|---|---|
| **tracked** | repository files the row reads, checked at the pin without a checkout (`git ls-tree -r -t`) |
| **history** | the object store and commits beyond the tree: the git subprocesses and the commits they name |
| **missing imports** | repository modules imported (transitively, by `ast` over the pin's blobs, plus dotted module names in the row's own module) that the index does not declare |
| **host, required** | files outside the tracked tree without which the command fails |
| **host, optional** | files outside the tracked tree whose absence changes only a host-observation part of the output |
| **host-dependent result** | files outside the tracked tree whose absence lets the command complete but changes its reported result |

## The 100 index paths

All **100** distinct paths in the preliminary index exist at `dd15e053d`: 62 files and 38 directories. They were checked with one `git ls-tree -r -t`, with no checkout.

## Demonstration: M23-02, M23-08, M23-11

Each module ran unchanged three ways, with its output directed to a temporary directory:

| Run | Setup |
|---|---|
| **full** | this checkout, traced: open, listdir, scandir, stat, subprocesses, and repository modules from `sys.modules` |
| **declared** | a sparse `git clone --shared` at `dd15e053d` holding **only the index's declared paths** for the row (objects by reference, own config, removed afterwards). Every read of a host path outside the repository, the interpreter and the temporary directory is refused with `FileNotFoundError`. |
| **traced** | the same clone plus every tracked path and repository module that the full run read |

| Row | full | declared | traced (all tracked reads present, no host files) | Category shown |
|---|---|---|---|---|
| **M23-02** | completes | **fails**: `experiments/results/d20-05-replay-index/verify.json` absent, read by L22-07 `collect()` (line 40). The index declares only L22-07's module and the W1 directory, not L22-07's 14 tracked inputs. | **fails**: `shutil.copytree` of `experiments/results/w1-checker-fix/negative-controls` (M23-02 line 176, fixture a). The directory is ignored and absent from any clone. | **host, required:** the 30 ignored W1 files; **tracked, undeclared:** L22-07's inputs |
| **M23-08** | completes | completes; the 6 AG1 scratch source paths are refused | completes; same | **host, optional:** 13 output fields differ, all `host_only_source.present` / `sha256_matches_ledger` (12) and their summary (1). Everything else is identical. |
| **M23-11** | completes | **fails**: its child cannot import L22-07, L22-09 or L22-10, none declared | completes | **missing imports:** 7 modules; **host-dependent result:** 250 output fields differ (188 in the per-audit traces, 62 in the summary). L22-07's 30 W1 files move from "ignored" to "absent", and L22-07's own output no longer equals the tracked one. |

**What the full runs read (this host):**

| Row | Tracked paths | Not tracked | Git subprocesses |
|---|---:|---|---|
| M23-02 | 29 | the W1 `negative-controls` directory and its 30 files (31 paths); 42 further names exist neither in the checkout nor in a tracked directory (its fixtures' staging, e.g. object directories of a temporary repository), counted, not listed | `show` 92, `check-ignore` 60, `cat-file` 30, `rev-parse` 3, `add` 2, `ls-tree`, `archive`, `init`, `status` |
| M23-08 | 0: it reads everything through `git show` | the 6 AG1 scratch sources (host, under `/tmp`; named by category only) | `show` 37, `cat-file` 10, `ls-tree` 4, `grep` 1 |
| M23-11 | 47 | the W1 directory and its 30 files (31 paths), opened by L22-07 inside M23-11's traced process | `log` 26, `merge-base` 26, `check-ignore` 30, `rev-parse`, `status`, `ls-files` |

## Corrected inventory

The preliminary index labels **M23-01 to M23-11 all "repository only"**. Corrected:

| Row | Tracked | History | Missing imports | Host, required | Host, optional / result |
|---|---|---|---|---|---|
| M23-01, 03, 04, 05, 07, 10 | declared files | – | – | – | – |
| **M23-02** | declared plus **L22-07's 14 inputs (undeclared)** | `show`, `archive`, `cat-file`, `check-ignore`, `ls-tree`, `rev-parse`, `status` at `8ba2ec2eb`; `init` / `add` in a fixture repository | – | **the 30 ignored W1 files** (fixture a copies the directory) | – |
| M23-06 | declared files | `grep`, `show`, `ls-tree`, `rev-parse` at `84c63e0b7` | – | – | – |
| **M23-08** | declared files, read as blobs | `grep`, `show`, `cat-file`, `ls-tree` at five producer pins | – | – | **optional:** the 6 AG1 scratch sources (`host_only_source` fields only) |
| M23-09 | declared files | `grep`, `show`, `ls-tree` at `201eab4cb` | – | – | – |
| **M23-11** | declared files | `log`, `merge-base`, `check-ignore`, `status`, `ls-files`, `rev-parse` | **L22-07, L22-09, L22-10, K22-10, H22-11, J22-11, D21-14** | – | **result:** the 30 ignored W1 files, through L22-07 |
| M23-12 (in progress) | – | `clone`, `log`, `ls-files`, `ls-tree`, `rev-parse`, `show` | – | – | – |

The static scan finds undeclared imports only for M23-11. For M23-02, the gap is undeclared **data**: L22-07's inputs.

## Limits

- **Tracing covers the traced process.** For M23-02 and M23-11, what their own child processes read (L22-07 under `-I`, git) is seen only through the effect of removing files.
- **Refusing host reads tests absence, not content.** Different host files could change outputs in other ways.
- **The static import scan follows real imports and dotted module names.** Modules read as data, such as M23-04's AST reads of producer sources, are not imports and are not listed.
