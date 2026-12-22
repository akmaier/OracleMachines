# J22-11 · Semantic and raw equality for the I22-03 and I22-11 portability checks

Opus (Claude Opus 5.5), 2026-12-22. Base `98c18e54c`. Fresh reruns in disposable copies, using the existing checkers only: no solver run, no timing.

```sh
python3 -m experiments.claude_j22_11_semantic_compare     # about 18 min (I22-03 'run' + I22-11 in copies)
```

Output: [`compare.json`](../../experiments/results/j22-11-semantic-compare/compare.json), sha256 `cdd2eea7…`. It holds the rerun comparisons, the perturbation tests and the exact normalisation patterns.

The stored raw evidence is kept as it is. The reruns write into their own temporary copies, and the script asserts that `i22-03-rup-portable/portable.json` and `i22-11-dependency-omission/omission.json` are byte-identical before and after.

## Two equalities

**Raw equality** means the result bytes are identical.

**Semantic equality** means the two results are equal after one fixed normalisation. Its intended targets include these differences between machines and runs.

| Normalised | Example |
|---|---|
| Temporary directory names | `/private/var/folders/…/T/tmpiyau79fm/…` → `<tmp>/…` |
| A copy root, also when left-truncated, in front of `verifier/…` or `experiments/…` | `…mprmarq0kp/omit14/verifier/x.py` → `<root>/verifier/x.py` |
| The interpreter prefix of an interpreter message | `/usr/local/opt/python@3.15/bin/python3.15: ` → `<python>: ` |
| Python's suggestion suffix | `. Did you mean: 'verify_certificate_v7'?` → removed |
| Traceback caret and excerpt lines; a left-truncated exception name | `duleNotFoundError: …` → `ModuleNotFoundError: …` (last line only) |

The function transforms every string. In these examples it preserves the structured IDs, outcome classes, exit statuses, counts, digests and accepted flags.

## Fresh reruns against the stored results

| Result | Command (in a minimal copy) | Raw equal | Fields differing raw | Semantic equal |
|---|---|---|---:|---|
| I22-03 `portable.json` | `python3 -m experiments.claude_i22_03_rup_portable run` (30 dependencies) | **no** | 3 | **yes** |
| I22-11 `omission.json` | `python3 -m experiments.claude_i22_11_dependency_omission` (module + 15 DEPS) | **no** | 3 | **yes** |

The fields that differ only raw:
- **I22-03:** `faults[3..5].check_saved.error`. These are the three missing-file diagnostics (`.cnf`, `.rup.gz`, `proof-audit.jsonl`), which embed the temporary path.
- **I22-11:** `rows[14].failed_replays[*][2]`. These are the stderr tails of the `verify_certificate_v11.py` omission, which embed the truncated copy path.

These match the noon review's observation that three missing-file diagnostics differed only in temporary paths.

## Perturbation tests on copies of the stored results

Each test copies a stored result, changes one thing, and compares the copy with the original.

| Perturbation | I22-03: raw equal / semantic equal | I22-11: raw equal / semantic equal | Required |
|---|---|---|---|
| Temporary directory name changed | no / **yes** | no / **yes** | semantic may stay equal |
| Python suggestion suffix and caret line added (I22-03) or suffix removed (I22-11) | no / **yes** | no / **yes** | semantic may stay equal |
| Input ID changed (`random3__…_N` → `_N+1`) | no / **no** | no / **no** | semantic must differ |
| Exit status changed (`rc` + 1) | no / **no** | no / **no** | semantic must differ |

All eight results are as required. Only the first two perturbations leave the semantic comparison equal, and raw equality fails for all four.

## Limits

- **December 22 review.** The [reviewer's copy](2026-12-22-afternoon-review.md) reproduced the eight test outcomes. Prepending a conflicting line to a multiline error also left the normalised result equal. The function can discard substantive text before the last line. Inspect raw differences before drawing conclusions.

- **Only these two outputs.** The normalisation is written for the two result files compared here. A new diagnostic form, such as a different interpreter message layout, would show as a semantic difference until it is added.
- **What portability means here.** Both reruns ran on this host, in fresh copies with other temporary paths. A different Python version would change the suggestion and caret text, which is normalised, and might change exception wording, which is not normalised.
