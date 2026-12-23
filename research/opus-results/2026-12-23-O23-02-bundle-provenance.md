# O23-02 · Provenance of the 220 distinct file combinations

Opus (Claude Opus 5.5), 2026-12-23. Base `42bdc5a87`.

**Inputs, all read only:**
- the evening audit's ledger: 252 checked entries;
- N23-09's records, resolved to their log positions with M23-07's `resolve`;
- I22-05's index: roles and every recorded deposit location;
- the per-call file records:
  - E21-01's index for K20-22 and K20-21;
  - D20-05's units for D17-01, D17-02, R19-02 and S19-02;
- the deposits themselves.

No checker or solver is run.

```sh
python3 -m experiments.claude_o23_02_bundle_provenance     # about 2 s; a rerun is byte-identical
```

Output: [`provenance.json`](../../experiments/results/o23-02-bundle-provenance/provenance.json), sha256 `83fc4c6f…`. It holds:
- for each entry: its log position, required roles, its own per-call record and every location, rehashed;
- for each bundle: its class and the union of its locations;
- for each source: its class.

## Reconciling the 252 entries

| Check | Result |
|---|---|
| Required roles per entry (cnf; model.json or cert.json; rup when the certificate names a proof file) equal the index roles | 252 / 252 |
| Index digests equal the ledger's hashes, and the witness's `cnf_sha256` equals the cnf | 252 / 252 |
| Distinct log positions (recorded calls) | **252** |
| Entries with their own per-call file record | **252** (8 D17-01 records cover the model only; D20-03 recorded no cnf per call) |
| Per-call record digests equal to the bundle | 252 / 252 |
| Recorded locations rehashed | 1,023 location references; **0 inconsistent** |

## Three counts that are not the same

| Count | Value | What it counts |
|---|---:|---|
| recorded calls (log positions) | **252** | executions with a qualifying timing row and an index entry |
| distinct bundles (distinct bytes) | **220** | different byte evidence; 206 used by one call, 14 by several |
| checker replays in the evening audit | **252** | one per entry, so 32 replays re-checked bytes already checked |
| distinct originals | **215** | |

**A replay count is not an execution count, and equal bytes are not one execution.** All 46 calls that share bundles have their own per-call file record. Each therefore wrote its own files, and those files are byte-identical.

## Repeats: 14 bundles, 46 calls

Every shared bundle is a **repeat**: separate recorded calls, each with its own per-call file of the same bytes. None is a shared bundle without a per-call record.

| Repeat group | Groups | Calls |
|---|---:|---:|
| S19-02 arms of one run (v7k23 / v7k23t / v7k25) | 7 | 19 |
| K20-21 runs 0–2 of one input (models `746721…`, `f551d1…`) | 2 | 6 |
| across runs: D17-02 and S19-02 | 3 | 9 |
| across runs: D17-01 (4 pairs), D17-02 and S19-02, on 02807 and 02903 | 2 | 12 |

Binding of the digests in these calls:
- **K20-21:** each run's model digest was witnessed at execution and is also in its log row. These are **three executions with identical outputs**.
- **D17-01, D17-02, S19-02 (per-call files hashed by D20-01, D20-03 after the call):** each call left its own file under its own tag. D20-03 found the D17-01 files unreused by any other task. The identical bytes come from deterministic producers. D20-01 already noted that two D17-02 timeouts wrote the same certificate as the accepted call.

## Aliases: one set of bytes under several locations

| Role | Bundles with one location | Bundles with several (aliases) |
|---|---:|---:|
| cnf | 15 | **205** |
| model.json | 10 | **114** |
| cert.json | 12 | **84** |
| rup | 0 | **56** |

| Location kind | References |
|---|---:|
| archive member named by digest | 996 |
| file named by digest (gzip, `cnf-opus-dec17-review/evidence`) | 25 |
| archive member named by input id (`02582.cnf` in the Dec 14 source archive) | 2 |

Deposit sets per entry:
- D21-05 and E21-01: 198 entries (K20-22);
- D21-01 only: 26;
- Dec 17 evidence only: 12;
- D21-01 and E21-01: 9;
- E21-01 only: 4;
- Dec 14 and D21-01: 2;
- Dec 17 and D21-01: 1.

**Every alias rehashes to its digest. There are no inconsistent bytes.**

## Same source, different evidence: 3 sources

| Source | Calls | Bundles | Role that differs | What differs |
|---|---:|---:|---|---|
| `92c5ef9a…` (02583) | 4 | 2 | model.json | **two different models:** S19-02 v7k23 and v7k23t give `49bc558f…`; D17-02 and S19-02 v7k25 give `8bfcc530…` |
| `992c071e…` | 3 | 3 | cert.json only | the three K20-21 certificates differ **only in the proof file name** (`…_0.rup`, `_1`, `_2`); the rup bytes `7e133426…` are identical |
| `a2e7b373…` | 3 | 3 | cert.json only | the same: certificates differ only in the call-tagged proof name; rup `ef9ffc61…` is identical |

**Only 02583 has substantively different evidence:** two arms produced different satisfying assignments. In the two K20-21 cases, the distinct certificate digests come from the call tag embedded in the proof name. The proof itself, which is the part that carries the UNSAT argument, is the same bytes in all three runs.

So of the 220 distinct bundles, 4 differ from another bundle for the same input only by that name. This is the naming that O23-01 identified: a certificate names its proof file by name, not by digest.

## Impact on original counts

None. All 215 originals keep their evidence: 123 SAT, 92 UNSAT. This row reclassifies the 252 entries; it adds and removes no credit.

## Limits

- **Per-call files were hashed after the call for every role except K20-21's witnesses**, which were digested at execution, and the original cnf digests, which were fixed before the call. A file overwritten between the call and D20's inventory would be invisible.
- **D17-01's per-call records hold only the model.** Its cnf is bound by the original digest, not by a per-call copy.
- **The 30 T19-23 and K20-20 repeats without an index entry are not part of the 252.** That is O23-04's scope.
