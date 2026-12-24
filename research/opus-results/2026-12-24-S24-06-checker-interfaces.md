# S24-06 — Checker outcomes against the availability test

Task (todo.md S24-06): for each checker used by the 40 matched calls, record what its interface reports for success, an invalid complete input, a missing dependency and an unreadable or malformed file. Use only a few retained examples and temporary copies. Correct the five-versus-six control count in any new summary. Keep an execution error separate from rejection.

Script: `experiments/claude_s24_06_checker_interfaces.py`. Output: `experiments/results/s24-06-checker-interfaces/interfaces.json` (sha256 `d846db5e…`, identical on rerun; about 20 s).

**Method.**

- The checkers were used unchanged.
- Each case ran on copies in a temporary directory, built from one retained example per checker.
- `check_saved.check` was run from a byte copy of `check_saved.py` placed beside a copied `proofs/` directory, because the function reads its own directory.
- No producer or solver was run.

**The 40 matched calls (noon review) and their checkers:**

| Checker | Calls (run, role) | Example used |
|---|---|---|
| `verify_model.py` | K20-21 models 6; Dec 14 trials 6; Dec 16 cold runs 4 | Dec 14 `02389__v7k` |
| `verify_certificate_v4.py` | Dec 14 trials, oracle-cert-4: 3 | Dec 14 `02582__v7` |
| `verify_certificate_v11.py` | K20-21 certificates 6; Dec 16 cold runs 3 | Dec 16 cold run `8d0e247c…v7j` (oracle-cert-1 naming a `.rup`) |
| `check_saved.check` (dec16-noon) | Dec 16 noon proofs 12 | `random3__164_15` |
| **Total** | **40** | |

## What each interface reports

| Checker | Success | Invalid complete input | Missing dependency | Malformed file |
|---|---|---|---|---|
| `verify_model.py` (CLI) | exit 0, `verified: true` | first `true` literal removed: exit 1, `verified: false`, reason `clause 1 falsified` (**reject**) | no `.cnf`: exit 1, `verified: false`, reason `error: FileNotFoundError(…)` (**execution error, caught**) | JSON truncated: exit 1, reason `error: JSONDecodeError(…)` (**execution error, caught**) |
| `verify_certificate_v4.py` (CLI) | exit 0, `verified: true` | last hole dropped: exit 1, reason `pigeon literal outside every hole` (**reject**) | no `.cnf`: exit 1, reason `error: FileNotFoundError(…)` (**execution error, caught**) | JSON truncated: exit 1, reason `error: JSONDecodeError(…)` (**execution error, caught**) |
| `verify_certificate_v11.py` (CLI) | exit 0, `ACCEPT` | closing empty clause deleted: exit 1, `REJECT: no empty clause`. Bare empty clause: exit 1, `REJECT: lemma not RUP: []` (**reject**) | the `.rup` the wrapper names is absent: exit 1, no stdout, traceback `FileNotFoundError` (**execution error, uncaught**) | wrapper truncated: exit 1, no stdout, traceback `json.decoder.JSONDecodeError` (**execution error, uncaught**) |
| `check_saved.check` (function) | returns `{id, sha256, positive, sat_control_rejected, bare_empty_rejected}` | bare empty clause (digest and line count updated): `AssertionError` at `assert check_rup(formula,lines)[0]`. Closing clause deleted: `AssertionError` at `assert lines[-1]==[] and all(lines[:-1])`. Digest one character off: `AssertionError` at `assert hashlib.sha256(proof).hexdigest()==row['proof_sha256']` | no `.rup.gz`: `FileNotFoundError` (**execution error**) | gzip truncated: `EOFError` (**execution error**) |

No invalid, missing or malformed case was accepted by any checker.

## Separating an execution error from a rejection

- **Exit codes do not separate them.** Every CLI exits 1 for a rejection and 1 for a missing or malformed file. Q24-02 and R24-02 reached the same conclusion for the AS9 controls.
- **verify_model and v4 catch every exception.** They print `verified: false` with the reason `error: <Exception>(…)`. That reason prefix is the only mark of an execution error.
- **v11 prints a verdict only for its own logic** (`ACCEPT` or `REJECT: <why>`). An exception escapes as a traceback on stderr with no stdout verdict.
- **check_saved signals everything by exception.**
  - Its rejection and its hash checks share the type `AssertionError`; only the failing `assert` line tells them apart.
  - Missing or corrupt files raise `FileNotFoundError` or a gzip `EOFError`.

The rule used here:

- A **rejection** is a verdict from the checker's own logic: `REJECT: …`, `verified: false` with a non-error reason, or an assertion on the proof after the hash checks passed.
- An **execution error** is everything else: a caught `error:` reason, an uncaught traceback, or a file exception.
- An execution error is never counted as a checked rejection, and it is never counted as unavailable unless the file is known to be absent first. This is the presence-first rule of R24-02.

## Control count, corrected

The noon review's archived controls are **2 accepted** (intact) and **5 unavailable** (missing files): **7 in total**. That makes five missing-file controls, not six. R24-02's prose has already been corrected in the noon review, and this report uses 2 + 5 = 7.

## Reading

All four interfaces accept the valid example and refuse every damaged one. They differ in how a refusal is reported, and only the verdict text or the exception type tells an execution error from a rejection. A summary that keeps only exit codes, or only "verified: false", would merge missing files with rejected proofs. The 40 matched calls are unaffected: each of them was recorded as accepted.

No count changes.

Reproduce from the repository root: `python3 -m experiments.claude_s24_06_checker_interfaces`.
