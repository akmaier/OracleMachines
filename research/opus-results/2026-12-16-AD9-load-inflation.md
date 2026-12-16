# AD9: This host's background load inflates process CPU time and flips decisions near the clock. Between load ≈ 19 and ≈ 9, the fixed pure-Python benchmark runs 16 % slower and the fixed CDCL benchmark 47 % slower, and all five X253 php_mix k = 3, n = 35 sources flip from timeout (family_shape stopped at its 6.0 s slice) to certified (8.3–8.9 s, family_shape 7.7–8.2 s). The claim (≥ 15 % inflation, and it flips the n = 35 decisions) holds

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD9.

## Method (`experiments/claude_ad9_load_inflation.py`)

One fixed benchmark session is appended per call, with the load average before and after and the top CPU processes:

| benchmark | what it runs | repetitions |
|---|---|---|
| micro | pure-Python dict / int loop, fresh process | 3 |
| cdcl | V89 on a fixed random 3-CNF (n = 120, ratio 4.26, seed 'ad9'), fresh process | 3 |
| x251 | X251's v7k23t worker (10 s clock) on X253's php_mix__3_35_0 … 4, with the family_shape route CPU | 1 each |

The inflation factor is session median / median of the lowest-load session.

**Results files:** `sessions.jsonl` `b3e8d9f7…`, `run.json` `d0b1a7c8…`.

## Result

| session | load (avg) | micro (median) | cdcl (median) | php_mix certified | family_shape route (median) |
|---|---|---|---|---|---|
| 06:06 | 18.9 | 1.139 s (**×1.165**) | 0.119 s (**×1.469**) | **0 / 5** (all time out at 10 s) | 6.01 s (stopped at its slice) |
| 11:25 | 8.7 | 0.978 s (×1.000) | 0.081 s (×1.000) | **5 / 5** (8.26–8.86 s) | 7.92 s (completed) |

* **Background:** at load ≈ 19 the top processes were five `node` processes at ~100 % CPU each (same user). At load ≈ 9, three to four.
* **Flips:** 5 / 5 php_mix sources change from timeout to certified between the sessions.
* **The certified times match X251's own panel** (8.0–8.9 s), so the X251 result is reproducible at moderate load and not at high load.

## Reading

* **The ≥ 15 % inflation claim holds** (16–47 %). The CDCL benchmark is hit hardest, as its memory-bound propagation competes for cache with the background processes. Sources whose route finishes within ~20 % of the 10 s clock change verdict with the host's load.
* **Consequences for today's results:**
  * AC13 (cache arms) is run in the lower-load window.
  * Timings measured at load ≈ 19 (AD2, AD5–AD8, AD12, AE2–AE12, AF5, AF6, AC15, AB14) are inflated by roughly this factor. Their decisions are certificate-checked, so correctness is unaffected; only the "within 10 s" margins are.
  * AC15's n = 24 → 32 boundary (6.1 s → timeout at load ≈ 18) should be re-measured at low load.
* **No session at load < 4 was available today.** The baseline here is load ≈ 9, so the true quiet-host factor is larger than measured.

## Files

* Code: `experiments/claude_ad9_load_inflation.py`
* Results: `experiments/results/ad9-load-inflation/sessions.jsonl`, `run.json`
