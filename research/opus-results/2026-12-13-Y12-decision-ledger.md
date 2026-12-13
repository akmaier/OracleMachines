# Y12: decision ledger for the next review: X4 and X13 joined to raw bytes, one portfolio vs one baseline each

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y12 (December 12 review, after X4, X13 and Y3).

## What the ledger holds (`experiments/claude_y12_decision_ledger.py`)

* **Inputs.** Two panels of held-out raw sources, joined to their generated files:
  * **X4:** 54 renamed W111 inputs;
  * **X13:** 96 inputs of the locked holdout.
* **Per row:**
  * stable id;
  * **byte sha256**, recomputed from the panel file;
  * **declared normalized hash** (Y3's `source_hash(physical_normalize)`);
  * the hash stored in the original ledger;
  * base, presentation and truth;
  * every arm's result;
  * two flags per arm:
    * **single_budget:** one cold clock;
    * **compiled_state:** state prepared outside the query, here X4's supplied generator map;
  * an evidence link (ledger file and line).
* **One frozen portfolio against one baseline per panel:**
  * **X4:** v7 (X105) against **W114's cold union**, which is a union of independent 10 s attempts, so `single_budget = false`;
  * **X13:** v7 against **v6** (X99), both single-budget frozen portfolios.
* **Run.**
  * **Command:** `python3 -m experiments.claude_y12_decision_ledger SCRATCH`
  * **Base:** `f0ec0cd8`.
  * **Counting and hashing only;** no new solver runs.
* **Results files:**
  * `ledger.jsonl` sha256 `300d24f5…dfdf`;
  * `summary.json` sha256 `a74ed683…51ed`.

## Identity

| check | result |
|---|---|
| rows | 150 |
| byte sha256 = the original ledger's sha256 | **150 / 150** |
| distinct inputs (normalized hash) | 54 (X4) + 96 (X13); no duplicates |

## X4: v7 vs W114's union (independent budgets)

* **Units.** 9 bases × UNSAT / SAT sibling × 3 renamed transforms. There is no untransformed presentation, so "first" means transform 0. Base units are 18 (base × truth).

| level | v7 | W114 union |
|---|---|---|
| presentations (54) | **54** | 20 |
| base units, first presentation (18) | **18** | 7 |
| base units, any presentation (18) | **18** | 7 |
| base units, all presentations (18) | **18** | 6 |
| SAT (27) | 27 | 20 (all 20 also v7) |
| UNSAT (27) | **27** | 0 |

* **Portfolio vs baseline:**
  * v7 only: 34;
  * W114 only: 0;
  * certified **only with independent budgets:** none;
  * certified **only with compiled state** (the supplied map): none. The blind arm and v7 certify everything the map arm certifies.
* **Single-budget complement:** empty. Every X4 input is certified by a single-budget arm without compiled state.

## X13: v7 vs v6 (both single-budget frozen portfolios)

| level | v7 | v6 |
|---|---|---|
| presentations (96) | **81** | 69 |
| bases, first presentation (24) | 23 | **24** |
| bases, any presentation (24) | 23 | **24** |
| bases, all presentations (24) | **19** | 15 |
| SAT (48) | 48 | 48 (48 both) |
| UNSAT (48) | **33** | 21 (20 both) |

* **Portfolio vs baseline:** v7 only 13; v6 only 1, the X105 / X13 gate flaw on `F1_k3_n32_unsat_base`, which Y2's v7b fixes.
* **Single-budget complement (no arm certifies), 14 rows, all UNSAT:**
  * F1 k = 3, n = 32, transforms 0–2;
  * F2 k = 2, n = 32, transforms 0–2;
  * F2 k = 3, n = 16, transforms 1–2;
  * F2 k = 3, n = 32, transforms 0–2;
  * F3 k = 3, n = 32, transforms 0–2.
* **Neither independent budgets nor compiled state is involved;** both arms are single-clock.

## For the review

* **Every result in these two panels is attainable by a single-budget arm without compiled state.** No certification rests on an independent-budget union or on a supplied map.
* **Denominators.**
  * X4's base units include truth: 9 bases × 2.
  * X13 counts 24 bases at four presentations each.
  * At the base level v7 is ahead only on "all presentations" (robustness, Y1). On "first" and "any" it is −1 on X13, which v7b removes (Y2).
* **The checked complement for the next round is the 14 X13 UNSAT rows above:** k = 3, n = 32 and F2's n = 32, renamed. They belong to Z1's canonical-search cost and X100's per-source cost.

## Files

* Code: `experiments/claude_y12_decision_ledger.py`
* Results: `experiments/results/y12-decision-ledger/ledger.jsonl`, `summary.json`
