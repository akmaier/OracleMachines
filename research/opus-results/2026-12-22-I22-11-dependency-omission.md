# I22-11 · H22-11's dependency list, tested one omission at a time

Opus (Claude Opus 5.5), 2026-12-22. Base `9f14b5280`. Each run used a disposable copy of committed files; H22-11's module and `DEPS` list were unchanged.

```sh
python3 -m experiments.claude_i22_11_dependency_omission     # ~45 s (16 copies, 4 in parallel)
```

Output: [`omission.json`](../../experiments/results/i22-11-dependency-omission/omission.json).

## Setup

The command under test is H22-11's repository-only check, `python -m experiments.claude_h22_11_x253_portable check`. Only this command is assessed: H22-11's `run` mode and other tools are not.

There were 16 disposable copies, each with a fresh `git init` and with `SCRATCH` and `PYTHONPATH` unset: the full 15-file copy, plus one copy per omitted file.

**Full copy (baseline).** The check succeeds:
- D21-14 accepts the bundle;
- all 4 labels are bound;
- 4 of 4 replays are accepted;
- all 15 controls behave as expected.

**Classes.** Each omission was classified as one of:
- **success:** the same result as the full copy;
- **import failure:** `ModuleNotFoundError`, `ImportError` or "No module named", in the check process or in a verifier subprocess;
- **missing input:** `FileNotFoundError` or "No such file";
- **semantic rejection:** everything loads but a check rejects.

## Result: all 15 files are necessary for this command

| Omitted file | Class | Where it fails | Replays accepted |
|---|---|---|---:|
| `experiments/claude_h22_11_x253_portable.py` | import failure | `python -m`: no module named … (entry module) | – |
| `experiments/claude_d21_14_deposit_portability.py` | import failure | check process (`from … import check`) | – |
| `g22-11-aj5-replication/deposit.json` | missing input | check process | – |
| `g22-11-aj5-replication/bundles.tar.gz` | missing input | check process | – |
| `x253-heldout13/j3/run.jsonl` | missing input | check process | – |
| `aj5-hashseed-audit/run.jsonl` | missing input | check process | – |
| `verifier/verify_model.py` | import failure | verifier subprocesses: the model check and v11 (`import verify_model as VM`) | 0 / 4 |
| `verifier/verify_certificate.py`, `_v4`, `_v6`, `_v7`, `_v8`, `_v9`, `_v10` (7 files) | import failure | v11's import chain (v11 → v10 → … → v4 → verify_certificate) | 1 / 4 (the model only) |
| `verifier/verify_certificate_v11.py` | missing input | the verifier script run by path is absent | 1 / 4 |

**Classes:**
- **10** import failures;
- **5** missing inputs;
- **0** semantic rejections;
- **0** successes.

No file in the list is redundant, and H22-11's list is complete for its `check`: the full copy needs nothing else.

## A gap in the controls

In every verifier omission, all 15 controls were still recorded as "rejected": the 12 source swaps and the 3 omitted proofs. Those controls only expect a non-acceptance, and a verifier that cannot be imported never accepts anything. So the controls alone cannot tell a broken checker from a real rejection; only the positive replays (0 or 1 of 4 accepted) expose the breakage. H22-11's `all_replayed` flag catches this. A controls-only reading would not.

## Limits

- **Minimality is per file.** Each omission tests one file. A smaller set obtained by changing the code, such as dropping an unused branch, is not explored.
- **Entry module.** The H22-11 module is counted as necessary because it is the entry point of the command.
