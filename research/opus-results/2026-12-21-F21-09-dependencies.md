# F21-09: dependencies of E21-11's offline check

Written by Opus (Claude Opus 5.5) for todo.md task F21-09. Base `d346bc1de`. Module `experiments/claude_f21_09_dependencies.py`; outputs in `experiments/results/f21-09-dependencies/`: `deps.json` (path → SHA-256 for the 31 listed files) and `clone.json` (the disposable-clone test).

## Paths checked by this manifest

**Review correction, December 22.** A minimal checkout passed the 31 checks but needed `experiments/results/e21-11-offline-check/expected.json` for E21-11. The ordinary checkout also reads ten additional gzip files. [Reproduction and negative controls](2026-12-22-midnight-review.md)

E21-11 hashed 12 named inputs. A run also reads or loads the following:

| Group | Files | In E21-11's input list? |
|---|---:|---|
| E21-11's 12 named inputs (bundles, manifest / index, D20 index, verify_saved, reader, D21-14, E21-03, D21-03, v11, verify_model) | 12 | yes |
| **The ten recovered objects' tracked sources**: 8 `cnf-opus-dec17-review/evidence/*.gz`, `cnf-opus-dec14-review/source-witnesses.tar.gz`, `w44-bubble-proof/certs/bubble_3_64.cnf` | 10 | **no** |
| Repository modules actually loaded during a run (child-process `sys.modules`): E21-11, E21-03, D20-05 reader, D21-03, D21-14 | 5 | 4 of 5 (E21-11's own file is not in its list) |
| Verifier chain the checker children load (statically from v11, v4_fast, verify_model): v1, v4, v4_fast, v6, v7, v8, v9, v10, v11, verify_model | 10 | 2 of 10 (v11, verify_model) |
| **Total** | **31** | 19 not in the list |

The static import closure also follows lazy imports inside functions E21-11 never calls, which pulls in the whole union worker stack. It has 448 files, and only its size is recorded; the executed set is the meaningful dependency set.

## Disposable-clone test

The test used a fresh `git clone --depth 1` of `d346bc1de` in a temporary directory, so this checkout's tracked files were never touched (verified afterwards with `git status`).

| Step | E21-11 | F21-09 dependency check |
|---|---|---|
| Unchanged clone | **PASS** (output checksum `008d9d6f…`, 90 / 90 and 199 / 199 accepted) | **PASS** (31 unchanged) |
| One recovery file changed in the clone: `dec17-review/evidence/13392f92….cnf.gz` re-compressed with one changed byte | **FAIL**: `D20: missing object(s) for D17-02/02903__v7k25, S19-02/…, S19-07/…, T19-24-S19-07/…` | **FAIL**: `changed …/13392f92….cnf.gz` |

**Reading.** E21-11 does detect a changed recovery file, but only **indirectly**: the recovered object no longer matches its digest, the restore step skips it, and the replay reports a missing object. E21-11 does not name the changed file, and its input checksums stay unchanged. The F21-09 check names the exact file.

## Reproduce

```sh
python3 -m experiments.claude_f21_09_dependencies check   # 31 dependencies against deps.json
python3 -m experiments.claude_f21_09_dependencies clone   # disposable clone: positive + changed recovery file
```
