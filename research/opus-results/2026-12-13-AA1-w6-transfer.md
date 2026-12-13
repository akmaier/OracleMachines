# AA1: on all 3,500 W6 sources the X127 winner (v7j) keeps every v7 gain: 3,455 vs 3,454 (+1 −0), 0 wrong; the one change is stable

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA1.

## Protocol (`experiments/claude_aa1_w6_transfer.py`; both workers frozen and unchanged)

* **Arms:**
  * v7j: X125's v7i, `experiments/claude_x125_policy_v7i.py`, the X127 winner;
  * v7: X105, `experiments/claude_x105_policy_v7.py`.
  * Both manifests' file hashes were checked before the run.
* **Inputs:** every W6 source (3,500).
* **Budget:** one cold process per arm per source, RLIMIT_CPU = 10 s (each worker's own), arm order alternating per source, 3 jobs.
* **Scoring.** Truth is withheld from the workers (passed as `None`) and scored afterwards: each certified answer is compared with W6's `sources.json` truth.
* **Byte identity (Y3's join).** Each source's raw file bytes were hashed (`bytes_sha256` in `run.jsonl`), and the 3,500 sources have 3,500 distinct byte hashes. So the distinct-byte counts equal the per-source counts. W6 has one presentation per source, so "first" and "all" presentation counts coincide with them too.
* **Replay.** Every source whose verdict differs between the arms was run twice more in both arms, cold, with the order alternating.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa1_w6_transfer W6DIR WORKDIR`;
  * **base:** `eab5494b`;
  * load about 4–13, about 75 min.
* **Results files:**
  * `run.jsonl` sha256 `8897d289…56ba`;
  * `replay.jsonl` sha256 `a1b19156…6ada`;
  * `run.json` sha256 `fba14d04…feff`.

## Result: 0 wrong, 0 rejected, 0 errors in either arm

| | n | v7j | v7 | v7j only | v7 only |
|---|---|---|---|---|---|
| all sources = distinct bytes | 3,500 | **3,455** | 3,454 | **1** | **0** |
| SAT | 1,949 | 1,925 | 1,924 | 1 | 0 |
| UNSAT | 1,551 | 1,530 | 1,530 | 0 | 0 |
| timeouts | | 45 | 46 | | |

* **The one changed verdict is `random_200_1`** (02185, SAT). v7j certifies it by the gated probSAT slice (X125). It is **stable**: v7j certified it in both replays, and v7 in neither.
* **On the 3,454 sources both certify:**
  * **CPU:** 7,148.8 s for v7j against 7,129.5 s for v7 (+0.3%).
  * **Routes:** 9 sources change route:
    * CDCL → v67 ×5;
    * CDCL → probSAT ×2;
    * v67 → CDCL ×1;
    * v67 → w8 ×1.
  * **Close to the clock:** 12 v7j certifications take over 8 s, against 10 for v7. The largest slowdowns are on large wphp instances, e.g. `wphp_adder_3_64` 7.3 → 9.8 s and `wphp_sinz_5_64` 7.9 → 10.0 s. Both are still certified, but they are clock-edge candidates for a future replay.

## Consequence

* **The X127 winner transfers to W6 without regressions** (+1 −0). Together with X127 (+32 −0 on a locked holdout, 155 vs 128 on the reviewer's replay), it can replace v7 as the baseline.
* **W6 coverage is now 3,455 / 3,500.** The complement is 24 SAT and 21 UNSAT (Y4's list minus `random_200_1`); the IDs are the uncertified v7j rows of `run.jsonl`.
* **Clock margin on large unrenamed wphp inputs shrinks slightly** (12 vs 10 certifications above 8 s). These are the first places a load change would show; AA2's repeated-measurement protocol applies to them.

## Files

* Code: `experiments/claude_aa1_w6_transfer.py`
* Results: `experiments/results/aa1-w6-transfer/run.jsonl`, `replay.jsonl`, `run.json`
