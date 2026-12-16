# AC15: W5C (weighted pigeonhole, capacity 5, commander holes) is a parameterized family with a SAT and an UNSAT presentation at every size. The family gate provably never fires on it at any size, and neither do the random / threshold gates. The union still decides it at small sizes through CDCL class proofs ("construct"), up to n = 24 UNSAT (6.1 s) and n = 48 SAT. From n = 32 (UNSAT) and n = 64 (SAT) on, neither v7k23 nor v7k23t decides it in 10 s, measured at host load ≈ 18. The smallest counterexample to "outside every scheme at every size" is n = 2

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC15.

## Family (`experiments/claude_ac15_outside_family.py`, base `5e38c2a0`)

**W5C(n) = V72.wphp(5, n, sat, 'commander').** There are n holes of capacity k = 5, each encoded by the commander encoding (groups of 7, group counters, running sums). The UNSAT sibling has m = 5n + 1 pigeons and the SAT sibling m = 5n. It starts from AC10's most frequent undecided cell, the all-false cell: wphp with encodings that have no explicit or stored family proof.

**Results file:** `run.json` `3849b76c…`.

## Predicates that fail for all sizes (proved)

* **Family gate.** It covers v7k23's X213.possible (PRE_ENCS = order / sinz), v7k23t's narrowed gate (stored entries for k = 3 only) and X216's tables (k = 2–4). It fires only if every hole's local clause count equals an order or sinz hole of the same m, or a stored entry exists. At k = 5 no entry exists, and the counts never match:
  * **Exact check, 7 ≤ m ≤ 2,000:** no coincidence.
  * **Periodicity.** For every m ≥ 14 in range, the counts grow by exactly 161 (order), 153 (commander) and 77 (sinz) per 7 more inputs. So order − commander grows by 8 per period and commander − sinz by 76.
  * **Base window m = 7 … 20:** the minima are order − commander = 18 (m = 7) and commander − sinz = 67 (m = 10, 11). Both stay positive for every m ≥ 7, which covers every n ≥ 2 for both siblings.
* **Random gate** (X125.random_cnf, one clause width) and **3-CNF threshold gate.** W5C mixes pigeon clauses of width n with commander clauses of widths 1–7 for every n ≥ 2.

## Measured

**AC10's nine gate predicates** at n = 4, 8, 16, 32, 64:

| sibling | n = 4 | n = 8 … 64 |
|---|---|---|
| UNSAT | all false | all false (AC10's all-false cell) |
| SAT | all false | only sat_shape (no structural route attached) |

**End to end** (10 s CPU per arm; load 17.8–18.4; certificates replayed by v11; answers checked against the generator's truth):

| n | bytes (UNSAT) | UNSAT: v7k23 / v7k23t | SAT: v7k23 / v7k23t |
|---|---|---|---|
| 2 | 5 KB | cdcl_first 0.67 s / 0.57 s | cdcl_first 0.49 s / 0.50 s |
| 3 | 16 KB | v67 9.81 s / 9.80 s (at the edge) | cdcl_first 0.51 s |
| 4 | 33 KB | **timeout** / v67 8.72 s | probsat 0.53 s |
| 6 | 74 KB | v67 3.29 s / 3.33 s | probsat 0.64 / 0.57 s |
| 8 | 139 KB | construct 1.09 s / 1.25 s | cdcl_first 0.54 s |
| 12 | 339 KB | construct 1.76 s / 2.05 s | cdcl_first 0.62 / 0.66 s |
| 16 | 640 KB | construct 2.88 s / 3.52 s | cdcl_first 0.82 s |
| 24 | 1.6 MB | construct 6.08 s / 6.89 s | cdcl_first 1.30 / 1.26 s |
| **32** | 2.9 MB | **timeout / timeout** | cdcl_first 1.76 / 1.75 s |
| **48** | 6.9 MB | **timeout / timeout** | cdcl_first 3.03 / 3.00 s |
| **64** | 12.8 MB | **timeout / timeout** | **timeout / timeout** |

* **All decisions are correct and replay.** "construct" is the shape route: X73-style class proofs, CDCL per hole class plus v4 certificate, here one class shared by all holes. It is the scheme that reaches W5C UNSAT. It is time-limited, not size-bounded by a proof.
* **Non-monotone at small n:** n = 3 and 4 fall to v67 at 8.7–9.8 s, and n = 4 times out for v7k23. From n = 8 the shape route takes over and is fast.

## Reading

* **Proved exclusions:** for every n, W5C is outside the family pre-route (both union versions and all stored tables) and the random / threshold gates. Its UNSAT siblings sit in AC10's all-false cell at every measured size.
* **Measured exclusion:** W5C is outside every current fixed-budget scheme from n = 32 (UNSAT) and n = 64 (SAT) on, at this host's load. AD9's low-load session must confirm or move that boundary, because the 24 → 32 step (6.1 s → timeout) is within load-sensitive range.
* **Smallest counterexample to the proposed all-size exclusion** ("no current scheme decides W5C"): n = 2. Both siblings are certified by cdcl_first in < 0.7 s.
* **What would bring W5C into a bounded cell:** a k = 5 commander hole entry (a CDCL class proof per size, as X216 / X251) or a transported proof. AD11 shows no RUP-only map from sinz exists for commander, so extension variables are needed (AD3).

## Files

* Code: `experiments/claude_ac15_outside_family.py`
* Results: `experiments/results/ac15-outside-family/run.json`
