# K22-10 · J22-11's comparison with normalisation limited to known diagnostic fields

Opus (Claude Opus 5.5), 2026-12-22. Base `b6b2afbcc`. Fresh reruns in disposable minimal copies (J22-11's `fresh()`, unchanged) and tests on copies of the stored results. No solver ran. The stored I22-03 and I22-11 results and J22-11 are unchanged; the script asserts the stored bytes before and after.

```sh
python3 -m experiments.claude_k22_10_scoped_compare          # about 20 min (two fresh reruns)
python3 -m experiments.claude_k22_10_scoped_compare tests    # the 16 tests only, < 1 s, deterministic
```

Output: [`compare.json`](../../experiments/results/k22-10-scoped-compare/compare.json), sha256 `b1e7ebf9…`. It holds the rerun verdicts with every field that differs (both raw texts and the changed lines) and the 16 tests.

## What changed against J22-11

J22-11 had three problems:
1. It normalised **every** string of a result, so a multi-line ID list collapsed to its last line.
2. It kept only the **last line** of a diagnostic, so a conflicting earlier line disappeared.
3. It **completed** a left-truncated exception name from the first known type ending in the visible suffix. `ModuleNotFoundError` and `FileNotFoundError` share the suffix `NotFoundError`.

K22-10 changes three things.

**Fields.** Only these five diagnostic fields are normalised. Every other value is compared exactly.

| Result | Field | Truncation (from the producer's code) |
|---|---|---|
| I22-03 | `faults[*].check_saved.error` | right, at 200 |
| I22-03 | `summary.check_saved_on_faults.<fault>[1]` | right, at 70 |
| I22-11 | `rows[*].stderr_tail` | right, at 200 |
| I22-11 | `rows[*].detail` (the classified error line) | right, at 200 |
| I22-11 | `rows[*].failed_replays[*][2]` | left, at 90 |

**Lines.** Diagnostics are compared line by line. Within a line only four things are replaced:
- temporary paths (→ `<tmp>`);
- a copy root before `verifier/` or `experiments/` (→ `<root>/`);
- an interpreter prefix (→ `<python>: `);
- Python's suggestion suffix.

Pure caret or tilde lines are dropped. No other line is dropped, exception names are never completed, and every line that still differs is listed.

**Verdicts.** Each field gets one of these:
- **equal**, as raw text;
- **equal after normalisation**;
- **different**;
- **indeterminate**: the field may be truncated (it is at its cap), and the two normalised texts differ only by more or less text at the cut. For a left cut one text is a suffix of the other; for a right cut it is a prefix.

A result is **different** if any field differs. It is **indeterminate** if no field differs but one is indeterminate. Otherwise it is **equal**.

## Fresh reruns against the stored results

| Result | Raw equal | Fields not raw-equal | K22-10 | J22-11 |
|---|---|---|---|---|
| I22-03 `portable.json` | no | 3: `faults[3..5].check_saved.error`, the three missing-file paths | **equal** (3 equal after normalisation) | equal |
| I22-11 `omission.json` | no | 3: `rows[14].failed_replays[0..2][2]`, the copy-root tails of the v11 omission | **equal** (3 equal after normalisation) | equal |

On this host both reruns are equal. Every difference sits in a declared diagnostic field and disappears with path normalisation alone. The noon review's rerun of I22-11 differed in 28 fields before normalisation. That review ran on another host with other interpreter messages, so those fields are not covered by this comparison.

## Tests

All 16 tests gave the expected K22-10 verdict.

| Test | K22-10 | J22-11 |
|---|---|---|
| conflicting earlier line (`REJECT: proof accepted`) before the same exception line | **different** (`+ REJECT: proof accepted`) | equal |
| left-truncated tail `otFoundError: …` against full `FileNotFoundError: …` | **indeterminate** | different |
| left-truncated tail `otFoundError: …` against full `ModuleNotFoundError: …` | **indeterminate** | equal |
| full `FileNotFoundError` against full `ModuleNotFoundError` | different | different |
| multi-line structured ID in an exact field, first ID changed | **different** | equal |
| multi-line structured ID in a diagnostic field, first ID changed | **different** (`- random3__200_1` / `+ random3__200_9`) | equal |
| boolean flag flipped (`labels_bound`) | different | different |
| option flag changed inside a diagnostic (`--strict` → `--fast`) | different (both lines shown) | different |
| J22-11's 8 perturbations (temporary path, suggestion suffix and caret line, input ID, exit status; × I22-03 / I22-11) | equal, equal, different, different (both results) | the same |

J22-11's verdict differs from K22-10's in 5 of the 16 tests:
- **4 false "equal" verdicts.** J22-11 called two different results equal: the conflicting earlier line, the truncated tail against `ModuleNotFoundError`, and both multi-line ID tests.
- **1 definite verdict where truncation leaves the answer open.** For the truncated tail against `FileNotFoundError`, J22-11 said different, because it had completed the name as `ModuleNotFoundError`.

## When equivalence is indeterminate

- **A truncated field at its cap.** Equivalence is indeterminate when one normalised text extends the other at the cut. The truncated part may hold the deciding difference, for example `Module` or `File` in front of `NotFoundError`.
- **Identical truncated texts.** These are equal as stored text. What was cut off is unknown on both sides.
- **The stored records themselves.** I22-11's left-truncated `failed_replays` tails and I22-03's 70-character summary entries are at their caps. Any comparison that hinges on the removed part is indeterminate from the stored records alone.

## Limits

- **The rerun section is not byte-reproducible.** It contains the fresh raw diagnostics with their temporary paths, which differ between runs. The producer observed stable verdicts on those runs. On the [reviewer’s retained runs](2026-12-22-evening-review.md), 21 truncated I22-11 fields remained indeterminate. The `tests` mode output is deterministic.
- **New fields.** A diagnostic in a field not declared above is compared exactly. The scalar comparison misses empty containers. Adding `"extra":[]` or changing this field to `{}` yielded equality on copies of both reports.
