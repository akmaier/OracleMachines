# F25-03 — The witness file versus complete evidence for a timed call

Task (todo.md F25-03): for each of the 215 chosen calls, identify the input, model, certificate and external proof roles that apply. List which digests the original log contains, which are supplied later, and whether an exit was recorded. Compare with all 282 positions and the December 24 checks. Reject a certificate-only claim when the proof is external.

Script: [`experiments/claude_f25_03_call_evidence.py`](../../experiments/claude_f25_03_call_evidence.py), base `d5e75f9cd`. It runs in about 2 s, and two serial runs gave byte-identical outputs. F25-01's module is imported unchanged; its sha256 is pinned.

**Outputs**, in `experiments/results/f25-03-call-evidence/`:

| File | sha256 | Holds |
|---|---|---|
| [`call_evidence.csv`](../../experiments/results/f25-03-call-evidence/call_evidence.csv) | `04a11696…` | one row per position (282, the 215 chosen first). For each role: its status, its digest, which digests the log holds and which come later, the exit, the proof file name, and whether the witness names the input. |
| [`call_evidence.json`](../../experiments/results/f25-03-call-evidence/call_evidence.json) | `eaf31e59…` | pins, counts for the chosen calls and for all 282, the comparison with December 24, the claims and the controls |

**Inputs**, each pinned by full sha256:

- F25-01's `digest_columns.csv` and module;
- E25-05's `positions.csv` and `timing_companion.csv`;
- the C25-07 manifest;
- E25-01's `members.tsv`;
- the Dec 23 evening review's retained records;
- the Dec 24 evening and midnight audits.

## Roles and how a log fixes them

The selected set gives the roles that each chosen call needs:

| Roles | Chosen calls |
|---|---:|
| cnf + `model.json` | 123 |
| cnf + `cert.json` (no external proof) | 40 |
| cnf + `cert.json` + external `rup` | 52 |

All 304 witness files (models and certificates) were read from their deposits and rehashed: the 300 selected ones and the four K20-21 certificates of different sets. Every one holds `cnf_sha256` equal to its input.

**Proof fields.** Of the 131 selected certificates:

- **66 external:** name an external proof by file name only (`"proof": "00054.rup"`, `oracle-cert-1`, kind `rup`). In each selected set, `rup` is a role exactly when the certificate names one, and no certificate contains its proof's digest.
- **17 inline:** carry the proof itself (`oracle-cert-13`).
- **48 no proof field.**

Twelve untimed sets (random3) have only cnf + `rup` and no witness file.

A role is **fixed by the log** when:

- **logged:** the row holds the role's full digest (F25-01's columns);
- **via witness:** for the input only, the log holds a witness digest, and that witness file records the input digest.

Otherwise its digest is **later only**, supplied by the retained record of that run and tag, or **not identified**, when there is no retained record. A 16-hex K20-21 name is a prefix, not a digest. An external proof is never fixed by any log.

## The 215 chosen calls

| Evidence in the call's own log | SAT | UNSAT | Calls |
|---|---:|---:|---:|
| Complete: every required role fixed (K20-21 model logged, input via the model) | 2 | 0 | 2 |
| Witness logged, external proof later only (K20-21 certificates) | 0 | 2 | 2 |
| Input only (`$.sha256`: D17-01 02807 and 02903, R19-02 02401) | 3 | 0 | 3 |
| No role | 118 | 90 | 208 |
| **Total** | **123** | **92** | **215** |

By role:

| Role | Logged | Via witness | Later only |
|---|---:|---:|---:|
| Input | 3 | 4 | 208 |
| Witness | 4 | — | 211 |
| External proof (52) | 0 | — | 52 |

No chosen call has an exit record.

**What the log fixes and what comes later.** The two complete calls are the SAT originals `abd18d3c…` and `4779d39e…` (K20-21 `$.rows[0]` and `$.rows[2]`): the log fixes their model, and the model fixes the input. For the two certificate calls (`a2e7b373…`, `992c071e…`), the log fixes the certificate and, through it, the input. The proofs `…_0.rup` are named only by file name. Their digests come from the later retained record.

## All 282 positions

| Evidence in the log | exact | same run, other tag | other run, equal bytes | different set | unsupported | Total |
|---|---:|---:|---:|---:|---:|---:|
| Complete | 2 | 4 | 0 | 0 | 0 | 6 |
| Witness logged, external proof later | 2 | 0 | 0 | 4 | 0 | 6 |
| Input only | 3 | 6 | 0 | 0 | 5 | 14 |
| No role | 206 | 8 | 15 | 2 | 25 | 256 |

**Exits.** Only the five unsupported K20-20 rows record one. Their input is fixed by the nested digest, but no record from that run identifies their model.

**Unidentified rows.** The 25 T19-23 rows identify neither role.

**The six complete positions.** These are the six K20-21 SAT rows on the same two inputs.

### Comparison with the December 24 checks

All are asserted equal:

| December 24 figure | Value | Here |
|---|---|---|
| Midnight `logged_digest_calls` | SAT 6, UNSAT 6 | 12 positions with a logged witness |
| Midnight `logged_digest_inputs` | SAT 2, UNSAT 2 | 4 originals, the same with chosen calls only |
| Evening `qualifying_digest_rows` | D17-01 8, K20-20 5, R19-02 1 | 14 positions with a logged input |
| Evening timed 215, qualifying calls only, producing row | SAT 6, UNSAT 0 | 6 SAT originals with a logged input (02401, 02583, 02807, 02871, 02895, 02903) |
| Midnight `unindexed` | 30 | 30 positions without a retained record |
| Midnight `serial_in_selection` | SAT 9, UNSAT 7 | the 16 chosen calls outside K20-22 |
| Midnight `timed` | SAT 123, UNSAT 92 | the 215 chosen calls |

## Claims and controls

One rule judges a completeness claim: a call's evidence is complete in its log only if every required role is fixed by the log.

| Claim or control | Position | Result |
|---|---|---|
| "The certificate identifies the complete evidence" for chosen call `992c071e…` | K20-21 `$.rows[3]` | **rejected**: the certificate names external proof `992c071e4b8fe218_0.rup`, and the log has no proof digest |
| The same claim for chosen call `a2e7b373…` | K20-21 `$.rows[1]` | **rejected**: external proof `a2e7b37318bada8d_0.rup` |
| Disposable copy of the K20-22 log, with the selected certificate digest added to 00551 (no external proof) | `$.y2018.rows[105]` | accepted: complete in log (positive control) |
| The same for 00054 (certificate names `00054.rup`) | `$.y2018.rows[18]` | **rejected**: external proof, no proof digest |
| Copy of `992c071e…`'s certificate with its `proof` field removed | K20-21 `$.rows[3]` | **rejected**: the edited file (`6339b030…`) is not the file whose digest the log holds (`1af6505e…`) |

The two added digests pass F25-01's validator unchanged, so these controls test the completeness rule, not a digest check.

## Limits

- **A fixed digest identifies bytes, not use.** It does not show that the retained file was the one used during the call.
- **External proofs.** For the 52 chosen calls with an external proof, and the four different-set certificates, the proof bytes are tied to the call only by later records.
- **No new runs.** No solver, producer or checker was run.

Reproduce from the repository root: `python3 -m experiments.claude_f25_03_call_evidence`.
