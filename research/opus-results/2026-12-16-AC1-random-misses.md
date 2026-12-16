# AC1: all 12 random3 joint misses of X253 are UNSAT, each with a checked RUP refutation. CDCL found them in 4.0–52.9 s; the proofs (9,066–35,967 lines) checked in 7.0–100.0 s. Model search found nothing in 600 s on any row. No label transferred from X252, because the full hashes do not overlap

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC1.

## Method (`experiments/claude_ac1_random_misses.py`, base `2eb50845`)

**The rows:** X253's frozen ledger (`experiments/results/x253-heldout13/j3/run.jsonl`) has 12 random3 rows that neither v7k23 nor v7j decided within 10 s:
* 11 at n = 200, ratio 4.26;
* 1 at n = 164, ratio 4.0.

Every source was re-read from X253's work directory and its SHA-256 checked against the ledger.

1. **Join to X252 by full SHA-256** of the source bytes. 0 / 12 match: X252 covered the random residual of X225–X250, and X253's sources are new byte strings. **No label transfers.**
2. **Two independent arms per row,** each in its own fresh process, offline (no 10 s clock), 3 processes at a time:

   | arm | method | cap | check |
   |---|---|---|---|
   | model | X160's adaptive probSAT | 600 s | model checked by verify_model on the original bytes |
   | cdcl | V89 CDCL | 600 s | refutation's RUP proof checked by verify_certificate.check_rup on the normalised source |

   Discovery and checking are timed separately.

**These offline classifications are separate from the ten-second ledger.** X253's results are unchanged.

**Results files:** `run.jsonl` `3fc512b4…`, `run.json` `f56a7bcd…`.

## Result

**Verdicts:** 12 UNSAT (checked proofs), 0 SAT, 0 unknown, 0 rejected.

| source (X253 id) | SHA-256 prefix | model arm (600 s) | CDCL discovery | proof lines | RUP check |
|---|---|---|---|---|---|
| random3__164_15 | 89257bcadd87 | none | 4.04 s | 9,066 | 7.02 s |
| random3__200_12 | 582c546812ff | none | 7.14 s | 12,085 | 11.99 s |
| random3__200_6 | 98850873766c | none | 7.12 s | 12,638 | 12.17 s |
| random3__200_2 | 7a44aed19931 | none | 7.77 s | 13,222 | 13.09 s |
| random3__200_15 | 96903570e62d | none | 16.82 s | 20,015 | 29.81 s |
| random3__200_11 | 807cf9ed79fd | none | 17.96 s | 20,317 | 31.00 s |
| random3__200_22 | 42e9833b029e | none | 26.21 s | 24,861 | 46.03 s |
| random3__200_24 | fed7185d91f0 | none | 28.45 s | 25,185 | 52.31 s |
| random3__200_20 | eb505a81cfea | none | 31.42 s | 27,693 | 55.88 s |
| random3__200_5 | d4e83554e20b | none | 49.10 s | 35,919 | 87.76 s |
| random3__200_1 | 77b43143c972 | none | 52.75 s | 35,967 | 99.95 s |
| random3__200_7 | b1cf98e3ffec | none | 52.91 s | 35,612 | 94.11 s |

The RUP check costs 1.6–1.9× the discovery on every row.

## Reading

* **X253's random misses are UNSAT throughout.** This continues X252, where 72 / 73 of the earlier residual were UNSAT.
* **None of them fits the 10 s clock with discovery and checking combined.** The smallest total is 11.1 s (164_15); at n = 200 the totals are 19–153 s. These are not clock-allocation misses of the kind X257 addressed: they need longer proofs.
* **Model search is irrelevant here** (all UNSAT).
* **The lever for this family is the refutation and its check:** a shorter proof, or a cheaper checker for CDCL proofs, since the check is the larger part. It is not the search order.

## Files

* Code: `experiments/claude_ac1_random_misses.py`
* Results: `experiments/results/ac1-random-misses/run.jsonl`, `run.json`
