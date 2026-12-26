# J26-01 — Both endpoints of each selected pair, from raw observations

Task (todo.md J26-01): reconstruct the log, section, source digest, pair and two positions from raw observations. Check 02401, 02807 and 02903. Reject the line 2 to 3 swap, a copied cost and a wrong arm. Preserve the separate counts of 24 and 36.

**Module and base.** [`experiments/claude_j26_01_pair_endpoints.py`](../../experiments/claude_j26_01_pair_endpoints.py) (`142cfd68…`), base `62e8e2ebf`. It runs in about 1 s. Two runs gave byte-identical outputs.

**What it reads.**

- **The I26-07 tables:** `coverage.csv` and `outside_312.csv`, pinned by sha256, and `tables.json`. These are read only and stay frozen.
- **The reference,** rebuilt on every run from the eight history-pinned logs. It uses I26-01 `history` and `census` and I26-04 `raw_rows` and `check`, imported unchanged with their sha256 pinned.
- **Also:** the U24-08 archive, the AS9 manifest and the Q24-08 reconcile, each pinned.

## What is checked per row

This applies to every coverage row whose comparison names another position: 3 rows labelled "paired, same run" and 9 labelled "other arm, same log (unpaired)".

| Endpoint | Must hold against the raw rows |
|---|---|
| **timing** | `timing_call` is a position of the eight logs. Its digest is the row's `source`, and the archive maps that digest to the row's `id`. It is a fit row. Printed clock + checker, added as decimals, equals `timing_clock_plus_checker`. Its log is listed in `timing_logs`. |
| **comparator** | The position in `comparison_observation` is in the same log, section and digest. The printed arm equals the raw arm and differs from the timing arm. The outcome text is rendered from the raw row: a timeout keeps the placeholder wording, and a certified row prints its own clock. |
| **pair** | "paired, same run" holds exactly when both raw rows print the same pair index under one (log, section, digest), and that raw pair consists of exactly these two rows. In the other direction, every selected timing call that prints a pair index must be shown as paired with its partner. |

**Copied comparisons.** The four "copied into the row (other run)" observations (4779d39e, 992c071e, a2e7b373, abd18d3c) name no position in the eight logs. They are listed and left to J26-05.

## Result: the three selected pairs

| Original | Log | Pair | Timing endpoint | Comparator endpoint |
|---|---|:---:|---|---|
| 02401 (SAT) | `r19-02-low-load/runs.jsonl` | 0 (AB) | line 1, v7k23, slot 0: 4.845 + 0.057 = **4.902** | line 2, v7k25, slot 1: timeout (placeholder, no time) |
| 02807 (SAT) | `d17-01-ag1-repeats/runs.jsonl` | 0 | line 10, v7k25: **5.405** | line 9, v7k23: timeout (placeholder, no time) |
| 02903 (SAT) | `d17-01-ag1-repeats/runs.jsonl` | 0 | line 26, v7k25: 5.542 + 0.882 = **6.424** | line 25, v7k23: timeout (placeholder, no time) |

**All three verified.** In each case both raw rows carry pair index 0 under the same (log, section, digest), and the raw pair has exactly these two rows. **The nine unpaired rows also verify:** 02582, 02583, 02774, 02776, 02830, 02871, 02895, 02910 and 03446. Each comparator is in the same log and on the same digest, has a different arm and has the printed outcome. Neither endpoint prints a pair index. No selected timing call that prints a pair index is shown unpaired.

Per-row records are in [`endpoints.csv`](../../experiments/results/j26-01-pair-endpoints/endpoints.csv) (`30394a14…`).

## Pair counts, kept separate

From the raw rows, the module finds **24 explicit pairs on checked originals** and **36 on the 12 AS9 inputs outside the 312**, 60 in all. Every per-input `explicit_pairs` value agrees with the raw count, in both `coverage.csv` and `outside_312.csv`. Each table's total agrees for its own population, and so does `tables.json` `explicit_pairs_on_312`.

All 60 raw pairs, with both positions, arms, slots, classes and costs, are in [`pairs.json`](../../experiments/results/j26-01-pair-endpoints/pairs.json) (`e3029d64…`). The 24 checked pairs are listed first.

## Controls on temporary copies

Each case copies the whole I26-07 directory, applies the edit and runs the check on the copy. The real directory was hashed before and after and did not change. See [`controls.json`](../../experiments/results/j26-01-pair-endpoints/controls.json) (`56823289…`).

| Case | Result | First reason |
|---|:---:|---|
| unchanged copy | pass | — |
| **02401 partner moved from R19-02 line 2 to line 3** (same input, arm and timeout) | reject | labelled paired, but raw pair indices differ: line 1 pair 0, line 3 pair 1 |
| **02401 cost 4.902 changed to 14.902** | reject | `timing_clock_plus_checker '14.902'; raw 4.845 + 0.057 = 4.902` |
| **copied cost:** 02401's timeout comparator given its selected clock (`certified 4.845`) | reject | the raw line 2 row gives the timeout placeholder |
| **copied cost:** 02582's unpaired certified comparator given the selected clock 5.947 | reject | the raw `s19-02-quiet` line 5 row gives `certified 6.972` |
| **wrong arm:** 02807 comparator printed as v7k25 | reject | `comparator arm 'v7k25'`; the raw line 9 row has v7k23 |
| **wrong arm:** 02903 comparator replaced by its own timing row | reject | the comparator has the timing call's own arm v7k25 |
| 02401 relabelled 02807 | reject | id disagrees with digest `99dd29fe…` (archive id 02401) |
| 02807 pairing erased (labelled unpaired) | reject | the timing call prints pair 0 with line 9, but the label says unpaired |
| one pair moved from the 36 outside to the 24 (both tables and `tables.json` edited consistently) | reject | `explicit_pairs '9'; raw 8`, the outside per-input count, `pair counts: tables 25 / 35; raw 24 / 36` |

The noon review's first two missed cases, the line 2 to 3 partner and 14.902, are now rejected because both endpoints are rebuilt from the raw rows. Wording checks alone missed them. The relabelled ID is caught because the digest and the archive both fix the ID. The duplicate rows and the 342 population swap are J26-03 and J26-04 work.

## Limits

- **Endpoints only.** This checks the pair and comparison fields and the selected cost of the 12 rows that name a comparator, plus the pair counts. It does not check verdicts, receipts or exclusions; those are J26-02 to J26-05.
- **No speedup can be inferred.** Every selected pair is a fit row against a timeout placeholder. None of the 60 pairs records a worker exit.
- **Nothing new was run.** No solving, timing or witness generation.

Reproduce from the repository root: `python3 -B -m experiments.claude_j26_01_pair_endpoints`.
