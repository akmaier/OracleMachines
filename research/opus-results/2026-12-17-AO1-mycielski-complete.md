# AO1 — AK6's Mycielski recognition is complete through M8: a unique apex at every level above C5, 30 / 30 blindings recognized, 21 / 21 certificates accepted

Task (todo.md AO1, an all-size proof): AK6's Mycielski recognition is complete. For every M_i (i ≥ 2), under any signed
permutation and clause order, the colouring-structure recovery and the apex / shadow peel recover the construction (up
to twin vertices), so the route refutes every M_i at i − 1 colours. Wanted: the argument, plus checks for M3–M8 under 5
blindings each.

**Verdict: confirmed through M8; the general argument is complete except for one graph-theoretic step,** apex uniqueness for all i, which was verified exhaustively up to M8 rather than proved.

| Check | Result |
|---|---|
| Recognition, M3–M8 under 5 blindings each | 30 / 30 recognized with the right number of levels |
| v13 certificates (M3–M6 all 5 blindings, M7 the first) | 21 / 21 accepted |
| M8 | recognized only: its certificate has 1,009,744 lines (AK1) |
| Apex candidates per level | exactly 1 at every level from M4 to M8; 5 at the base C5, all equivalent |

## The argument

**Presentation independence.**

- **Structure recovery** (AK6 step 1) uses only literal-space facts:
  - which literals share an at-least-one clause;
  - which binary clauses join two vertices' literals;
  - colour-name propagation along the edges' literal bijections.

  All of these are invariant under signed variable permutations, literal order and clause order. So any blinding yields the same graph, up to vertex names, with consistent colour literals.
- **The peel** depends only on that graph.

**Soundness.** Whatever decomposition the peel finds, the emitted certificate is AI8's lifting over it, which is valid for any μ-structure (AK1's patterns use only the adjacencies the peel verified), and v13 checks it anyway. So the route never answers wrongly.

**Completeness, which needs the peel never to take a wrong turn:**

- **Candidate condition.** In μ(G) the true apex z satisfies the peel's test: N(z) = shadows, an independent set of size (|V| − 1)/2, matched to the copy by N(sh(c)) = N_C(c) ∪ {z}.
- **The unproved step.** If z is the *only* vertex passing that test at every level, the peel is forced and recursion reaches K₂. Proving uniqueness for all i is the graph-theoretic step left open here.
  - Mycielskians are triangle-free, so every neighbourhood is independent. The size condition and the shadow matching then do the work.
- **Checked exhaustively** for M4–M8: at every level exactly one vertex passes.
- **The base level C5 = μ(K₂)** has 5 passing vertices, one per vertex, by C5's symmetry. Each leaves a K₂, so every choice completes.
- **Twin vertices** (equal copy neighbourhoods) only change which shadow is matched to which copy; the certificate is valid either way.

## Results

The code is `experiments/claude_ao1_mycielski_complete.py`, with results in `experiments/results/ao1-mycielski-complete/run.json`. Load average was about 24.

| graph | vertices | apex candidates per level (top → base) | recognized (5 blindings) | recognize CPU | certificate |
|---|---|---|---|---|---|
| M3 | 5 | 5 | 5 / 5, 1 level | < 1 ms | UNSAT ×5 (13 lines) |
| M4 | 11 | 1, 5 | 5 / 5, 2 levels | < 1 ms | UNSAT ×5 (190) |
| M5 | 23 | 1, 1, 5 | 5 / 5, 3 levels | 1 ms | UNSAT ×5 (1,921) |
| M6 | 47 | 1, 1, 1, 5 | 5 / 5, 4 levels | 3–5 ms | UNSAT ×5 (16,051) |
| M7 | 95 | 1, 1, 1, 1, 5 | 5 / 5, 5 levels | 10–18 ms | UNSAT ×1 (126,289; first blinding) |
| M8 | 191 | 1, 1, 1, 1, 1, 5 | 5 / 5, 6 levels | 46–50 ms | not checked (1,009,744 lines) |

## Conclusion

AO1 is **confirmed through M8**:

- Recognition is presentation-independent by construction.
- The peel is forced at every level above the base for M4–M8, and the base's choices are all equivalent.
- All 30 blinded sources are recognized, and all 21 checked certificates are accepted.

The general claim for every i ≥ 9 rests on the apex-uniqueness step, which this round verified exhaustively up to M8 but did not prove. A proof would argue from degrees, for example that only the apex has a neighbourhood made entirely of degree-(deg_G + 1) shadows.
