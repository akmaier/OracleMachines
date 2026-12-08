# F97: cheaper normalization of assembled kernels

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F95.

* **Base revision:** `fc6a1f0b`.
* **Replay command (~10 min):** `python3 -m experiments.claude_f97_cheaper_normalize`
* **Code:** [`experiments/claude_f97_cheaper_normalize.py`](../../experiments/claude_f97_cheaper_normalize.py).
* **Output:** [`run.json`](../../experiments/results/claude-f97-cheaper-normalize/run.json).

## Setup

* **Inputs.** Every surviving cover of F95's 27 refutations: F76's 18
  g = 10 and F83's 9 decided family-2. That is 3,911 kernels.
* **Kernels.** Assembled as in F90, as the raw clause list in block order.
* **Three variants:**
  * **baseline:** `N0 = physical_normalize(raw)`, then `strong_unsat`'s
    tail (further layers, then the selector);
  * **lever 2, dedup:** `N2 = physical_normalize(list(dict.fromkeys(raw)))`.
    N2 must equal N0;
  * **lever 1, skip:** the tail runs directly on the raw list. The verdict
    must equal the baseline's.

## Results

| set | kernels | raw → deduplicated clauses (mean) | N2 = N0 | skip: same verdict | normalize (baseline → dedup) | tail (normalized → raw) |
|---|---:|---|---:|---:|---|---|
| g = 10 | 2,486 | 1,739.7 → 178.8 | **2,486** | 2,486 | **2.90 → 0.71 ms** | 2.90 → 4.94 ms |
| family 2 | 1,425 | 1,312.8 → 115.3 | **1,425** | 1,425 | **2.20 → 0.50 ms** | 1.83 → 3.59 ms |

All 3,911 kernels are refuted in the baseline.

## Reading

* **Lever 2 (deduplicate first) is a clean win.**
  * Assembled kernels repeat most clauses: about 90 % are duplicates,
    because many tables give identical clauses.
  * Deduplicating first leaves the normalized kernel **identical on all
    3,911** and makes normalization **about 4× faster**.
  * It saves about 2.2 ms per kernel, about a quarter of F92's per-kernel
    cost (F96: about 7 ms).
* **Lever 1 (skip the first normalization) is rejected.** Verdicts are
  unchanged, but the tail is slower on the raw list (4.9 against 2.9 ms),
  because the later layers' discover/replay pay for the duplicates. It
  also changes what the kernel hash means.
* **Further step:** deduplicate during assembly (collect clauses in an
  insertion-ordered set) to also save building the duplicates.
* **F98** is added: F92's step with deduplicated assembly, measured end to
  end. In particular, does it bring family 2's g = 8 pair (27 s in F96)
  closer to the budget?
