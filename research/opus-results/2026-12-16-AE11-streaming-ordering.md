# AE11: Streaming ordering detection certifies every n = 130–160 UNSAT ordering in 1.5–3.5 s of route CPU (load ≈ 20), including X253's two n = 160 misses (3.4 / 3.5 s), and every certificate replays in verifier v10. The certificate is produced well inside 10 s, but v10's own replay costs 6.8–18.1 s on these 42–82 MB files. Under the union's current convention, which verifies in-process within the same clock, the misses still exceed 10 s, so the claim holds for the route but not for in-clock verification

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE11.

## Route (`experiments/claude_ae11_streaming_ordering.py`, base `3847b0d41`)

X222.fast_detect reads only the n predecessor clauses (the longest) and the antisymmetry binaries. The roughly n³ transitivity clauses, nearly all of the bytes, are never needed for detection. As in AD2:

| stage | what it does |
|---|---|
| structure | two regex passes over the bytes: binary lines, and lines of ≥ 300 bytes |
| detect | X222.fast_detect on those clauses only |
| cert | X192.cert_for (n plus the literal matrix), written as oracle-cert-10 |
| replay (separate) | verifier v10 on the original bytes: read, index and the full ordering check, which does need the transitivity clauses |

**Results file:** `run.json` `ab3c2192…`.

## Result

| input | MB | structure | detect | cert | **route** | detected n | v10 replay |
|---|---|---|---|---|---|---|---|
| ordering__160_transformed (X253 miss) | 81.7 | 3.18 | 0.05 | 0.20 | **3.49 s** | 160 | ok, 18.1 s |
| ordering__160_renamed (X253 miss) | 81.7 | 3.06 | 0.04 | 0.22 | **3.36 s** | 160 | ok, 14.6 s |
| ord_150 renamed / transformed | 66.6 | 2.42 / 2.55 | 0.05 | 0.17 / 0.18 | 2.67 / 2.81 s | 150 | ok, 12.6 / 14.0 s |
| ord_140 renamed / transformed | 53.5 | 1.66 / 2.02 | 0.02 / 0.03 | 0.12 / 0.15 | 1.83 / 2.23 s | 140 | ok, 9.6 / 11.5 s |
| ord_130 renamed / transformed | 42.2 | 1.37 | 0.02 | 0.09 | 1.50 / 1.51 s | 130 | ok, 6.8 / 7.5 s |
| decoy_155_restored (AD2's decoy: a full ordering, UNSAT) | 73.9 | 2.73 | 0.04 | 0.18 | 2.99 s | 155 | ok, 15.6 s |
| ordering__52_renamed (control) | 2.3 | 0.08 | 0.00 | — | 0.10 s | declined (lines < 300 B; the union's existing route covers it) | — |

## Reading

* **Detection and certificate construction no longer limit the large orderings.**
  * AC5: one full parse took 6.5–7.3 s, and detection fired at 9.3–9.5 s.
  * Here the certificate exists after 1.5–3.5 s for every n = 130–160, and every one is valid.
* **Verification now does.** v10 replays at 6.8–18.1 s, because it reads and indexes every transitivity clause (AD7's object-creation floor).
* **Whether the misses become decisions within the clock depends on the convention:**
  * **Route-only clock** (as in the panels, where X207's replay is post-hoc): all of n = 130–160 are decided. That includes both X253 misses.
  * **In-clock verification** (X222.worker checks the certificate with V10.verify_read before answering): n ≤ 130 fits, n ≥ 140 does not. A streaming v10, which checks transitivity clauses as they are read without building the clause index, is the remaining step. It would be a new verifier file; v10 itself is unchanged.

## Files

* Code: `experiments/claude_ae11_streaming_ordering.py`
* Results: `experiments/results/ae11-streaming-ordering/run.json`
