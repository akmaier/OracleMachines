# D20-03 — all eight successful D17-01 repeats produced witness bytes exactly equal to the December 17 archive's (sha256 of the exact bytes; 4 × 02807 v7k25, 4 × 02903 v7k25). D17-02's and S19-02's witnesses for the same pairs are byte-identical as well

Task (todo.md D20-03): check whether any D17-01 repeat used the same witness bytes as the December 17 archive. For each of the eight successful calls report exact match, different bytes, or unverifiable. Never infer identity from the CNF digest alone.

## Method (`experiments/claude_d20_03_witness_identity.py`; read-only, nothing re-executed)

**Calls.** The 8 calls recorded as certified in `experiments/results/d17-01-ag1-repeats/runs.jsonl`.

**Comparison per call.**

- **Repeat witness:** the file the worker left, `SCRATCH/d1701/certs/<id>_p<pair>_<arm>.model.json`. Each call has its own tag; the files were written 19 Dec 10:50–10:53 and are not reused by any other task.
- **Archive witness:** `experiments/results/cnf-opus-dec17-review/evidence/<source sha256>_<arm>.model.json.gz`, decompressed. The source sha256 only **selects** which archive file to compare; identity is decided by the sha256 of the exact witness bytes.

**Preservation.** The repeat files are also preserved content-addressed in `archive/d20-01/objects/` (local, untracked).

## Results

| Source | Arm | Pair (position) | Route | Worker CPU | Repeat witness sha256 | Archive witness sha256 | Outcome |
|---|---|---|---|---|---|---|---|
| 02807 (wphp_bubble_sat_4_64) | v7k25 | 0 (B second) | matching_model | 4.808 s | d6cdb32cdca5… | d6cdb32cdca5… | **exact match** |
| 02807 | v7k25 | 1 (B first) | matching_model | 4.715 s | d6cdb32cdca5… | d6cdb32cdca5… | **exact match** |
| 02807 | v7k25 | 2 | matching_model | 4.660 s | d6cdb32cdca5… | d6cdb32cdca5… | **exact match** |
| 02807 | v7k25 | 3 | matching_model | 4.616 s | d6cdb32cdca5… | d6cdb32cdca5… | **exact match** |
| 02903 (wphp_adder_sat_4_64) | v7k25 | 0 | matching_model | 5.542 s | 5a7f5a916720… | 5a7f5a916720… | **exact match** |
| 02903 | v7k25 | 1 | matching_model | 5.705 s | 5a7f5a916720… | 5a7f5a916720… | **exact match** |
| 02903 | v7k25 | 2 | matching_model | 5.807 s | 5a7f5a916720… | 5a7f5a916720… | **exact match** |
| 02903 | v7k25 | 3 | matching_model | 5.562 s | 5a7f5a916720… | 5a7f5a916720… | **exact match** |

The archive files compared were `1eff9688…_v7k25.model.json.gz` (02807) and `13392f92…_v7k25.model.json.gz` (02903).

**8 / 8 exact match. 0 different bytes, 0 unverifiable.**

**Cross-run note** (from D20-01's inventory, same exact-byte criterion): D17-02's and S19-02's v7k25 witnesses for 02807 and 02903 have the same sha256 (d6cdb32cdca5… / 5a7f5a916720…). The matching_model route is deterministic on these sources: every call that succeeded, on December 17, December 19 (D17-01, D17-02) and December 20 (S19-02), wrote the same model bytes. Only whether the call finished within the clock varied with load.

**Answer.** Yes: every successful D17-01 repeat reproduced the December 17 archive's witness byte for byte. A repeat therefore adds independent timing evidence, but no new witness. The decisions rest on two distinct model files, one per source.

Results: `experiments/results/d20-03-witness-identity/run.json`.
