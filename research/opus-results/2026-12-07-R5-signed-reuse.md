# R5: reusing a separator message across shuffled components

Written by Opus (Claude Opus 5.5), 2026-12-07.

* **Base revision:** `f74101d7`.
* **Command (41 CPU s):** `python3 -m experiments.claude_r5_signed_reuse`.
* **Code:** [`experiments/claude_r5_signed_reuse.py`](../../experiments/claude_r5_signed_reuse.py).
* **Output:** [`experiments/results/claude-r5-signed-reuse/run.jsonl`](../../experiments/results/claude-r5-signed-reuse/run.jsonl).
  It contains 96 rows with source hashes, the checker self-test, and the full
  dump.

## Method

* **Map discovery.** A reuse map is a signed variable bijection σ that maps
  component j's clause set onto component i's and fixes every separator
  literal pointwise and with its sign.
  * Each component becomes a literal/clause graph.
  * Every separator literal gets its own colour, so any colour-preserving
    isomorphism fixes the boundary.
  * Candidate pairs are prefiltered by invariants and a WL hash. VF2 then
    proposes σ.
  * **The checker** requires preserved complements, a bijection, a fixed
    boundary, and σ(C_j) = C_i clause by clause.
* **Why reuse is sound.** If σ fixes S, then (C_i ∧ b) = σ(C_j ∧ b) for every
  boundary assignment b. The message is reused, and a model is transported
  through σ and checked on C_i ∧ b.
* **Unsound comparison mode, `boundary_free`.** Separator literals share one
  colour, so σ may flip a boundary sign. This mode is run only to show what the
  wrong-sign control exposes.
* **Held-out panel.** The seeds 400–407 are new and run through the B2
  generator. n is 48 or 80 and |S| is 1 or 2, giving 32 repeated pairs. Each
  pair uses a fresh signed shuffle numbered 6,000,000 + k.
  * **perturbed:** the copy has one private literal negated.
  * **wrong_sign:** every separator literal of the copy is negated.
  * In total there are 96 inputs, each found with 2 components and its planted
    separator size. Every verdict from the message table equals Z3's.

## Results

| class | inputs | maps accepted (fixed S) | false matches (fixed) | DPLL calls saved | CPU: discovery + reuse vs direct | `boundary_free` accepted / false matches |
|---|---:|---:|---:|---:|---|---|
| repeated (shuffled) | 32 | **32** | **0** | 96 of 192 | 1.145 s vs 0.154 s | 32 / 0 |
| perturbed (one private sign) | 32 | 0 (rejected at invariant/WL, 0 VF2 calls) | 0 | 0 | 0.320 s vs 0.154 s | 0 / 0 |
| wrong boundary sign | 32 | **0** | 0 | 0 | 0.314 s vs 0.154 s | 32 / **82 of 96 reused messages** |

* **Reuse survives signed shuffles.** The boundary-fixing discovery accepts a
  checked map on 32/32 held-out repeated pairs. The order-preserving check of
  B2/B4 accepted 0/24 under shuffle. Every reused message equals the directly
  computed one, and every transported model satisfies its component under its
  boundary.
* **The wrong-sign control needs the boundary to be fixed.** The fixed-S
  discovery rejects all 32 inputs. A map allowed to flip the separator is
  accepted on all 32 and produces 82 false messages or failed models out of 96
  reused entries. On these inputs both verdicts exist: 22 UNSAT and 10 SAT.
* **Checker self-test.** On the first repeated input, the genuine σ passes.
  The same σ with one private sign flipped fails the clause check. The same σ
  with a boundary sign flipped also fails.
* **Net charged work is negative at these sizes.** Reuse saves half the DPLL
  calls, but WL plus VF2 discovery costs about 7× more CPU than recomputing
  every message: 1.15 s against 0.15 s over 32 inputs. The worst single input
  takes 0.07 s with reuse against 0.016 s directly. Each component has 23–40
  private variables, so local DPLL is cheap. Reuse pays only when a message
  costs more than one isomorphism test. That happens with more boundary
  assignments, harder components, or many copies sharing one representative.

## Limits and next test

* **Perturbed copies.** Every one was separated by invariants or the WL hash.
  No WL-equivalent non-isomorphic near-match was generated, so the checker's
  rejection power is shown only by the forged-map self-test.
* **Copy count.** Only one copy per input was tested. A falsifiable next test:
  with c ≥ 4 copies of a component near the satisfiability threshold and
  |S| = 2, discovery plus one representative beats direct recomputation in
  charged CPU.
