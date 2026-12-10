# X28: local search for the unstructured SAT residual

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X28 (SAT witnesses).

## Setup

* **Sources (42):**
  * X3's 26 SAT sources that all four of its cold arms left open (X3's prepared directory);
  * X21's 16 "unstructured SAT" residual sources (W6's prepared directory).
  * Some names occur in both sets (`sat_200_2_*`, `sat_400_*`) as separately generated presentations with different bytes.
* **Arms:** each is **one cold process** under RLIMIT_CPU = 10 s, with the model check on the original bytes inside.
  * **walksat:** noise 0.5 (an unsatisfied clause at random; with probability 0.5 a random literal, otherwise the fewest-breaks literal), a restart every 100·n flips, seed = crc32 of the source id (recorded per row).
  * **cdcl+walksat:** V89 CDCL for a 1 s slice, then walksat.
* **Command:** `python3 -m experiments.claude_x28_local_search run X3DIR W6DIR 3`

## Result (84 processes; 0 invalid models, 0 wrong)

| source set | n | walksat | cdcl+walksat |
|---|---|---|---|
| X3 open SAT | 26 | **10** | 10 |
| X21 unstructured SAT | 16 | **2** | 2 |
| **newly covered (union)** | 42 | **12** | |

**Certified** (walksat CPU; flips):

| source | walksat CPU | flips |
|---|---|---|
| planted 3-SAT p3_600_0 / _1 / _2, original and renamed (6) | 0.13–0.69 s | 2.5k–42k |
| random 3-SAT r3_300_4.2_0, renamed | 0.40 s | 23k |
| random_200_1 | 0.12 s | 2.8k (CDCL decides it within its 1 s slice) |
| X3's sat_400_0.25_1 | 1.5 s | 310k |
| X3's sat_400_4_0 | 3.8 s | 465k |
| X21's sat_400_4_0 | 0.57 s | 61k |
| X21's sat_400_4_1 | 7.1 s | 887k |

**Still open (30), all timeouts:**

* **Structured siblings:** adder_3_201 / adder_5_200 (and renamings), order_renamed_3_201, wphp_adder_sat_4_64.
  * These are counting-structured, and local search stalls on the carry / sequential encodings. The matching model (X6) is the right tool there; adder_sat_4_64 was in fact certified by it in X21 (9.9 s), and the n ≈ 200 adder / order instances are beyond its clock.
* sat_200_2 (2) and sat_400 at ratios 0.5 / 1 / 2 (6), together with the remaining ratio-0.25 and ratio-4 presentations.
* exact4_sat_164 and its renaming; random_sat_120 / 198 and their renamings. These have many exactly-one groups, and WalkSAT's random walk breaks the exactly-one constraints faster than it repairs them.

## Findings

* **Local search certifies all six planted 3-SAT instances and the n = 300 random one in under 0.7 s.** Every X3 arm (lift, match, CDCL, dispatch at 10 s each) had timed out on these. These are the SAT witnesses that X3's union lacked.
* **CDCL for 1 s first adds nothing here.** Outcomes are identical, and only random_200_1 is decided by CDCL itself. The extra second just delays walksat.
* **Combined with X3's union (330 / 356) and X6 / X21's matching**, the SAT side splits cleanly:
  * CDCL handles small and structured-but-easy instances;
  * the matching model handles renamed counting siblings;
  * local search handles planted and random 3-SAT;
  * exactly-one-heavy random families (`exact4`, `random_sat`) and mid-ratio `sat_400` remain open.

## Files

* Code: `experiments/claude_x28_local_search.py`
* Result: `experiments/results/x28-local-search/run.json` (per source and arm: result, flips, CPU, seed)
