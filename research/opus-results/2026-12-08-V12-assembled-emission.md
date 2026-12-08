# V12: emitting the certificate from assembled kernels

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V12.

* **Base revision:** `afae9f9e`.
* **Replay command (~45 min):** `python3 -m experiments.claude_v12_assembled_emission`
* **Code:** [`experiments/claude_v12_assembled_emission.py`](../../experiments/claude_v12_assembled_emission.py).
* **Output:**
  * [`run.json`](../../experiments/results/claude-v12-assembled-emission/run.json);
  * [`attempts.jsonl`](../../experiments/results/claude-v12-assembled-emission/attempts.jsonl);
  * [`proofs/`](../../experiments/results/claude-v12-assembled-emission/proofs/).

## Change

**What V2 found.** Emission cost about as much as checking, because
F85.make rebuilds each representative kernel by a discover + replay.

**What changes here.** Emission now builds each kernel from one probe pass
(F90's `prepare` / `assemble`), with F85.make's `C17.strong_kernel` bound
to the assembler.

**What stays the same:**
* the route;
* the compact form;
* the written file;
* **F111's compact checker, which still rebuilds every kernel by replay;**
* V2's cold 10 s `RLIMIT_CPU` harness, counted from process start.

## Results (33 sources)

| | V2 (replay emission) | **V12 (assembled emission)** |
|---|---:|---:|
| certified within 10 s | 1 | **4** (f3_g6_10, f3_g6_34, f3d_g6_1, f3d_g6_11) |
| timeout in emit | 24 | 2 (f3d_g8_33, f2_g7_29) |
| timeout in check | 8 | 27 |
| emit CPU, median (sources that finished emitting) | ≈ 6.8 s (most did not finish) | **3.4 s** (2.2–5.4 s) |
| emit CPU without a deadline, total over 33 | 1,165.0 s | **122.9 s (9.5×)** |
| certificates byte-identical to F85.make's compact form | – | **33 / 33** |

**Selected sources (CPU s):**

| source | route | emit | check | total | outcome | make without deadline, replay → assembled |
|---|---:|---:|---:|---:|---|---|
| f3_g6_10 | 1.13 | 2.59 | 1.87 | 7.09 | certified | 1.9 → 2.5 |
| f3_g6_34 | 0.97 | 2.18 | 3.72 | 8.22 | **certified** (V2: check timeout) | 3.7 → 2.2 |
| f3d_g6_1 | 1.09 | 2.45 | 4.98 | 9.88 | **certified** | 4.8 → 2.4 |
| f3d_g6_11 | 0.99 | 2.22 | 4.93 | 9.47 | **certified** | 4.8 → 2.2 |
| f3d_g6_38 | 1.29 | 2.96 | 4.41 + | 10.06 | check timeout | 18.6 → 2.9 |
| f3d_g8_33 | 3.01 | 5.63 + | – | 10.07 | emit timeout | 139.0 → 7.7 |
| f2_g7_29 | 3.33 | 5.22 + | – | 10.06 | emit timeout | 164.3 → 7.3 |

## Reading

* **Emission from the route's kind of work is cheap and exact.**
  * The certificate is byte-identical on all 33 sources.
  * Emission is 9.5× cheaper overall, and up to 22× on the largest
    sources.
  * Emission no longer limits all but 2 sources.
* **The checker is now the bottleneck.** 27 of the 29 failures time out in
  the check. The checker replays every representative kernel, which is the
  cost emission just shed. Its independence from the router's assembly is
  deliberate: assembly rests on the locality premise.
* **Levers left within one deadline.**
  * Check assembled kernels plus one replayed probe per (group, cover). This
    would use F81's locality check as part of the proof instead of
    replaying every kernel, so it needs V14's control first.
  * Use V5's RUP parts (clash, covering) with PR lines per case.
  * Cut the fixed ~1.4 s of imports and loading.
