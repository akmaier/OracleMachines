# X51: the construct step alone on all of W24 (held-out transfer)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X51 (test on held-out inputs, after X41 / X44).

## Design

* **Step.** X44's construct step, run alone: X46 recovery with X41's six families, oracle-cert-4 with signed refs, and `verify_certificate_v4.py` on the source bytes.
* **Sources.** Every one of W24's 380 (226 SAT, 154 UNSAT), each in a fresh process with RLIMIT_CPU = 60 s and no slice.
* **Requirements:** every SAT source declined, and no false recognition.
* **Command:** `python3 -m experiments.claude_x51_construct_transfer run W24DIR`

## Result

| | SAT (226) | UNSAT (154) |
|---|---|---|
| declined | **226** | 74 |
| verified | 0 | **80** |
| rejected certificate / timeout / error | 0 | 0 |

* **Safety holds.** All 226 SAT sources are declined, and there are 0 false recognitions and 0 rejected certificates.
* **80 UNSAT sources are certified.** By family: Sinz 18, totalizer 18, bubble 22, commander 22.
  * W10 provides 72: its 36 original weak-PHP sources and their 36 renamings.
  * W14's `wphp_*` provide 8.
  * **11 of the 80 were open after W106 (cold v3).** These are X41's 10, plus one non-renamed W10 source.
* **The 74 UNSAT declines are all outside the six families**, so recognition correctly refuses them.
  * W21's q3 / q5 / q7 modular sources (36).
  * W23's adder and order sources at k = 3, n = 41 … 201, plain and renamed (24), and W22's adder / order (8). The structure test declines all of these; they are not weak-PHP.
  * W14's random 3-SAT (6).
* **Cost.**
  * Declines: median 0.017 s, 90th percentile 0.052 s, maximum 0.49 s.
  * Certified: maximum 7.2 s for recovery plus the v4 check. 76 of 80 finish within 3.6 s; the 4 largest are 4_48 instances at 5.4–7.2 s.

## Consequence

* **The step transfers to W24 without any false positive.** On W24's mix of PHP and non-PHP sources, declines stay below 0.5 s.
* That contrasts with W6, where 108 large non-PHP CNFs exhausted a 3 s slice (X44). So the decline cost depends on the panel, and X47's linear pre-filter is aimed at W6's large CNFs specifically.
* With construct, **W24's cold coverage would move from 337 to 348 / 380** (W106's 337 plus 11). That holds if the step's slice covers the 7.2 s maximum, or if construct runs first on PHP-shaped sources only.

## Files

* Code: `experiments/claude_x51_construct_transfer.py`
* Results: `experiments/results/x51-construct-transfer/run.jsonl`, `run.json`
