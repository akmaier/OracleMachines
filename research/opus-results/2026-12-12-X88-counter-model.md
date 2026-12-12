# X88: hole-guided models for W24's SAT totalizers: 18 / 18, faster than v3 on each

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X88 (SAT witness, after W116).

## Context

* **The gap here is speed, not coverage.**
  * W116 declines W24's 18 SAT totalizer sources at its structure step, since they have no UNSAT capacity count.
  * v3 / v4 already certify all 18 by pair-first in 0.65–2.9 s (X85 / X86).
  * So this is a measured alternative: a direct witness from the hole structure, with no generator labels.

## Method (`experiments/claude_x88_counter_model.py`)

1. **Holes.** X60's `holes_of` gives the pigeon family and each hole's literals and local clauses.
2. **Capacity.** For each hole shape class (v4 `canon_signed`), find the largest c such that setting c of the hole's literals true and the rest false leaves the local clauses UP-consistent. Binary search; −1 when even c = 0 conflicts.
3. **Placement.** Capacitated bipartite matching of pigeons to holes (augmenting paths), each pigeon through one of its own literals.
4. **Completion.** All hole literals are fixed (placed true, others false), then V89's CDCL runs on the source plus these units.
   * The plan used the recovered tree to set registers bottom-up. Unit propagation sets the totalizer registers anyway (0.004–0.33 s), so the CDCL handles any residual.
5. **Check.** An oracle-model-1 file, checked by `verify_model.py` on the source bytes.

* **Protocol:** cold process, RLIMIT_CPU = 10 s, sequential, load about 20.
* **Inputs:** all 380 W24 sources, bytes unchanged.
  * The headline is the 36 totalizer sources (18 SAT, 18 UNSAT siblings).
  * The rest test generality on untouched families.
* **Comparator:** v3's route and CPU (X85, same bytes).
* **Command:** `python3 -m experiments.claude_x88_counter_model W24DIR`
* **Base:** `806c887a`.
* **Cost:** about 8 min.
* **Results files:**
  * `run.jsonl` sha256 `db14cf2e…0398`;
  * `run.json` sha256 `b99a5116…4623`.

## Result: 0 wrong models, 0 rejected

### Totalizers

* **18 / 18 SAT sources get a checked model, each faster than v3.**
  * The median is 0.56 s against v3's 0.92 s.
  * The largest is `totalizer_4_48_1`: 1.25–1.29 s against v3's 2.88–2.91 s.
  * The capacity probe finds k (2, 3 or 4) in one class per source.
* **All 18 UNSAT siblings end with `no placement`.** With kn + 1 pigeons and total capacity kn, there is no matching, so no model is possible.

| totalizer (k, n) | v3 (pair-first) | X88 |
|---|---|---|
| 2, 12 / 24 / 48 | 0.65–0.68 / 0.75–0.77 / 1.18–1.20 s | 0.49–0.53 / 0.54–0.56 / 0.76 s |
| 3, 12 / 24 / 48 | 0.72–0.73 / 0.85–0.92 / 1.87–1.95 s | 0.49–0.50 / 0.55 / 0.93–1.00 s |
| 4, 12 / 24 / 48 | 0.74–0.75 / 1.07–1.08 / 2.88–2.91 s | 0.49 / 0.63–0.64 / 1.25–1.29 s |

### All of W24 (generality)

* **82 / 226 SAT sources get a checked model,** all faster than v3, which certifies all 82 as well. The covered families are sinz, totalizer, bubble and commander (18 each), the `wphp_*` variants (8), and `q5_bimander_noise0` (2).
* **Not covered:**
  * **No hole structure (capacity −1 or 0, `no placement`):** random3, planted3 and v54 (78 in all), every noise1 `q*` source, and the remaining `q*` bimander / product noise0 sources.
  * **W23 adder / order and W21 `q*` binary / product noise0 (`complete failed` or `timeout`, 39):** these are not pigeonhole instances. `holes_of` finds one "pigeon" clause and one "hole" holding 99.9–100 % of the clauses, and the model needs one specific literal of that clause, not "any one". (Corrected after X95. An earlier version of this doc blamed an over-estimating UP capacity probe; X95's check found the UP capacity of 1 formally right and no assignment of the probed form satisfiable.)
* **UNSAT sources: 0 / 154 models.**
  * no placement 118;
  * complete failed 34;
  * timeout 2.

## Consequence

* **For tree-like counters (totalizer, Sinz, bubble, commander), a hole-guided model is the cheapest SAT witness measured on W24.** It costs about Python start-up plus 0.1–0.8 s, about 2× faster than pair-first at n = 48. It needs no CDCL search, because unit propagation completes the registers.
* **The method needs a genuine pigeon family.** A guard of at least 2 pigeons and 2 holes would decline the degenerate one-pigeon, one-hole structures at once; they fall through to pair-first or CDCL (X95).
* **As a policy step** it would only save time (≤ 1.6 s per source), not add certifications. It is safe as a pre-step on sat-shape inputs, since a `no placement` or a failed completion falls through.

## Files

* Code: `experiments/claude_x88_counter_model.py`
* Results: `experiments/results/x88-counter-model/run.jsonl`, `run.json`
