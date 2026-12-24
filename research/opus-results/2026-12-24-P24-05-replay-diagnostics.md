# P24-05 · Do replay diagnostics survive summaries?

Opus (Claude Opus 5.5), 2026-12-24. Base `7a1f471e6`.

**Inputs, all read only:**
- O23-01's 300 bundle outcomes: original, substituted and missing for each of 100 bundles;
- one existing example of each checker type, copied into temporary directories:

  | Checker | Example |
  |---|---|
  | `verify_model` | K20-22 `00569` |
  | `verify_certificate_v11` with a rup sidecar | Y20-18 `01812` |
  | `verify_certificate_v13` with a rup sidecar | K20-13 `C7_j1_plain__v7k23` |
  | bare `check_rup`, as O23-01 calls it | `cnf-opus-dec16-noon random3__200_22` |

- the summarizers that turn a checker run into a record, all unchanged:
  - K20-22's `replay()` and X207's `replay()`, **imported and called on the temporary copies**;
  - O23-01's `outcome()` and `summarize()`;
  - the producers' fit rule.

The checker and summarizer modules are asserted unchanged since `9f423f20c` (`verify_model`), `0fed5eab2` (v11), `6a1f0c594` (v13), `0643d399d` (K20-22 replay) and `8467ce971` (X207). **No checker was modified**, and no record or deposit was changed.

```sh
python3 -m experiments.claude_p24_05_replay_diagnostics     # about 1 min, serial; a rerun is byte-identical
```

Output: [`diagnostics.json`](../../experiments/results/p24-05-replay-diagnostics/diagnostics.json), sha256 `d7b1f82f…`.

## O23-01's own summary keeps the three outcomes apart

| Kind | Original | Substituted | Missing |
|---|---|---|---|
| certificate + sidecar (88 bundles) | ACCEPT 88 | **REJECT** 88 | **checker error (exit 1)** 88 |
| bare rup (12 bundles) | ACCEPT 12 | **REJECT** 12 | **checker error (exit 1)** 12 |

- O23-01's `outcome()` separates the two failures by stream: a rejection prints `REJECT…` on stdout with an empty stderr, and a missing file raises a traceback on stderr.
- **Its `summarize()` keys keep the distinction**: `REJECT` and `checker error (exit 1)` are counted apart.

## Checker conventions (one example per type, temporary directory)

| Case | `verify_model` (CLI) | v11 | v13 | bare `check_rup` |
|---|---|---|---|---|
| original | exit 0; stdout `{"total": 1, "failed": 0}` | exit 0; `ACCEPT` | exit 0; `ACCEPT` | exit 0; `ACCEPT` |
| rejection | exit 1; first line `reason: "clause 2 falsified"` | exit 1; `REJECT: lemma not RUP …`; no stderr | exit 1; `REJECT: lemma not RUP …`; no stderr | exit 1; `REJECT: lemma not RUP …`; no stderr |
| missing proof / witness file | exit 1; first line `reason: "error: FileNotFoundError…"`; **no stderr** (caught) | exit 1; **no stdout**; stderr traceback `FileNotFoundError` | same as v11 | same as v11 |
| missing statement file | exit 1; reason `error: FileNotFoundError` | exit 1; traceback | exit 1; traceback | exit 1; traceback |
| malformed witness | exit 1; reason `error: JSONDecodeError` | exit 1; traceback `JSONDecodeError` | same | exit 1; traceback `ValueError` |
| **harness timeout** | **no exit status** (`TimeoutExpired` in the parent) | same | same | same |

- **Exit status alone never separates a rejection from a missing file, a malformed witness or a missing statement.** Every one of them exits with 1.
- A timeout has no exit status, so it is a fourth category.
- **The model CLI catches the exception.** Its diagnosis survives only in the first stdout line (`reason`). The last line (`{"total": 1, "failed": 1}`) is the same for all four failures. Stderr is empty for all of them.

## Where the distinction is lost: failure cases that a summarizer can no longer tell apart from the rejection

| Summarizer | Model | v11 / v13 | Bare rup |
|---|---|---|---|
| exit status | missing witness, missing statement, malformed | missing proof, missing statement, malformed | same three |
| stderr present / stdout last line | **all three** (model CLI) | none | none |
| O23-01 `outcome()` / `summarize()` | **all three** (see below) | none | none |
| **K20-22 `replay()` label** (`f"{kind}:{'ok' if rc == 0 else 'FAIL'}"`) | missing statement, malformed (`model:FAIL`). A missing witness gives `missing`. | **all three** (`cert:FAIL`) | **all, including the original** (`missing`) |
| K20-22 `checker_out` (last stdout line) | none | none (empty vs `REJECT…`) | – |
| **X207 `replay()` label** (`'cert:FAIL ' + stdout[:80]`) | none | none. The rejection keeps `REJECT…`; the errors become `cert:FAIL ` with an empty message. | **all, including the original** (`missing`) |
| fit rule (`endswith('ok')`) | all three | all three | all |

1. **The producers' replay labels lose it first.**
   - K20-22's label is `cert:FAIL` for a rejection and for a missing sidecar alike.
   - Only its separate `checker_out` field keeps the difference: an empty string against `REJECT…`.
   - X207's label keeps the difference only as an empty message after `FAIL `. Stderr, which carries the exception, is discarded by both.
2. **The fit rule and P24-02's outcome classes merge all failures.** Any label not ending in `ok` counts as an explicit failure.
3. **Bare rup proofs cannot be replayed by either producer `replay()`.** These functions look only for `NAME.cert.json` or `NAME.model.json`, so even the accepted original is labelled `missing`. O23-01 used its own `check_rup` script for that reason.
4. **O23-01's `outcome()` assumes the ACCEPT / REJECT convention.**
   - On the model CLI it reports the accepted original as `checker error (exit 0)`.
   - It reports all model failures as `checker error (exit 1): (no stderr)`.
   - O23-01 never ran it on models: its 100 bundles are all rup-bearing. Reusing it for models would misclass them.

## Impact on original counts

None. No stored replay label is a failure (P24-02). O23-01's 300 outcomes keep REJECT and checker error apart. The diagnostics are lost only in summaries that no current count depends on.

## Limits

- **One example per checker type.** The conventions are read from the code and confirmed once each. They are not swept across all deposits.
- **The harness timeout is forced with a 1 µs limit.** It shows the category only, not a realistic checker timeout.
