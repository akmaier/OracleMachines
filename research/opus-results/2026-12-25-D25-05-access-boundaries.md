# D25-05 — What the C25-08 access check actually observes

Task (todo.md D25-05): review what the parent hook observes, including paths under the shared temporary directory and path-prefix siblings. Use disposable files to test the boundaries. Document child-process visibility and direct versus transitive dependencies. Report any unobserved access as unknown.

Script: `experiments/claude_d25_05_access_boundaries.py`, base `98eb3e0d8`. Output: `experiments/results/d25-05-access-boundaries/boundaries.json` (sha256 `513baa74…`, identical on rerun; about 1.5 min). Python 3.15.1 on macOS.

## What C25-08 checks

Its runner installs this hook and, at the end, this classifier. Both were extracted verbatim from C25-08's `RUNNER`; the script asserts they are unchanged, with the module pinned at sha256 `660d5b17…`:

```python
sys.addaudithook(lambda ev, a: opened.add(os.path.abspath(os.fsdecode(a[0])))
                 if ev == 'open' and a and isinstance(a[0], (str, bytes, os.PathLike)) else None)
prefixes = [str(ROOT), os.path.realpath(tempfile.gettempdir()), os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)]
outside = sorted(p for p in opened if not any(os.path.realpath(p).startswith(x) for x in prefixes) and not p.startswith('/dev/'))
```

So the check is a **string-prefix test** against four allowed roots. One of them is the whole shared temporary directory (`/private/var/folders/…/T` here), which holds the export itself.

## Part A: boundary probes with disposable files

**Method.** Each probe ran in a fresh `python3 -I` subprocess that used the extracted hook and classifier. The working directory was a disposable `export/` under the shared temporary directory. Disposable files were placed in `export/`, in a sibling `export-sibling/`, and in another disposable directory under the same temporary root. Outside targets were existing repository files, opened read-only (`todo.md`, `verifier/verify_model.py`).

| Probe | Recorded? | C25-08 verdict on the target | Actual location |
|---|---|---|---|
| `open()` inside the export | yes | in export | inside |
| `open()` in the path-prefix sibling `export-sibling/` | yes | **in export** | **outside** |
| relative `open('../export-sibling/f.txt')` | yes | **in export** | **outside** |
| `open()` elsewhere in the shared temporary directory | yes | **allowed** | **outside** |
| `open()` of a repository file | yes | outside | outside |
| `os.open()` of a repository file | yes | outside | outside |
| symlink inside the export pointing to a repository file | yes | outside (realpath) | outside |
| `os.open(name, dir_fd=<repository dir>)` | the directory yes; the file **as `<export>/todo.md`** | directory: outside; file: **in export** | outside |
| `os.stat` / `os.path.exists` of a repository file | no | not recorded | outside |
| `os.listdir` / `os.scandir` of the repository | no | not recorded | outside |
| reading an inherited file descriptor | no (the event carries an int, which the hook skips) | not recorded | outside |
| `import` of a repository module | only the `__pycache__/….pyc` read; the source read through `io.open_code` is not | pyc: outside; source: not recorded | outside |
| a child process reading a repository file | no | not recorded | outside |
| `open('/dev/null')` | yes | skipped by design | — |

**Findings:**

1. **The prefix test does not respect directory boundaries.** Any path whose string starts with the export root counts as inside, for example `…/export-sibling/…`.
2. **The allowance for the shared temporary directory is wholesale.** Any file anywhere under it is accepted, including files of other processes.
3. **A `dir_fd`-relative open is attributed to the working directory.** The hook applies `abspath` to the bare name, so the file is recorded as if it were inside the export.
4. **Some access raises no `open` event:** metadata calls (stat, exists, listdir, scandir), inherited descriptors, and source reads during import.

The C25-08 runner itself uses only `open()`, `tarfile.open` and `Path.read_*` on paths it builds from the manifest. None of the evasive forms above appears in its code. The weaknesses therefore bound what the check *can* certify; they do not show that C25-08 read anything outside.

## Part B: what the checker children open

In C25-08 every checker ran as a **child** process. The parent hook does not see children, as the child-process probe confirms, so C25-08 recorded nothing about the checkers' own reads.

**Method.** The four C25-08 replays were rerun from manifest roles, as the receipts invoked them, with one difference: an observing wrapper in the child installs the same kind of hook and also records which modules were loaded. All four were accepted again.

| Replay | Export files opened | Run-directory files opened | Module sources loaded (all in the export list) |
|---|---|---|---|
| SAT 00003, `verify_model.py` | `verifier/verify_model.py` | `w.cnf`, `w.model.json` | — (the script only) |
| UNSAT 00054, v11 | `verifier/verify_certificate_v11.py` | `w.cnf`, `w.cert.json`, `00054.rup` | `verify_certificate`, v4, v6, v7, v8, v9, v10, `verify_model` |
| timeout 02498, v11 | `verifier/verify_certificate_v11.py` | `w.cnf`, `w.cert.json` | the same eight |
| proof random3__200_1, `check_saved` | — (copied into the run directory) | `check_saved.py`, `proofs/random3__200_1.cnf`, `proofs/random3__200_1.rup.gz` | `verifier/verify_certificate.py`, `verifier/verify_model.py` |

- **Only bytecode caches outside the list.** Apart from the Python installation, the only other files opened were the repository's `verifier/__pycache__/*.pyc` caches for these same modules. They appear only because this rerun used the repository; the C25-08 export had no caches. No subprocess, socket, `os.system` or `ctypes` event occurred.
- **One file outside every allowed prefix.** All four children load `_distutils_hack` from `/usr/local/Cellar/python-setuptools/…/site-packages`. So does a plain `python3 -I` process on this host (checked directly). The `distutils-precedence.pth` file pulls it in at startup, before any hook is installed. Its realpath lies outside `sys.prefix`, so under C25-08's classifier it would count as outside, but it is never recorded. This is a concrete case of unobserved access.

## Part C: direct and transitive dependencies

| Checker (used by the manifest) | Direct `verifier/` imports | Transitive closure |
|---|---|---|
| `verify_model.py` | none | none |
| `verify_certificate_v11.py` | v10, `verify_model` | v10, v9, v8, v7, v6, v4, `verify_certificate`, `verify_model` |
| `verify_certificate_v13.py` | `verify_certificate`, v12, `verify_model` | the v11 closure plus v11 and v12 |
| Dec 16 noon `check_saved.py` | `verifier.verify_certificate`, `verifier.verify_model` | the same two |

- **The closure was found by parsing imports, as C25-08 did.** For v11 and `check_saved`, it equals what the children actually loaded in Part B. v13's closure, including v12, was not exercised, because no v13 replay was part of C25-08. Its 29 sets passed in the noon review's full replay.
- **No dynamic access.** None of the closure's files calls `__import__`, `importlib.import_module`, `exec`, `eval`, `runpy.run_path`, `subprocess.run` or `os.system`.
- **Each checker adds its own directory to `sys.path`.** v11 and v13 call `sys.path.insert(0, <own directory>)`. `check_saved.py` needs the export root on `sys.path`, which the caller provides.

## Unknown, because nothing observed it

- Reads by the checker child processes in C25-08 itself. Part B observes reruns of four replays, not the original runs.
- Reads before the hook is installed: interpreter startup, `site` and `.pth` processing.
- Access through inherited or passed file descriptors.
- Metadata access (stat, exists, listdir, scandir).
- Access from C code that bypasses Python audit events.

## A tighter statement of the C25-08 result

The C25-08 runner's own `open` calls on string paths all resolved under the export root, the shared temporary directory or the Python prefix. That is a string-prefix test, and it ignores the startup, child-process and non-`open` channels listed above. It shows that the export *sufficed* for the replay. It does not certify process isolation.

A component-wise check would close the first two gaps: `Path(p).resolve().is_relative_to(root)` together with a per-run temporary directory instead of the shared root. Hooks installed inside each child would close the third, as Part B does. A restricted sandbox would be needed to certify isolation. These are suggestions; no prior module was changed.

Reproduce from the repository root: `python3 -m experiments.claude_d25_05_access_boundaries`.
