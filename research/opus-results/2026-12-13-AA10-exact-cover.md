# AA10: on a frozen exact-cover / scheduling family without a pigeonhole generator, v7j, v7 and cold CDCL each decide all 20 bases; the family does not discriminate, and 4 of its 5 parity instances are trivially UNSAT

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA10.

## Family and protocol (`experiments/claude_aa10_exact_cover.py`; frozen and committed before generation in `1f00b161`)

**Families:**

| family | construction | truth |
|---|---|---|
| `ec_planted` | exact cover by triples, u ∈ {24, 30, 36, 42, 48}: a hidden partition of U into triples, plus 2u/3 random triples; per element, "at least one triple" plus pairwise "at most one" | SAT |
| `ec_parity` | u ∈ {25, 31, 37, 43, 49} (≡ 1 mod 3), u random triples | UNSAT by counting |
| `col_planted` | scheduling as 3-colouring, n ∈ {40 … 80} jobs: one-hot slots, edges only between different hidden colour classes, average degree 4.2 | SAT |
| `col_dense` | random graph, average degree 6 | from a 300 s CDCL run: **all 5 UNSAT** |

* **Size:** 20 bases, one seed each (`aa10:family:size`), base bytes only.
* **Arms, unchanged, manifests checked:** v7j (X125 v7i), v7 (X105), and cold V89 CDCL. One cold process per arm per base, RLIMIT_CPU = 10 s, truth withheld.
* **Discovery only.** No arm receives the generator or its hidden solution, so every decision is discovery.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa10_exact_cover run WORKDIR`;
  * load about 5–10.
* **Results files:**
  * `run.jsonl` sha256 `001a2196…0733`;
  * `run.json` sha256 `247544b3…50f2cd`.

## Result: 0 wrong in every arm

| family | bases | truth | v7j | v7 | CDCL | v7j routes (CPU) |
|---|---|---|---|---|---|---|
| ec_planted | 5 | SAT | 5 | 5 | 5 | v67 ×4, pair-first ×1 (0.44–0.80 s) |
| ec_parity | 5 | UNSAT | 5 | 5 | 5 | w8 ×5 (0.44–0.45 s) |
| col_planted | 5 | SAT | 5 | 5 | 5 | v67 (0.88–2.11 s) |
| col_dense | 5 | UNSAT | 5 | 5 | 5 | v67 (0.46–5.43 s) |
| **total** | **20** (10 SAT, 10 UNSAT) | | **20** | **20** | **20** | |

* **Per-base intersections are complete.** No base is decided by one arm and missed by another (v7j vs CDCL, v7j vs v7: no differences). Cold CDCL decides every base in about 0.4 s of CPU, most of it start-up.
* **The family is too easy at these sizes to show a transfer effect,** either way. The X127 gains came from renamed pigeonhole mixes, which have no counterpart here. These formulas need neither the canonical order nor the shape route: v7j's answers come from v67 / w8 / pair-first, the same routes as v7.
* **A flaw in the parity family, found after the run.**
  * With u random triples, an element can lie in no triple. The generator then emits an **empty clause**, which makes the instance trivially UNSAT.
  * This holds for 4 of the 5 parity bases (u = 25, 37, 43, 49). Only `ec_parity_31` is a genuine counting instance, and all three arms decide it too.
  * The frozen generator is kept as committed; the flaw is reported, not patched.

## Consequence

* **No evidence of a regression or a gain outside the generator families.** On exact cover and 3-colouring scheduling CNFs, v7j behaves like v7 and like plain CDCL, decides both truth values, and gives no wrong answer.
* **A discriminating transfer test needs harder instances of the same families.** For example, planted exact cover near its threshold at u ≥ 120, parity instances with every element covered at least twice, and 3-colouring near average degree 4.6. That needs a new frozen protocol, since this one is spent.

## Files

* Code: `experiments/claude_aa10_exact_cover.py`
* Protocol: `experiments/results/aa10-exact-cover/protocol.json`
* Results: `experiments/results/aa10-exact-cover/run.jsonl`, `run.json`
