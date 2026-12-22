# K22-02 · Positive and negative controls reconciled per checker

Opus (Claude Opus 5.5), 2026-12-22. Base `2cfc3e961`. Read-only accounting over K22-01's full captures and J22-10's stored records. No verifier or solver ran.

```sh
python3 -m experiments.claude_k22_02_control_reconcile     # < 1 s; a rerun is byte-identical
```

Output: [`reconcile.json`](../../experiments/results/k22-02-control-reconcile/reconcile.json), sha256 `c63d5981…`. It holds the per-copy table, the per-checker causes, and every case where a stored record does not decide.

## Rules

Calls are counted separately for the two checkers:
- **model:** H22-11's `MODEL` one-liner around `verify_model`;
- **certificate:** `verify_certificate_v11.py`.

Each negative gets exactly one cause, decided from K22-01's full capture:

| Cause | Rule |
|---|---|
| wrapper failure | H22-11's `check` stopped before any verifier call, so no record exists |
| unavailable checker | the verifier could not load: `ModuleNotFoundError` / `ImportError`, or its script is absent (exit 2) |
| missing proof | the verifier ran and stopped with `FileNotFoundError` on an absent `.rup` |
| digest mismatch | an explicit rejection (K22-01's strict parser) with reason `cnf hash mismatch` |
| explicit invalid proof | an explicit rejection with any other reason |

The two totals:
- **Raw total:** H22-11's count of negatives that were not accepted (its `ok` flag).
- **Defensible total:** explicit rejections where the same witness's positive replay was accepted by the same checker in the same copy.

## Per copy and checker

Each cell gives positives accepted, then raw / defensible negatives, then the causes.

| Copy | Model | Certificate |
|---|---|---|
| full copy | 1/1 · 3 / **3** · digest mismatch 3 | 3/3 · 12 / **9** · digest mismatch 9, missing proof 3 |
| without `verify_model.py` | 0/1 · 3 / **0** · unavailable 3 | 0/3 · 12 / **0** · unavailable 12 |
| without `verify_certificate.py`, v4, v6, v7, v8, v9, v10 or v11 (8 copies, identical) | 1/1 · 3 / **3** · digest mismatch 3 | 0/3 · 12 / **0** · unavailable 12 |
| without the H22-11 or D21-14 module, `deposit.json`, `bundles.tar.gz`, X253's or AJ5's `run.jsonl` (6 copies) | wrapper failure | wrapper failure |

The certificate chain also imports `verify_model`. So removing `verify_model.py` disables both checkers.

| Totals | Raw | Defensible |
|---|---:|---:|
| Full copy | 15 | **12** (3 model + 9 certificate) |
| 9 completed omission copies | 135 | **24** |
| model | 27 | 24 |
| certificate | 108 | **0** |

**Unavailable checkers:** across the completed copies, 111 negatives (108 certificate, 3 model) were counted as passing while their checker could not load. In each of those copies the same checker's positive also failed. So no negative counted here was defensible while its positive failed, and none was undefensible while its positive worked.

**Missing proofs:** the 3 omitted-proof controls in the full copy are missing-proof failures, not rejections. Their positives are accepted.

**Explicit invalid proofs:** **0** in every copy. All 36 explicit rejections are digest mismatches. `verify_certificate.verify` and `verify_model.verify` compare the source digest before they read the proof or the assignment. So no control here tests whether a checker rejects a logically invalid proof on its own bound source.

## Stored records against the full capture

The same cause rules were applied to J22-10's stored records, which keep the last stdout line and a 100-character stderr tail:
- **138 of 150:** the stored record gives the same cause as the full capture.
- **12:** the stored record cannot decide. These are the `verify_certificate_v11.py` omission copy's 12 certificate negatives. Their tail keeps only `…/verify_certificate_v11.py': [Errno 2] No such file or directory`, and the interpreter's `can't open file` prefix is cut off. J22-10 inferred "checker unavailable" from the `.py` path, but the tail alone does not show which process reported it.

## What the stored records cannot establish

- **Whether a rejection was the only stdout line.** J22-10 keeps only the last line, so the 36 digest-mismatch rejections are consistent but unconfirmed without K22-01's full capture.
- **The cause of a failure whose stderr tail lost the exception name or interpreter message.** These are the 12 cases above.
- **That a positive and a negative ran against the same checker files.** H22-11 and I22-11 record no checker path or digest per call. The pairing here rests on the copy layout that J22-10 and K22-01 rebuilt.
- **Rejection of a logically invalid proof.** No control supplies one.
- **Diagnostics for I22-11's original run.** I22-11 stored only outcome classes and changed-control counts per omission.

## Limits

- **One deposit only.** The accounting covers only the 16 copies and the 4 deposited witnesses of G22-11's deposit, as H22-11 checks them.
- **Built on K22-01's captures.** The causes depend on K22-01's single run on this host. A different interpreter could word its messages differently.
