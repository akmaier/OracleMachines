# M23-09 · The 26 reported successes on five X251 misses

Opus (Claude Opus 5.5), 2026-12-23. Base `201eab4cb`. L22-05's `trace.json` gives the 26 success records and the 22 misses, read only.

Each record is re-read from its file at the stored locator, and every reported arm's result, route, CPU and checker fields are taken. Named artifacts are searched in the tracked tree at the base. Nothing was run.

```sh
python3 -m experiments.claude_m23_09_success_trace     # about 3 min (one git grep at the base); a rerun is byte-identical
```

Output: [`trace.json`](../../experiments/results/m23-09-success-trace/trace.json), sha256 `8baffa2a…`. It holds the 26 records with per-arm readings and identity, the named artifacts, the per-input summary and the 17 other misses.

## Exact digest and earliest report

All 26 records carry the input's full sha256, so none was matched by id or name alone.

| W6 | Name | Records | Earliest report by exact digest |
|---|---|---:|---|
| 02186 | random_200_2 | 1 | AB8 complement (`2dbad9f32`, Dec 14) |
| 02535 | wphp_subset_sat_5_4 | 19 | **X1 one clock** (`a2efe4f84`, Dec 10) |
| 03116 | exact4_sat_renamed_84 | 2 | Y4 complement (`de9efbfd6`, Dec 13) |
| 03201 | complete_q5_11 | 2 | Y4 complement (Dec 13) |
| 03231 | complete_q5_renamed_11 | 2 | Y4 complement (Dec 13) |

## Copies against independent executions

The records of each input are ordered by first commit. An arm counts as a **copy** when its CPU reading equals an earlier record's arm, with a compatible result and an equal or missing route. The arm name may differ.

| | Arms |
|---|---:|
| independent executions (own CPU reading) | **40** |
| copy | **1**: D21-10's `x238_v7k18a` (9.987 s, "certified (correct)") copies X238's `v7k18a` |
| no CPU reading, so it cannot be told apart | **1**: Y3's identity join for 02535 (`result: certified`, no CPU) |

| W6 | Success arms | Independent | Copy | Over 10 s |
|---|---:|---:|---:|---|
| 02186 | 1 | 1 | 0 | AB8 `cdcl` refuted at 42.0 s (offline run) |
| 02535 | 32 | 30 | 1 | X255 `v7k17` certified at **10.014 s** |
| 03116 | 5 | 5 | 0 | AB8 `probsat` model at 56.78 s (offline); AB8 `cdcl` at 6.25 s; Y4 `cdcl` 6.893, `pair` 1.398 and `ref` 6.675 s |
| 03201 | 2 | 2 | 0 | Y4 `ref` at 18.975 s; AB8 `cdcl` refuted at 6.02 s, with check 5.43 |
| 03231 | 2 | 2 | 0 | Y4 `ref` at 19.113 s; AB8 `cdcl` refuted at 6.01 s, with check 6.73 |

**02535** has 30 independent certified executions across 17 records, from X1 (Dec 10) to X260 (Dec 22), mostly by `cdcl` at 8.6 to 10.0 s:
- AA1;
- X1 (three rows);
- the W6 tables X149, X171, X175, X194, X201, X214, X232, X238 (two), X248, X255 and X260;
- X191.

Several readings are near the clock, and X255's `v7k17` exceeds it.

## Named artifacts against stored files

| Record | Field | Named | Stored? |
|---|---|---|---|
| X191 tree decline (02535) | `v7j.artifact_sha256`, `v7jf.artifact_sha256` | `f3b99a52…` (both arms name the same digest) | **named only**: mentioned only in X191's own row; bytes not located (L22-05) |
| Y3 identity join (02535) | `artifact` | `w6/certs_x105/02535__x105.cert.json` | **named only**: path not in the tracked tree |

No other success record names a witness. **None of the 26 has a stored witness file.** AB8's refutations record lines and check CPU but no proof file. M23-08 covers the AH3 proofs for 02186, 03201 and 03231, which are separate offline runs.

## The other misses

The other 17 misses keep their L22-05 strongest class:
- 5 with an offline label only;
- 12 with timeout records only.

With the five above, the 22 misses split as 5 reported success, 5 offline label and 12 timeout, as before.

## Limits

- **Copy detection relies on CPU readings.** Two executions with identical CPU to the millisecond would be merged. One without a CPU reading cannot be placed.
- **Stored means in the tracked tree or located by L22-05.** No host files are used.
