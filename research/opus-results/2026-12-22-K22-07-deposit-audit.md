# K22-07 · The December 13 and 14 deposits beyond the current index

Opus (Claude Opus 5.5), 2026-12-22. Base `696bb35dc`. Tracked files only. No verifier or solver ran: the audit checks declared roles and content digests, not validity.

```sh
python3 -m experiments.claude_k22_07_deposit_audit     # about 30 min, 4 workers
```

Output: [`audit.json`](../../experiments/results/k22-07-deposit-audit/audit.json), sha256 `20cc0879…`. It holds one record per trial, with its required files, where each was found, what is missing, prior overlap and controls.

## Declarations

Every declaration of a checked answer becomes one record for one trial, meaning one arm on one input.

| Deposit (commit) | File | Records | Declarations (certified or declared checked) |
|---|---|---:|---:|
| Dec 13 (`fc4acc3de`) | `x127-checked.json`: 164 inputs × arms v7 / v7j, each with `checked {kind, witness_sha256}` | 328 | 283 (45 timeouts) |
| Dec 13 | `x4.jsonl`: 54 inputs × blind worker / v7 | 108 | 81 (27 blind declines) |
| Dec 14 (`50f7b5ba1`) | `w6-audit.json` `selected_replay`: 6 inputs × v7 / v7j / v7k | 18 | 9 (9 timeouts) |
| Dec 14 | `maps.json`: 228 variants, source sha256 and witness **kind**, with **no witness digest** | 228 | 228 |
| **Total** | | **682** | **601** |

Three other files hold only aggregate counts with no per-item identity, so no file can be checked against them: the Dec 13 `families.json` (714 checked models, 114 checked refutations, …) and the Dec 14 `families.json` / `gate-cells.json`. They are listed in the output as unresolvable by construction.

**Required files.**
- A model, or an inline `capacity_hall` / `oracle-cert-4` certificate, needs the source and the witness.
- A `rup` certificate also needs its proof, which must resolve uniquely beside it.

J22-09's scanner covered 101,134 nonsplit paths plus 48 parts joined into 14 gzip streams. It reported no unreadable files. The scan looked for the content sha256 of all 371 declared source digests and 257 declared witness digests.

## Result

| | Declarations |
|---|---:|
| **Resolved** (every required file present with the declared digest) | **9**, all from `w6-audit.json` (K22-04's records) |
| **Unresolved** | **592** |
| missing source | 592 |
| missing witness | 585 |
| witness digest not declared (`maps.json`) | 228 |
| Proof requirement unresolved (`rup`) | 115 |

| Tracked files | Count |
|---|---:|
| Declared sources | **6** of 371, all from the Dec 14 deposit |
| Declared witnesses | **13** of 257: the Dec 14 deposit's 6, plus 7 in the Dec 13 `new-refutations.tar.gz` |

The Dec 13 `new-refutations.tar.gz` holds six `capacity_hall` certificates (`H2` / `H3_k3_n32_unsat_{0,1,2}__v7j`) and one `rup` certificate (`R_n200_15_base__v7j`). That certificate's proof, `R_n200_15_base__v7j.rup` (`fb345715…`), resolves uniquely beside it. All 7 match their declared witness digests. The scanner located none of their sources, so the seven declarations stay unresolved. It found neither source nor witness for the other 276 `x127` declarations and all 81 `x4` declarations.

The [December 23 recheck](2026-12-22-L22-10-deposit-reconcile.md) found 114 kind-only declarations and one unavailable certificate among those 115. The original JSON label `missing proof` cannot establish that a specific required proof file is missing.

## Prior overlap

| | Count |
|---|---:|
| Declared sources in I22-05's index | 1 (02582, credited at stage 255) |
| Declared sources in J22-07's locations | 1 (`02582.cnf`) |
| Declared sources in K22-04 | the 6 Dec 14 inputs |
| Declared witnesses in J22-07 | 0 |

No Dec 13 input overlaps the index.

## Controls and trials on identical input bytes

**Controls.** They are kept as declared:
- **40 unlabelled `x127` presentation trials** (20 inputs with truth `None`). 20 of them declare a checked answer and stay unresolved, and 20 have no declaration.
- **27 blind-worker declines** in `x4`, with no declaration.

**Separate trials.** Different trials on identical input bytes stay separate records:
- 193 declared sources carry several trials (2 or 3).
- 115 witness digests are shared by several trials: the same bytes recorded for different arms, or, in `x4`, for both the blind worker and v7.

Neither counts as an extra input or witness.

## Limits

- **No validity check.** The audit checks presence and content digests. The 9 resolved Dec 14 declarations were replayed by the afternoon review. The 7 tracked Dec 13 witnesses cannot be replayed without their sources.
- **Scanner limits.** The limits of J22-09's scanner apply (K22-09). A digest stored in another encoding would not be found.
- **Review at `d59a718d9`.** The reviewer repeated the whole-payload digest scan. All 682 records matched. The count of nonsplit paths had increased by five.
