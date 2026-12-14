# X179: on a full class cache, canonical ordering dominates every query (44–60 % of CPU; 3.7 s at S1 n = 48 to 10.9 s at S2 n = 64) and v4's RUP check is second (19–36 %); together they are 70–79 %, and the cached query grows as about n^2.2 (S1) to n^2.8 (S2)

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X179.

## Setup (`experiments/claude_x179_cached_stage_costs.py`, base `6948b71f`)

* **One query per case, timed stage by stage** on a full class cache, with v6's RUP checker installed (as v7k10's worker). The stages:
  * X152 pipeline: parse, holes, split, order (X103 canonical search against the cached pre-walk forms), classes_walk;
  * transport;
  * certificate write;
  * v4 verify, split into `verify_rup` (time inside `check_rup`) and `verify_rest`.
* **Cases:**
  * renaming t3 of each X168 group (S1 / S2, n = 48 / 56) on X174's final cache;
  * S1 / S2 at n = 64 (X58 k = 3, X75 seeds 179179 + t; t3 hashes `5007f691…`, `1505013f…`). The cache is first filled by X174's sidecar on renaming t0 (no clock): S1 44.5 s CPU (4 classes), S2 89.6 s (5 classes). Then t3 is timed.
* **Results files:** `run.jsonl` (`fddb55ff…`), `run.json` (`ce0adaf1…`).

## Result: all 6 queries verified, every class a cache hit

CPU in seconds:

| case | local max | proof lines | parse | holes | split | **order** | walk | transport | write | **verify_rup** | verify_rest | **total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 n48 | 1,711 | 9,208 | 0.09 | 0.27 | 0.68 | **3.69** | 0.32 | 0.11 | 0.07 | **2.64** | 0.60 | **8.45** |
| S2 n48 | 3,262 | 11,308 | 0.17 | 0.41 | 1.16 | **5.70** | 0.52 | 0.17 | 0.12 | **3.25** | 0.96 | **12.45** |
| S1 n56 | 1,999 | 12,936 | 0.16 | 0.32 | 1.03 | **5.83** | 0.46 | 0.21 | 0.11 | **4.80** | 0.85 | **13.77** |
| S2 n56 | 3,871 | 13,999 | 0.22 | 0.56 | 1.80 | **8.30** | 0.77 | 0.23 | 0.15 | **4.40** | 1.56 | **17.99** |
| S1 n64 | 2,287 | 11,628 | 0.17 | 0.46 | 1.38 | **8.35** | 0.65 | 0.20 | 0.14 | **3.19** | 1.17 | **15.72** |
| S2 n64 | 4,368 | 18,401 | 0.27 | 0.72 | 2.22 | **10.85** | 0.91 | 0.38 | 0.21 | **9.84** | 2.08 | **27.47** |

**Growth exponents, n = 48 → 64:**

| | total | order | verify_rup | split | verify_rest |
|---|---|---|---|---|---|
| S1 | 2.16 | 2.84 | 0.66 | 2.49 | 2.34 |
| S2 | 2.75 | 2.24 | 3.85 | 2.26 | 2.69 |

The RUP exponents follow the transported proof size, which is not monotone in n for S1.

## Reading

* **Ordering dominates in every case,** even though all pre-walk forms are already in the known set.
  * X103's early exit on a known form does not make ordering cheap here: 3.7 s at S1 n = 48 is the same order as a cold ordering (X168 measured 4–6 s).
  * So the canonical search spends most of its time before it reaches a first leaf (refinement), not in exploring alternatives.
* **v4's RUP check of the transported class proofs is second,** at 2.6–9.8 s. It tracks proof length (9k–18k lines).
* **The other stages are ≤ 2.2 s each,** about 20–25 % of the total together.
* **The 10 s clock is reached by S1 n = 48 only.** Even with ordering free, S2 n = 56 would need 9.7 s and S2 n = 64 16.6 s.

## Consequence

The two levers for cached queries at n ≥ 48 are:

1. **A cheaper presentation-invariant class key than full canonical ordering.** For example, a per-hole invariant hash plus a stored witness permutation checked by v4's ref / canon test, so that ordering is replaced by matching against cached classes.
2. **Shorter class proofs to transport** (or a cheaper RUP pass), e.g. smaller trimmed proofs from a second trim pass in the sidecar, which has no clock.

Both are bounded by what remains (about 20–25 % of today's cost): roughly n ≤ 64 for S1, n ≤ 56 for S2 within 10 s. That is **X180**.

## Files

* Code: `experiments/claude_x179_cached_stage_costs.py`
* Results: `experiments/results/x179-cached-stage-costs/run.jsonl`, `run.json`
