# B4 — The frozen separator rule on a fresh non-selector holdout

Written by Opus (Claude Opus 5.5), 2026-12-07. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`.
* **Command (~15 min, mostly baselines):** `python3 -m experiments.claude_b4_fresh_holdout`
* **Code:** [`experiments/claude_b4_fresh_holdout.py`](../../experiments/claude_b4_fresh_holdout.py).

## Frozen before generating inputs

The script asserts these file hashes before generating anything:
* **Rule:** `separator_route` in
  [`claude_b2_separator_decide.py`](../../experiments/claude_b2_separator_decide.py)
  (sha256 `d9c96d32…`) and its recognizer in `claude_b1_separators.py`
  (sha256 `fe934340…`).
  * It finds an articulation point or a balanced two-variable separator from
    the raw CNF.
  * It computes exact per-assignment component messages with complete DPLL.
  * It reuses messages only through a checked bijection.
  * It returns a lifted model or a Z3-checked refutation table.

  The only change before freezing was to return the lifted model, so that
  `trial` checks it on the original clauses.
* **Limits:** ten CPU seconds per arm per input; separators of size ≤ 2.

## Fresh inputs

The seeds have never been used before in this project. Every input's sha256
is in the command output.

| class | generator | count |
|---|---|---:|
| positive family | `control(seed, n, sep, repeat)`, seeds 200–203, $n\in\{48,80\}$, sep ∈ {1, 2}, repeat ∈ {no, yes}, each under a **fresh signed shuffle** (5,000,000 + index) | 32 |
| interface perturbation | the same 32 members plus three random 3-clauses spanning both sides, same shuffles | 32 |
| ordinary random 3-CNF | $n\in\{48,80\}$, ratios 4.0 and 4.6, seeds 300–305 | 24 |

* **Truth:** Z3.
* **Arms:** the frozen rule; the router portfolio `layer_route(completion=True)`;
  the block-forest join `bridge_portfolio`.

## Results

| class | verdict | inputs | frozen rule decides | baselines decide | overlap | **new only** | unknown | rule recognized | rule wrong | timeouts (rule / router / forest) | rule CPU on misses (max / total) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| positive (shuffled) | SAT | 27 | **27** | 8 | 8 | **19** | 0 | 32 / 32 | 0 | 0 / 0 / 0 | — |
| positive (shuffled) | UNSAT | 5 | **5** | 2 | 2 | **3** | 0 | | | | |
| perturbed interface | SAT | 26 | 0 | 6 | 0 | 0 | 20 | **0 / 32** | 0 | 0 / 0 / 0 | 0.61 s / 9.1 s |
| perturbed interface | UNSAT | 6 | 0 | 2 | 0 | 0 | 4 | | | | |
| random 3-CNF | SAT | 13 | 0 | 4 | 0 | 0 | 9 | **0 / 24** | 0 | 0 / 0 / 0 | 0.37 s / 4.0 s |
| random 3-CNF | UNSAT | 11 | 0 | 0 | 0 | 0 | 11 | | | | |

* **Positive family:** the rule recognizes **all 32** freshly shuffled
  members and decides both verdicts correctly, 27 SAT with lifted models and
  5 UNSAT with checked refutation tables. **22 are new-only**: the existing
  portfolio decides 10 of them.
* **Perturbed interface:** three crossing clauses destroy every separator of
  size ≤ 2. Recognition then correctly declines all 32, charging at most
  0.61 s per input for the exhaustive pair search. The baselines decide 8 of
  them; 24 remain unknown. The rule's gain is entirely tied to the interface.
* **Random 3-CNF:** recognition declines all 24, at most 0.37 s each. 4 SAT
  inputs are decided by the baselines, and 20 remain unknown, including all
  11 UNSAT.
* **Correctness:** no wrong answer and no timeout in any arm.

**Archived inputs, quantified separately.** On the 61 historical and random
non-selector misses, the same recognizer declined **61 / 61**
([B1](2026-12-06-B1-separators.md)): primal connectivity there is
$\kappa=\delta\ge4$. The frozen rule therefore adds **zero** decisions to the
archive, and all of its measured gains are on separator-bearing inputs.

## Conclusions

* **The rule generalizes to unseen, shuffled members of its family:**
  32 / 32, both verdicts. Its contribution to the union is real but narrow:
  it decides inputs with a separator of size ≤ 2, and nothing else.
* **Its miss cost is bounded and small:** at most 0.61 s per input at
  $n\le80$, from the $O(n^2)$ pair search. A lazy dispatch on a cheap
  verified connectivity certificate could skip the pair search. Minimum degree alone cannot certify this: two copies of $K_4$ sharing one vertex have minimum degree three and an articulation point.
* **Reuse:** reuse needs an order-preserving bijection, and under these
  fresh signed shuffles it did not fire (B2 limitation). Decisions came from
  decomposition alone.

## Limits

* Sizes 48 and 80 only, with 4 seeds per configuration. The perturbation
  uses 3 crossing clauses; the minimum number needed to destroy the interface
  was not measured.
* The random class at ratio 4.6 is mostly UNSAT and undecided by every arm.
  That is the known hard remainder.

The December 7 review reproduced all verdict and coverage counts. One random input reached the existing completion router’s CPU cutoff in the replay. The frozen separator arm had zero timeouts. [Per-arm records](../../experiments/results/cnf-opus-dec07-review/replay.json)
