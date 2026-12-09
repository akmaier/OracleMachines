# V59: Hall violators over overlapping candidates

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V59.

* **Code:** [`experiments/claude_v59_overlap_hall.py`](../../experiments/claude_v59_overlap_hall.py).
* **Output:** [`run.json`](../../experiments/results/claude-v59-overlap-hall/run.json) and
  [`run.jsonl`](../../experiments/results/claude-v59-overlap-hall/run.jsonl).
* **Replay:** `python3 -m experiments.claude_v59_overlap_hall`, about 30 min.
* **Inputs:** the frozen panels of V58, V57, V54 and V52, plus V38's
  2,178 inputs as controls.

## Method

V54 and V58 pick variable-disjoint pigeons greedily *before* the search.
V59 does it *inside* the violator:

1. **Candidates.** Take the structural clauses. A candidate with a literal
   outside every hole is discarded first; such a clause can never be a
   pigeon, which removes V58's noise.
2. **Violator.** Compute a maximum matching from candidates to holes, then
   run König's alternating search from each free candidate.
3. **Overlaps.** If a violator S is variable-disjoint, it is the
   certificate. Otherwise remove the candidate that overlaps the most
   others inside S, then re-match. At most 200 rounds.

Every certificate is checked by `V46.check` against the full source.

## Results (10 CPU s each; 0 wrong; **0 certificates on SAT inputs**)

| panel (UNSAT inputs) | V54 | V58 two-order | **V59** |
|---|---|---|---|
| V58 unique-violator attack (24) | 0 | 11 | **24** |
| V54 random noise (40) | 40 | 40 | 40 |
| V57 adversarial noise (54) | **54** | **54** | 46 |
| V52 Hall panel (22) | 19 | 19 | 18 |

| V38 controls (2,178) | V53 / V55 | V59 |
|---|---|---|
| decided (all UNSAT) | 17 | 10 (V3 PHP 2, V8 PHP 8) |
| inputs > 1 s | 0 (V55) | 0 |
| max / total CPU | 0.62 s / 74 s | 0.59 s / 61 s |

The worst case on the panels is 5.3 s: V57 mutant noise at a = 200 and
4 noise clauses per row, where V59 runs out of rounds.

## What V59 does and does not fix

* **It defeats V58's attack (24 of 24).** Once candidates with an
  uncovered literal are filtered out, the planted violator is the only
  deficient set. Its rows overlap nothing, so no greedy choice is needed.
* **It loses 8 of V57's mutant and shuffled instances.** There, V57 showed
  that the certificates mix rows and noise clauses. Removing the
  most-overlapping clause inside S sometimes removes a needed row, and the
  re-matching then finds a smaller violator that is still not disjoint.
* **Regression against V46 on structured overlaps.**
  * Unbalanced tilings: V54, V58 and V59 miss 3, 3 and 4 of 4. V52
    recorded that V46 decided all 4.
  * V31 clique colourings: V59 decides none of the 7 that V53 and V55
    decided.
  * In both families every variable appears in two candidate clauses (a
    domino covers two cells; in a colouring a variable is shared between
    clauses). V46 handles this by 2-colouring the clause-sharing graph and
    taking one colour class as the pigeons. No disjointness heuristic can
    recover that structure.

## Consequences

* No single Hall search dominates. V46's colouring (with V55's fast
  `find`) handles bipartite overlap, V54 handles random noise, and V59
  handles the unique-violator attack.
* **V56's Hall step (V58 two-order) lacks V46's colouring.** It may
  therefore lose the tilings and colourings that V48 got from V46, unless
  CDCL picks them up. This will be checked when V56 completes.
* **V63 (added):** a union Hall step, run in this order:
  1. V55's `find` on the structural sub-formula (V46 semantics, fast);
  2. V54;
  3. V59.

  It will be measured on every Hall panel and on the controls. V63 also
  tries a bounded backtracking variant of V59's overlap removal on V57's
  misses.
