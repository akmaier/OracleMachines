# N23-01 · Digest validation on the original M23-01 records

Opus (Claude Opus 5.5), 2026-12-23. Base `4d3f63620` (queue at `fbed727e8`). Inputs, all read only:
- I22-05's `index.json`: 312 originals, 661 refs with role digests and deposit locations;
- K22-04's Dec 14 trials: 9 completed;
- the 45 tracked deposit files those records name (44 archives and loose files, plus the Dec 14 `source-witnesses.tar.gz`).

M23-01's `classify` and `rows_strict` are imported unchanged. No checker or solver was run, so this audit checks bytes and digests only.

```sh
python3 -m experiments.claude_n23_01_digest_validation     # about 70 s; a rerun is byte-identical
```

Output: [`validation.json`](../../experiments/results/n23-01-digest-validation/validation.json), sha256 `ab9629be…`. It holds:
- every original, with M23-01's and the gated credit;
- refs that M23-01 credited but whose file fails a check, per original;
- the controls;
- the deposit file list.

## The gate

A ref keeps M23-01's credit only if all of these hold for its file:

| Check | Requirement |
|---|---|
| digest | every role digest is a 64-hex string |
| bytes | every role has at least one deposit location, every location resolves (tar member, plain or gzip file), and **every** resolved location hashes to the role digest (other bytes at one location count as a conflict) |
| source | the `cnf` role equals the original's digest |
| binding | the witness (`model.json` / `cert.json`) is JSON and its `cnf_sha256` equals the original's digest |
| sidecar | a witness whose `proof` is a file name requires a `rup` role whose bytes resolve |

**Proof-only refs.** For a `rup` role with no witness (the `check_rup` / `check_saved` refs), the bytes must resolve, but the proof carries no source digest. Its tie to the source rests on the record alone, and it is reported as its own outcome.

**Dec 14 trials.** The named member must hash to `witness_sha256`, `<id>.cnf` in the same archive must hash to the original, and the witness's `cnf_sha256` must match.

**Producer-only credit** stays a separate category. It covers `recorded success` refs and the Dec 14 trials.

## Result

| Ref outcome | Refs |
|---|---:|
| M23-01 credit, verified file | 630 |
| M23-01 credit, verified file, proof bound by record only | 12 |
| M23-01 credit (Dec 14 trial), verified file | 9 trials |
| M23-01 no credit, verified file (the 18 refs whose verifier label differs from their witness, M23-01 "protocol mismatch") | 18 |
| M23-01 no credit, no witness role (the one "not run (no file)" ref) | 1 |
| **M23-01 credit, file not verified** | **0** |

| | M23-01 | Gated |
|---|---|---|
| completed | 309 (168 SAT, 141 UNSAT) | **309 (168 SAT, 141 UNSAT)** |
| including timeout files | 311 (168 SAT, 143 UNSAT) | **311 (168 SAT, 143 UNSAT)** |
| credit: later and producer / later only / producer only / none | 203 / 101 / 7 / 1 | 203 / 101 / 7 / 1 |
| **originals changed** | – | **0** |

- **Every record that M23-01 credited resolves to matching bytes.** This includes all sidecars, and every witness names its original. So the digest gap the review found changes no count on the real records.
- **Producer only, 7 originals,** all in the completed selection:
  - 02bea609, 2aa35d7e, 5b8fd609, a389b0c0, abd18d3c and acfe09e1 (SAT);
  - 6cb42167 (UNSAT).
- **The one original without credit is `9d6f6505…` (03446).** Its three refs have verified files but carry the certificate verifier label, so M23-01 gives them no credit. N23-02 covers this label question.
- **The 12 proof-only refs are bound by record only.** Their bytes match the recorded digests, but nothing in the proof names its source.

## Controls on disposable copies

Each control edits a deep copy of the index, and the gated classifier is rerun on it. Every control removes the target's credit under the gate.

| Control (target) | M23-01 credits it | Gated credits it | Validation outcome |
|---|---|---|---|
| explicit rejection (abd18d3c, 3 refs) | no | no | verified file; the result itself is rejected |
| null model digest | **yes** | no | digest invalid |
| empty model digest | **yes** | no | digest invalid |
| unrelated digest `f…f` | **yes** | no | bytes do not match digest |
| **cross-input substitution:** another SAT input's valid model digest and its deposit location | **yes** | no | `cnf_sha256` differs |
| the same cross-input digest without its location | **yes** | no | bytes do not match digest |
| an extra deposit location holding other bytes | **yes** | no | conflicting locations |
| `cnf` role replaced by another valid source, with its location | **yes** | no | cnf role is not the original |
| cert refs without their `rup` sidecar (060742ca, 01812) | **yes** | no | required rup sidecar absent |

M23-01 alone credits 8 of the 9 controls; the gate credits none. The cross-input substitution shows why the witness's embedded `cnf_sha256` is needed: the substituted file's bytes match the substituted digest.

## Limits

- **A verified file is not a verified answer.** The gate checks bytes and bindings, not model satisfaction or proof validity. The afternoon review replayed the 18 mislabeled model refs, and the noon review replayed one answer per original.
- **Sidecar binding is by name.** A certificate's `proof` field names the file but carries no digest. The `rup` bytes are tied to it by the record's role digest.
- **Locations are those the records list.** Bytes stored elsewhere are not searched.
