# AC5: The second DIMACS pass does not account for X253's four ordering misses. Sharing one parse rescues the n = 130 siblings (2 / 2) but none of the n = 160 / 155 misses: their single parse alone takes 6.4–7.3 s, the ordering detector fires at 9.3–9.5 s, and no proof fits in the remaining 0.5 s

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC5.

## Method (`experiments/claude_ac5_second_pass.py`, base `7d9be17c`)

**Arms**, each under one 10 s clock from process launch. The launcher sets RLIMIT_CPU before importing anything of the arm, and the arms alternate order.

| arm | reads | parses | how |
|---|---|---|---|
| v7k23 (X253's candidate) | 3 | 2 | X257's threshold test (pure 3-CNF, ratio ≥ 4.1) parses with `verify_model.read_dimacs`; then X238b's worker parses again with X225's fast reader |
| v7k23s | 2 | 1 | the same rule (same predicate, same clause list), evaluated only when a random-gate plan is about to run, on X238b's memoised parse |

All other code is v7k23's.

**Trace hooks:** `Path.read_bytes`, `verify_model.read_dimacs` and `X225.fast_read` record every read and parse with its bytes, CPU and launch-relative time.

**Inputs:**
* **misses:** X253's ordering__160_transformed and 160_renamed (UNSAT), 155_drop_pred and 160_drop_pred (SAT), with hashes checked against the ledger;
* **siblings:** X253's ordering__52_transformed and 52_renamed, plus V43 orderings at n = 130 / 140 / 150, renamed (V88) and transformed (X75), seed `ac5:`;
* **decoy:** a renamed n = 100 ordering with one transitivity literal flipped (a broken order axiom).

Every certificate is replayed by verify_certificate_v11.

**Results files:** `run.jsonl` `4e9ae5b1…`, `run.json` `da7f4bc0…`.

## Result

**Decided:** v7k23 2, v7k23s 4. **Replay failures:** 0.

| input | bytes | v7k23 (3 reads / 2 parses) | v7k23s (2 reads / 1 parse) |
|---|---|---|---|
| ordering 160_transformed (miss) | 81.7 MB | timeout; parse 1 = 6.42 s, parse 2 not reached | timeout; parse 7.30 s, detect fired at 9.51 s |
| ordering 160_renamed (miss) | 81.7 MB | timeout; parse 1 = 6.17 s | timeout; parse 7.17 s, detect fired at 9.29 s |
| ordering 155_drop_pred (miss, SAT) | 73.9 MB | timeout; parse 1 = 5.86 s | timeout; parse 6.45 s |
| ordering 160_drop_pred (miss, SAT) | 81.7 MB | timeout; parse 1 = 6.34 s | timeout; parse 7.24 s |
| ordering 52 transformed / renamed | 2.3 MB | certified 1.22 / 1.16 s (parses 0.36 / 0.32 s) | certified 0.98 / 1.02 s (parse 0.16 / 0.17 s) |
| ord 130 renamed | 42.2 MB | timeout; parses 3.28 + 3.54 s | **certified 8.61 s** (parse 3.52 s) |
| ord 130 transformed | 42.2 MB | timeout; parses 3.38 + 3.77 s | **certified 10.05 s** (parse 4.02 s) |
| ord 140 renamed / transformed | 53.5 MB | timeout; parse 1 = 4.16 / 4.37 s | timeout; parse 4.59 / 4.63 s, detect fired at 6.1 / 6.2 s |
| ord 150 renamed / transformed | 66.6 MB | timeout; parse 1 = 4.86 / 5.07 s | timeout; parse 5.71 / 6.01 s, detect fired at 7.5 / 8.0 s |
| decoy (broken transitivity) | 17.8 MB | timeout, no certificate (ordering10 rejected; gates none) | timeout, no certificate (ordering8 rejected) |

The ord_130_transformed certificate came in at 10.05 s: the 10 s RLIMIT is enforced at whole-second granularity, so this sits on the boundary.

## Reading

* **The second pass is real:** 3 reads and 2 full parses in v7k23. On every input ≥ 42 MB, v7k23 spends 3.3–6.4 s in the first (threshold) parse before X238b's parse starts. On the four misses, the second parse is never reached before the clock.
* **Removing it is not enough for the misses.** With one parse, the n = 155 / 160 files still need 6.5–7.3 s to parse. The ordering detector fires at 9.3–9.5 s and the proof does not fit. The misses are bound by the single parse plus detection (X242's parse bound), not by the duplicated pass.
* **The shared parse moves the frontier from n < 130 to n = 130:** both n = 130 siblings are certified, the transformed one at the clock's edge. At n = 140 / 150 the detector fires at 6.1–8.0 s, but the proof still misses the clock.
* **Side finding:** X225's fast reader is 10–20 % slower than `verify_model.read_dimacs` on these 40–80 MB files (e.g. 7.30 vs 6.42 s). It is faster on the 2.3 MB n = 52 files. A cheaper parse for these sizes would help more than the de-duplication.
* **The decoy is safe in both arms:** the ordering route rejects it and neither arm emits a certificate.
* **Recommendation:** adopt the shared parse (v7k23s's rule placement) as a pure cost fix, since the logic is identical. Treat the n ≥ 140 ordering misses as a parse-speed problem.

## Files

* Code: `experiments/claude_ac5_second_pass.py`
* Results: `experiments/results/ac5-second-pass/run.jsonl`, `run.json`
