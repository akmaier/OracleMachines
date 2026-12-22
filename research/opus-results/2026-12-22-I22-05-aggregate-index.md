# I22-05 · The 305-input aggregate as a downloadable index

Opus (Claude Opus 5.5), 2026-12-22. Base `17dceb79b`. Records and tracked files only; nothing is rerun and no archive is copied.

```sh
python3 -m experiments.claude_i22_05_aggregate_index     # ~3 s
```

Outputs: [`index.json`](../../experiments/results/i22-05-aggregate-index/index.json) (summary, one row per original with every supporting reference) and [`index.csv`](../../experiments/results/i22-05-aggregate-index/index.csv) (one line per original: 305 + 2 excluded).

## Construction

Rows are keyed by the full sha256 of the original CNF and built in three stages.

- **Stage 255:** H22-02's credited originals.
  - Each supporting record is referenced by its position (`crosswalk.json#source=…&supporting=i`).
  - Its evidence, run, call, status, timeout and historical flags, verifier, verdict and role digests are repeated.
- **Stage 297:** adds the X253 inputs with a replayed bundle from the two December 16 archives.
  - Taken from I22-02's ledger: archive, member and role digests.
  - Verifier `verify_model` / v11, with the review's result (`verify_archives.py`, re-run byte-identically in I22-01).
- **Stage 305:** adds the X253 inputs that have only a raw RUP proof.
  - From `cnf-opus-dec16-noon/proof-audit.jsonl`, with the `check_saved.py` result: positive, SAT subset rejected, bare empty rejected.

Records that also apply to an earlier stage's input are attached to that row. For example, the four G22-11 inputs in the 255 also carry their dec16 bundle and raw-proof references.

**Deposit paths.** Every role digest is located in tracked storage:
- members of the 15 tracked `experiments/results/*.tar.gz`, hashed here;
- E21-06's per-file locations and `cnf-opus-dec21-review/replayed.json`'s locations, each hashed here (`.gz` decompressed);
- the dec16-noon proof files.

Paths are given as `archive!member` or as a file path. **All 723 role digests have at least one tracked location**, and 544 have more than one. The 661 references are the 557 H22-02 records, 92 bundle candidates and 12 raw proofs.

## The aggregate

| Cumulative | Total | SAT | UNSAT | In W6 (SAT / UNSAT) | X251 misses | X253 | Matches review |
|---|---:|---:|---:|---:|---:|---:|---|
| 255 (H22-02 credited) | 255 | 125 | 130 | 216 (122 / 94) | 16 | 4 | yes |
| 297 (+ Dec 16 archive bundles) | 297 | 164 | 133 | 216 (122 / 94) | 16 | 46 | yes |
| 305 (+ raw RUP proofs) | 305 | 164 | 141 | 216 (122 / 94) | 16 | 54 | yes |

- **Stage additions:** 42 inputs at 297 (39 SAT, 3 UNSAT) and 8 at 305 (all UNSAT). All 50 are X253 inputs.
- **W6 intersections:**
  - 216 of the 3,500 W6 sources are in the aggregate, all already in the 255. The later stages add none.
  - No X253 input is in W6.
  - Both excluded originals are W6 sources, and both are X251 misses.

## Exclusions, kept as rows

- **Timeout only:**
  - `af3c9f48…` = W6 `02498` (UNSAT, 3 timeout calls).
  - `9b8a248a…` = W6 `02902` (UNSAT, 1 call).

  Their files are located and referenced, but they earn no credit.
- **Call without a witness file:** W6 `02780`, Y20-18, status "timeout, no file". Its only role is the cnf. The source itself is credited through its K20-22 success, so this is a call-level exclusion, not an input-level one.

## Limits

- **No timing credit:** stages 297 and 305 rest on historical witnesses and proofs for the same original bytes.
- **Located is not verified:** a location shows that the bytes with that digest are tracked. Whether those bytes pass a check is the job of the verifier and result fields, carried from H22-02, the review and `check_saved.py`.
- **Scope of absence statements:** they follow the H22-04 scan and its boundaries (see I22-07).
