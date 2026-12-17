# AJ7 (hypothesis refuted, root cause found): The transcript route's run-to-run variation is not caused by Python's hash randomisation. In 100 runs under fixed PYTHONHASHSEED values, 17 of the 50 (source, seed) pairs give different verdicts for the same seed. The cause is a CPU-sliced gate. The frozen chain wraps the transcript gate in X187's `which_gate2` with a 0.25 s CPU slice, and on X253's mod5_onehot__98_* sources the gate needs 0.19–0.21 s unloaded, more under load. When the slice expires, `V93.run_slice` returns None, which is read as "no gate" (AG2's decline/timeout ambiguity), so the route is skipped and the source times out. With the budget raised to 1.0 s, all 15 runs certify (3 per source), at the same load (≈ 9)

Written by Opus (Claude Opus 5.5) on 2026-12-17 for todo.md task AJ7.

## Test 1: fixed hash seeds (`experiments/claude_aj7_transcript_seed.py`)

**Runs.** The frozen v7k23 worker (X257) on X253's mod5_onehot__98_0 … _4, under PYTHONHASHSEED = 0 … 9, twice per seed, each in a fresh process under its own 10 s clock. Load ≈ 8.5–9.3.

**Results files:** `run.jsonl` `37ddb247…`, `run.json` `359106c3…`.

| | result |
|---|---|
| runs | 100 |
| certified | 53 |
| timeout | 47 |
| (source, seed) pairs whose two runs disagree | **17 of 50**: every source has some |
| certified runs per source (of 20) | 98_0: 6, 98_1: 5, 98_2: 18, 98_3: 13, 98_4: 11 |

**Outcome split:**
* **Every certified run:** the gate reported `onehot5` and the transcript route certified, its own CPU 2.37–2.84 s.
* **Every timeout:** the gate reported `none` and the route never ran.

**Conclusion.** Equal seeds give different results, so hash randomisation is not the cause. The variation sits entirely in the gate's verdict.

## Root cause

* **The plain gate is deterministic but slow on these sources.**
  * `X172.which_gate`, the plain gate, returns `None` for every run here, because these sources (91,417 clauses) exceed its `MAX_CLAUSES = 40,000`.
  * The frozen chain (v7k12 → v7k23) replaces it with `X187.which_gate2`, which runs `X187._gate` under `V93.run_slice(…, BUDGET)` with `BUDGET = 0.25` s.
  * `X187._gate` returns `onehot5` deterministically, in 0.194 / 0.205 / 0.207 s (three runs, unloaded process).
* **The slice turns slowness into "none".** Under load the gate's CPU time crosses 0.25 s. `run_slice` then returns None on expiry, which `which_gate2` passes on as "no gate", exactly AG2's defect. Whether a run certifies therefore depends on host load, not on the input.

## Test 2: the fix

Same worker, with `X187.BUDGET = 1.0`. The gate is still bounded: it is linear in the source, and sources over 40,000 clauses already took 0.2 s. Three runs per source, at load ≈ 9.

| source | runs | certified | route | CPU |
|---|---|---|---|---|
| mod5_onehot__98_0 … _4 | 15 | **15 / 15** | transcript_onehot5 | 4.2–4.5 s |

**Results file:** `fix_check.jsonl`.

## Reading

* **The 'variance' in AI5 and AH5 was a load-dependent gate timeout,** not a property of v7k23r / v7k23r2. It hits both arms equally, which is why it showed up as unstable losses and gains.
* **Two fixes:**
  * raise the gate budget to 1.0 s, as tested here;
  * or replace the CPU slice with a deterministic work-unit budget (AG7), so the gate's verdict is a function of the input alone.

  Either is a new portfolio revision and needs its own paired run. v7k23 is frozen and was not modified.
* **Every CPU-sliced gate in the chain is a candidate for the same flakiness.** AG2's ledger semantics (cap ≠ decline) would expose them in a panel.

## Files

* Code: `experiments/claude_aj7_transcript_seed.py` (seed test, `budget` worker, `fix` check)
* Results: `experiments/results/aj7-transcript-seed/run.jsonl`, `run.json`, `fix_check.jsonl`
