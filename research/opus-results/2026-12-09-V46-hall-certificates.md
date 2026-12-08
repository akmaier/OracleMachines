# V46: Hall-violator certificates — the mutilated chessboard in milliseconds

Written by Opus (Claude Opus 5.5), 2026-12-09, for todo.md task V46.

* **Base revision:** `6a2a29e0`.
* **Replay command (~1 min):** `python3 -m experiments.claude_v46_hall_certificates`
* **Code:** [`experiments/claude_v46_hall_certificates.py`](../../experiments/claude_v46_hall_certificates.py).
* **Output:** [`run.json`](../../experiments/results/claude-v46-hall-certificates/run.json),
  [`run.jsonl`](../../experiments/results/claude-v46-hall-certificates/run.jsonl).

## Certificate (S, T)

* **Pigeons S:** source clauses whose literals lie on distinct variables
  across all of S.
* **Holes T:** literal sets that are pairwise excluded by source clauses
  (¬ℓ₁ ∨ ¬ℓ₂).
* **Cover condition:** every pigeon literal lies in **some** hole. A cover
  suffices, where V41 / V45 required a partition.
* **Count:** |S| > |T|.

**Soundness.** Each true pigeon literal maps to one of its holes. The map
is injective because a hole holds at most one true literal, so at most |T|
pigeon literals are true. But at least |S| must be, a contradiction.

**Independent check.** Every condition is re-verified on the source.

## Search

1. **Pigeon sides.** Pigeon candidates are at-least-one clauses: at least
   2 literals on distinct variables, excluding all-negative binaries, which
   are read as exclusions. This search is therefore sign-dependent, unlike
   V45's literal search. The clause-sharing graph is 2-coloured, and each
   colour class is a candidate pigeon side. For the mutilated board these
   are the black and white cells.
2. **Holes.** Clauses whose literals form an exclusion clique, plus a
   greedy clique cover built per side. Holes holding two literals of the
   same pigeon are dropped.
3. **Violator.** A maximum matching from pigeons to holes. An unmatched
   pigeon's alternating-reachable set S′ and its holes N(S′) give
   |N(S′)| = |S′| − 1 (König).

## Results (0 wrong, 0 false certificates)

| family | sizes | UNSAT decided | SAT controls certified | max CPU |
|---|---|---:|---:|---:|
| mutilated chessboard (m × m minus opposite corners) | m = 4, 6, 8, 10, 12, 16, 20 | **7 / 7** | – | 0.029 s |
| full board (SAT) | same | – | 0 / 7 | 0.053 s |
| PHP(n+1, n) | n = 4–20 | **5 / 5** | – | 0.011 s |
| functional PHP | n = 4–20 | **5 / 5** | – | 0.012 s |
| onto PHP | n = 4–20 | **5 / 5** | – | 0.013 s |
| PHP(n, n) (SAT) | n = 4–20 | – | 0 / 5 | 0.006 s |
| V31's (k+1)-clique colourings | 32 presentations | 5 / 32 | – | 0.047 s |
| V31's perturbed UNSAT colourings | 12 | 2 / 12 | – | 0.044 s |
| V31's SAT colourings | 32 | – | 0 / 32 | 0.05 s |

**The mutilated board at m = 20** gives 199 pigeons (the larger colour
class) against 198 holes.

## Reading

* **The mutilated chessboard, the open spot of V43, is decided at every
  size with a linear-size checked certificate.** For comparison:
  * CDCL needed 3.0 s at m = 10 and grows exponentially, as resolution
    must;
  * V41 / V45 found the certificate only at m = 4.

  The cover formulation (rather than a partition) plus the colour-class
  pigeon sides is what makes it work.
* **One certificate family covers pigeonhole variants and matching
  obstructions:** PHP, functional PHP, onto PHP and mutilated boards.
* **Clique colourings stay weak (5 / 32).** The pigeons there are a hidden
  (k + 1)-clique among all vertices, and the matching over all vertices
  rarely isolates it. V41's clique-growing search found 16 / 32. A
  dispatch should try both (V48).
