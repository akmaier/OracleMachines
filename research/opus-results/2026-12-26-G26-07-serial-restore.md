# G26-07 — Restoring the serial evidence from the location list

Task (todo.md G26-07): after G26-03 and G26-04, replay the 16 selected sets using only listed bytes and pinned checkers, retaining the original timing labels. Test one missing input, a missing external proof and a wrong model. Separate missing-file errors from semantic failures. Make no changes to the archive.

Script: [`experiments/claude_g26_07_serial_restore.py`](../../experiments/claude_g26_07_serial_restore.py), base `2bdf25848`. It runs in about 12 s, nearly all of it in the checkers. Two runs gave byte-identical outputs.

**Inputs**, each pinned by full sha256:

- G26-04's `bytes.tsv` (`0d19e7af…`) and `calls.tsv` (`ffdf372e…`);
- the F25-08 companion (for the timing labels).

**Runner.** F25-06's module is imported unchanged (sha256 pinned) for the way the receipts ran the checkers:

- **Models:** `verify_model.py w.model.json`.
- **Certificates:** `verify_certificate_v11.py w.cert.json`, with the proof written under the certificate's own `proof` name.

The checkers are pinned too: `verify_model.py` `cbd3f75d…` and `verify_certificate_v11.py` `ad4b7c15…`.

**Outputs**, in `experiments/results/g26-07-serial-restore/`:

| File | sha256 | Holds |
|---|---|---|
| [`restore.tsv`](../../experiments/results/g26-07-serial-restore/restore.tsv) | `cd9f0204…` | the 19 restores: id, verdict, which holder, verifier, result, checker output (time fields removed), the holder each role was read from, and the call's historical timing labels |
| [`restore.json`](../../experiments/results/g26-07-serial-restore/restore.json) | `d7d86122…` | pins, the holder files' digests (unchanged), summary, restores and controls |

## How a set is restored

1. **Read only listed bytes.** Each role is read from a holder file and member listed in G26-04's `bytes.tsv`. Its stored size, stored sha256, decoded size and content sha256 must equal the list.
2. **Write to a temporary directory.** The set is written there, and nothing else is.
3. **Run the receipt's checker.** The checker named by the call's chosen receipt (`calls.tsv`) is run on that directory.
4. **Restore again from the second copy.** Where a role has a second independent holder, the set is restored a second time, reading each such role from that holder.

Every holder file was hashed before and after the build and is unchanged.

**Timing labels are carried, not measured.** Each restore carries its call's historical labels from the F25-08 companion, all prefixed `historical_`:

- clock class (`serial, no exit`);
- clock field and value;
- checker value;
- total field and value;
- match class, run and tag.

The checkers' time fields are replaced by `(not kept)`, and no run time is recorded. Fresh and historical times are never mixed.

## Restores

| | Value |
|---|---|
| Calls | 16 (9 SAT, 7 UNSAT) |
| Restores | 19: one per call from the first listed holder, plus a second for the three calls with a second holder |
| Accepted | **19 of 19** (exit 0; models `verified: true, failed 0`; certificates `ACCEPT`) |
| Verifier | `verify_model.py` for the 9 SAT calls, `verify_certificate_v11.py` for the 7 UNSAT calls (02582 and 02830 as their D17-02 receipts) |

**The three second restores:**

- **4779d39ea2f2b052.** The first restore reads the cnf and model from `d21-01-deposit/objects.tar.gz`; the second reads both from `e21-01-timer-deposit/k20-21.tar.gz`.
- **992c071e4b8fe218 and a2e7b37318bada8d.** The first restore reads the cnf and rup from D21-01; the second reads them from K20-21. The certificate has only one holder (K20-21), so it is read from there both times.

Both copies of each two-holder role therefore pass the checker.

**Example of the carried labels.** 02401 keeps `serial, no exit`, `cpu` 4.845, checker 0.057, components only, exact, R19-02, `02401_p0_v7k23`. For 02582 and 02830, the labels are the S19-02 call's (F25-08), not the D17-02 receipt's.

## Controls on temporary copies

A result is classed as follows:

- **Missing-file error:** the checker stops with `FileNotFoundError`.
- **Semantic failure:** the checker reads every file and rejects.

Each class is asserted.

| Control | Checker | Class | Checker output |
|---|---|---|---|
| **Missing input**, SAT: 02401 without `w.cnf` | verify_model | missing-file error | `"verified": false, "reason": "error: FileNotFoundError(2, 'No such file or directory')"`; `failed 1` |
| Missing input, UNSAT: 02774 without `w.cnf` | v11 | missing-file error | `FileNotFoundError: … 'w.cnf'` |
| **Missing external proof**: 992c071e without the rup under its proof name | v11 | missing-file error | `FileNotFoundError: … '992c071e4b8fe218_0.rup'` |
| **Wrong model**: 02401 with 03446's model | verify_model | semantic failure | `"reason": "cnf hash mismatch"`; `failed 1` |
| Wrong model: 02401's own model with variable 2 set false (the first true variable whose removal breaks a clause) | verify_model | semantic failure | `"reason": "clause 1 falsified"`; `failed 1` |
| Wrong external proof: 992c071e with a2e7b373's rup under its proof name | v11 | semantic failure | `REJECT: lemma not RUP: [4]` |
| Wrong input: 02774's certificate with 02776's cnf | v11 | semantic failure | `REJECT: cnf hash mismatch` |

**How the two classes differ.** A missing input or proof is never accepted, but the checker reports it as an error, not as a rejection of the evidence. A wrong model, proof or input is read in full and rejected on content: a hash mismatch, a falsified clause or a non-RUP lemma.

`verify_model.py` reports the missing file inside its JSON line with exit status 1. v11 raises an uncaught exception.

## Limits

- **Restored, not repaired.** The 28 single-holder digests (G26-04) were restored from their one holder. This shows the listed bytes suffice today. It does not give them a second copy.
- **Historical timings only.** The timing labels are copied from the F25-08 companion. Nothing was timed.
- **No producer or solver was run.** Only the pinned answer checkers were run, on temporary copies.

Reproduce from the repository root: `python3 -B -m experiments.claude_g26_07_serial_restore`.
