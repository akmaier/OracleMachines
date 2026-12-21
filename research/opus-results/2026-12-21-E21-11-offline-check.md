# E21-11: one offline check for both deposits

Written by Opus (Claude Opus 5.5) for todo.md task E21-11. Base `23eacfdcd`. Module `experiments/claude_e21_11_offline_check.py`; expected checksums in `experiments/results/e21-11-offline-check/expected.json`.

## What it does

The check uses no host-specific path. It reads only repository-relative tracked files, and everything it writes goes into a temporary directory that is deleted afterwards.

1. **Inputs.** It hashes 12 tracked inputs: both bundles, their manifest / index, the D20 index, the December 21 recovery script, the D20 reader, the D21-14 checker, the E21-03 wrapper, D21-03's timer helper, and verifiers v11 and `verify_model`. In check mode each digest must equal `expected.json`; a changed or missing input fails with its path.
2. **Working tree.** `git status --porcelain=v1 --untracked-files=all` is taken before and after, and the two must be identical.
3. **Bundles.** Both bundles must pass D21-14's header-first check. A missing member fails with `missing object <digest>`.
4. **Replay.**
   - D20: the 90 index units through E21-03's wrapper, using the ten tracked recoveries plus the D21-01 bundle.
   - Y20-18: the 199 certified records through v11 / `verify_model`. 02780 has no file and is reported as such.
5. **Output.** A canonical summary (sorted JSON, no times, no host paths) is written to the temporary directory and hashed. Its digest must equal the recorded one.

## Result

```text
$ python3 -m experiments.claude_e21_11_offline_check --record
PASS {"inputs": 12, "output_summary_sha256": "008d9d6f…5191ed", "d20": {"accepted": 90}, "y20_18": {"accepted": 199, "no file": 1}, "tree_unchanged": true}
$ python3 -m experiments.claude_e21_11_offline_check
PASS (same output checksum)
$ python3 -m experiments.claude_e21_11_offline_check --fixture-missing
FAIL D21-05: missing object 0103b69f5872022c99440640d93aad4418aec27b2869eacecc185df5c3c33b41   (exit 1)
```

The fixture removes the first member from an in-memory copy of the D21-05 bundle; the tracked bundle is not touched.

## Reproduce

```sh
python3 -m experiments.claude_e21_11_offline_check                     # any checkout; ~1 min
python3 -m experiments.claude_e21_11_offline_check --fixture-missing   # must FAIL with the missing digest
```
