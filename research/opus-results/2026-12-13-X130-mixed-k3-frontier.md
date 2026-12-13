# X130: mixed k = 3 certifies at every n up to 48 given time; proofs grow linearly, CPU about n², and on renamed inputs ordering becomes the largest stage

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X130 (growing-family bound, after X122 / X124 / X127).

## Setup (`experiments/claude_x130_mixed_k3_frontier.py`)

* **Worker.** X122's stage profile (X118's worker with X122's pigeon walk), one cold process per input, RLIMIT_CPU = 300 s, each class's CDCL capped at 120 s.
* **Inputs:** G1 sinz/adder, G2 order/commander/totalizer and G3 bubble/sinz/commander at k = 3, n = 24, 32, 40, 48. Each as its base bytes and as X75's transform at seed 130130.
* **Load.** About 20, 3 jobs.
* **Run:**
  * **command:** `python3 -m experiments.claude_x130_mixed_k3_frontier WORKDIR`;
  * **base:** `a141f539`.
* **Results files:**
  * `run.jsonl` sha256 `6dec680e…b348`;
  * `run.json` sha256 `2ec1620f…8b29`.

## Result: 24 / 24 certificates verified (none incomplete)

**Total route CPU (base → renamed):**

| family | n = 24 | 32 | 40 | 48 | fitted exponent, base / renamed |
|---|---|---|---|---|---|
| G1 | 2.3 → 4.8 s | 4.1 → **12.1** | 5.3 → **14.9** | 8.4 → **21.0** | 1.77 / 2.06 |
| G2 | 2.8 → 5.2 | 4.9 → 8.9 | 6.2 → **15.7** | **10.4** → **24.4** | 1.79 / 2.25 |
| G3 | 3.3 → 6.6 | 6.1 → **10.6** | 9.6 → **18.2** | **14.4** → **23.5** | 2.11 / 1.89 |

**Largest per-class proof (lines, base / renamed):**

| family | n = 24 | 48 | fitted exponent, base / renamed |
|---|---|---|---|
| G1 | 836 / 1,086 | 2,096 / 2,420 | 1.28 / 1.05 |
| G2 | 1,186 / 1,095 | 2,393 / 2,694 | 0.93 / 1.29 |
| G3 | 1,186 / 1,230 | 2,413 / 2,635 | 1.03 / 1.14 |

**Stages on renamed inputs, from n = 24 to n = 48:**

* **ordering** (X103, first-largest): 1.4–1.9 s → **8.6–10.0 s**, about n^2.7;
* **per-class CDCL + trim:** 1.6–3.3 s → 5.4–9.8 s;
* **v4 verify:** 0.7–1.4 s → 3.1–4.2 s.

**The first stage to pass v7g's 8 s shape slice:**

| renamed n | stage |
|---|---|
| 32 | CDCL (G1, G3) or verify (G2) |
| 40 | CDCL |
| 48 | ordering |

On base bytes, nothing passes 8 s up to n = 40 except G3 (verify). At n = 48 it is verify or CDCL (G2 10.4 s, G3 14.4 s).

## Consequence

* **The certificates themselves scale near-linearly.** With X122's walk the renamed proofs are within 1.0–1.3× of source order at every n here, and per-class lines grow with exponent 0.9–1.3. So the frontier is CPU, not proof size or structure.
* **Total CPU grows about n², with three super-linear parts:**
  * per-class CDCL plus RUP trim: lines × UP cost per line, and both grow;
  * verify: the same UP work again;
  * on renamed inputs, the canonical ordering, about n^2.7.
* **A cap problem v7g does not show directly.** G1's adder class at n = 48 has 3,262 local clauses, above v7g's 2,200-clause canonical-order cap. So v7g would not order those holes at all and could not certify renamed G1 at n = 48 even with more time.
* **Levers, measurable separately:**
  1. **cheaper ordering at m ≥ 97** (incremental refinement in place of per-child refinement, X108's open remainder);
  2. **class proofs reused across sizes.** The class structure is the same for every n, but the proofs differ, so this needs parametrized lemmas (as W112 / X117 did for adders);
  3. **v5's cheaper verify (X126),** which saves 15–30% of the verify stage.

## Files

* Code: `experiments/claude_x130_mixed_k3_frontier.py`
* Results: `experiments/results/x130-mixed-k3-frontier/run.jsonl`, `run.json`
