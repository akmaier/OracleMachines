# X4: two renamed roles per row: blind correspondence certifies 27 / 27, W114's routes 0 / 27

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X4 (first priority in the December 12 review).

## Panel (`experiments/claude_x4_role_correspondence.py`; maps withheld from the blind arms)

* **Bases.** W111's modulo-totalizer weak PHP at (k, p) ∈ {(2, 2), (3, 2), (3, 3)} and n ∈ {8, 16, 32}, 9 in all.
  * Each base is UNSAT (m = kn + 1).
  * Each also has a SAT sibling with the last pigeon clause dropped (kn pigeons to place).
* **Transforms.** Three per source (seeds recorded), 54 inputs in all. Each applies:
  * a row-preserving permutation of pigeon rows and hole columns, x(i, j) → x(π(i), σ(j));
  * **two local roles per row, remapped independently:** in every hole the remainder registers r_N of all internal nodes are permuted among themselves, and so are the quotient registers q_N;
  * a random relabelling of every auxiliary variable, a sign flip per variable, and a clause shuffle.
* **Truth.** The composite map is checked to be a bijection on variables, so it acts consistently at every interface and the transformed truth equals the base's.
* **Maps.** They are written beside the panel and read only by the supplied-map control.

## Arms (cold, RLIMIT_CPU = 10 s per worker)

| arm | what it does |
|---|---|
| **map** (positive control) | W111's explicit proof on the base (hole 0, the other holes as refs), or a placed base model completed by V89, **transported through the map** to the transformed variables. The verifier's tree registers are renumbered above the transformed top. It is checked on the transformed bytes by `verify_certificate_v4` / `verify_model`. |
| **blind** | X87's canonical order on split source-order classes (holes ≤ 1,200 local clauses), X98's batch recovery and W116's tree proof, with no map. Search work is reported: refinements, automorphisms found, ordering CPU. |
| **v7** | X105's frozen policy (manifest checked), which also covers the SAT siblings |
| **w114** | W114's cold union on the bytes: W31's routes w8b, v85, cdcl, then W98's unflip worker plain-first and pigeon-first. Each attempt has its own 10 s, so this is a union of independent budgets, as in W114. |

* **Command:** `python3 -m experiments.claude_x4_role_correspondence WORKDIR`
* **Base:** `0154f730`.
* **Cost:** about 35 min, 3 jobs.
* **Results files:**
  * `run.jsonl` sha256 `6e3fe315…8a03`;
  * `run.json` sha256 `1e9cc1c1…50fe`.

## Result: 0 wrong, 0 rejected

| | map | blind | v7 | W114 union |
|---|---|---|---|---|
| UNSAT (27) | **27** | **27** | **27** | **0** |
| SAT siblings (27) | 27 | — (refutation only; declines at structure) | 27 | 20 (open at n = 32 for (2, 2) ×1, (3, 2) ×3, (3, 3) ×3) |

* **Transport works for both certificate and model.** The supplied-map control certifies all 54 inputs in 0.42–0.87 s total CPU. Its proof is W111's (71–238 lines at n ≤ 16) with renamed literals and renumbered verifier registers. Its model is the base placement mapped back through the bijection.
* **Blind correspondence certifies every UNSAT input without the map.**
  * Every transform splits X60's source-order classes into one per hole (8, 16 or 32).
  * X87's canonical order brings them back to **1 class**, and W116 then recovers the remainder / quotient / carry roles from the clauses alone.

| n | refinements | ordering CPU | total CPU |
|---|---|---|---|
| 8 | 182–225 | 0.05–0.09 s | 0.5–0.6 s |
| 16 | 826–915 | 0.28–0.55 s | 0.7–1.1 s |
| 32 | 3,599–3,782 | 2.0–4.4 s | 2.7–5.3 s |

  * Most of the search work is the first hole's search; later holes match it by early exit.
* **Nonunique correspondences are the rule.** In every source the first hole's canonical search found 12–60 automorphisms (58–60 at n = 32), so each row has many equally valid correspondences to the base.
  * Any of them yields a valid certificate. The canonical leaf picks one, and the verifier accepts the result.
  * Proof lines vary slightly between transforms of the same base (for example 84 / 84 / 98 at (2, 2, 8)). The likely cause is that W116 orders equal-size children by variable number; this is inferred.
* **W114's union certifies none of the 27 UNSAT inputs.** W114 got 13 / 30 on its own panel, which used only signed renamings. The role remapping plus shuffle defeats its routes (w8b, v85, cdcl, unflip).
  * It solves 20 / 27 SAT siblings, failing on 7 at n = 32 ((2, 2) ×1, (3, 2) ×3, (3, 3) ×3).
* **v7 = blind on UNSAT.** It certifies all 27 through `tree+canon`, its gate firing on the split classes, and all 27 SAT siblings.

## Consequence

* **Two independently renamed roles per row are recovered blind** at the measured sizes (n ≤ 32) on a new encoding. The search cost is the canonical order's first-hole search, about n refinements per level, and stays inside one clock up to n = 32 (≤ 5.3 s).
* **The supplied-map control confirms the panel is well-formed** and that certificates and models transport through such maps. The blind arms match it on UNSAT.
* **Open.** The blind arm has no SAT side; v7 covers it through pair-first. Larger n, and encodings where the role maps are not plain permutations within a role, remain untested. Y9 (ambiguous rows that a shared interface disambiguates) is the next test.

## Files

* Code: `experiments/claude_x4_role_correspondence.py`
* Results: `experiments/results/x4-role-correspondence/run.jsonl`, `run.json`
