# AA2 (diagnostic): the six X127 replay passes are a machine-speed effect; here they time out deterministically (72 / 72), independent of hash seed and load

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA2.

## Setup (`experiments/claude_aa2_replay_gap.py`)

* **Inputs:** X127's renamed H2 / H3 k = 3, n = 32 UNSAT transforms 0–2 (six) and their two base-byte controls, from X127's panel. All eight sha256 match X127's ledger.
* **Arm:** the frozen v7j worker (`experiments/claude_x125_policy_v7i.py`, manifest checked), cold, RLIMIT_CPU = 10 s, truth withheld.
* **Conditions:**
  * PYTHONHASHSEED = 0, 1, 2 and unset (random), three repetitions each: 96 runs;
  * run **sequentially**, one job at a time, so other users' load is the only other load;
  * recorded per run: 1-minute load, result, CPU and every attempt's route CPU.
* **Environment:** CPython 3.15.1, Darwin x86_64. The reviewer's replay used macOS arm64, Python 3.14.5.
* **Results files:**
  * `run.jsonl` sha256 `2a260011…6ddf`;
  * `run.json` sha256 `747bd14c…6ad2`.

## Result

| input | locked X127 run | here: certified / 12 | CPU when certified | load during runs |
|---|---|---|---|---|
| H2 k = 3, n = 32, transforms 0 / 1 / 2 | timeout | **0 / 12 each** | — | 3.9–6.2 |
| H3 k = 3, n = 32, transforms 0 / 1 / 2 | timeout | **0 / 12 each** | — | 4.2–6.3 |
| H2 k = 3, n = 32, base bytes | certified | 12 / 12 | 4.1–4.4 s | 4.3–6.6 |
| H3 k = 3, n = 32, base bytes | certified | 12 / 12 | 4.6–4.8 s | 4.0–5.8 |

* **The outcome does not depend on the hash seed or on load in this range.** All 72 transform runs time out, and all 24 base runs certify, with CPU spread under 0.3 s per base.
  * Every transform run logs p0 → prefilter declined (0.09 s) and then reaches the clock inside the shape-first slice. That slice logs nothing when the process is killed.
* **The CPU the route needs here, without a clock** (X122's stage profile, same code path):

  | input | total | ordering | per-class CDCL + trim | verify |
  |---|---|---|---|---|
  | H2 transform 0 | 10.6 s | 2.6 s | 0.5 + 2.2 + 2.2 s | 2.4 s |
  | H3 transform 0 | 10.8 s | 3.1 s | 1.0 + 2.8 + 0.9 s | 2.4 s |
  | H2 base | 3.5 s | none | 0.6 + 1.1 + 0.3 s | 1.0 s |

  Policy overhead before the route is about 0.5 s more.
* **The reviewer certified the same transforms in 5.26–6.09 CPU s.** So that environment runs this code about 1.8–2× faster than this one. The locked-run timeouts and the replay passes are therefore one deterministic computation measured on two machines, not noise.

## Consequence

* **The X127 gap is explained by CPU speed.** In this environment, renamed mixed k = 3, n = 32 needs about 11 s of route CPU, above the 10 s clock. On the reviewer's machine it fits.
* **Cross-environment comparisons must use the same machine,** or report CPU, not a fixed clock's verdicts: AA2's own record of interpreter, hash seed and load, plus machine architecture.
* **The cache experiment the row also asks for was not run.**
  * The three proved classes of these inputs are three different encodings (sinz-, order- and adder-type holes), so no signed bijection exists between classes. That is precisely the wrong-interface case.
  * Within a class, members already reuse the carrier's proof through signed references.
  * A cache that transports across *presentations* (transform 0's class proofs to transform 1 via the bijection the canonical forms give) is cross-query reuse. It would need a persistent store, which is AA15 / X121's setting.

## Files

* Code: `experiments/claude_aa2_replay_gap.py`
* Results: `experiments/results/aa2-replay-gap/run.jsonl`, `run.json`
