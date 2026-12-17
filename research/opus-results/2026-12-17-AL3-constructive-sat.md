# AL3 — SAT recovery by construction: Q8 with 9 colours and graceful C16 / C19 / C20, all checked on blinded sources in at most 0.01 s

Task (todo.md AL3): the SAT misses of AK4 (Q8 at 9 colours) and AK12 (C16; also C19 and C20 beyond the panel) get
checked models within 1 s from constructions:

- a DSATUR-ordered colouring search for Q8;
- an explicit graceful labelling for n ≡ 0, 3 (mod 4).

**Verdict: confirmed, with the Q8 method substituted.** All four instances get a model in at most 0.01 s, each checked clause by clause on the blinded source (Q8 and C16 are the panels' exact bytes). The graceful construction is verified for every n ≡ 0, 3 (mod 4) up to 100.

**Method change for Q8.** The planned DSATUR backtracking did not finish within 600 s, so it was replaced, before any result was recorded, by TabuCol local search. TabuCol needs 393 iterations.

## Constructions (`experiments/claude_al3_constructive_sat.py`)

**Q8 with 9 colours: TabuCol** (Hertz and de Werra), seeded.

- Each move recolours one vertex to minimise conflicting edges.
- The reverse move is tabu for 0.6·conflicts + random(0..9) iterations.

**Graceful C_n** (n ≡ 0, 3 mod 4), an alternating labelling in Rosa's style:

- cycle vertex i gets label ⌊i/2⌋ for even i;
- for odd i, it gets the next value of n, n − 1, n − 2, …, skipping ⌊3n/4⌋.

The skip value was found by a computer search over skip positions for n = 4–28 (one valid skip per n, always ⌊3n/4⌋). Gracefulness was then checked directly for all n ≡ 0, 3 (mod 4) from 3 to 100: 50 of 50 are graceful.

**Models.** Each colouring or labelling is written in the canonical encoding (AH4 `colouring`, AK12 `graceful_cycle`):

- the chosen x(v, ·) and y(e, ·) are true, all others false;
- the model is mapped through `AC17.blind`'s signed permutation, reproduced from its seed as in AI8;
- it is evaluated on every blinded clause.

## Results

Results are in `experiments/results/al3-constructive-sat/run.json`.

| instance | source | sha256 = manifest | construction | CPU | model on blinded clauses |
|---|---|---|---|---|---|
| Q8, 9 colours | `1472d55c185967d3` (AK4) | yes | TabuCol, 393 iterations | 0.01 s | **ok** |
| graceful C16 | `6503ce898380dd69` (AK12) | yes | 0, 16, 1, 15, 2, 14, 3, 13, 4, 11, 5, 10, 6, 9, 7, 8 | < 0.001 s | **ok** |
| graceful C19 | `c6c724420751f81e` (new blinding) | — | 0, 19, 1, 18, …, 5, 13, …, 8, 10, 9 (skips 14) | < 0.001 s | **ok** |
| graceful C20 | `f4c57411cf016fae` (new blinding) | — | 0, 20, 1, 19, …, 5, 14, …, 9, 10 (skips 15) | < 0.001 s | **ok** |

## Conclusion

AL3 is **confirmed**. Each SAT member the union missed (AK4's Q8 with 9 colours; AK12's C16, plus C19 and C20) has a checked model within 0.01 s from a construction:

- **Colouring:** a short tabu search.
- **Graceful cycles:** an explicit alternating labelling that is graceful for every n ≡ 0, 3 (mod 4) checked up to 100.

Both would make cheap union routes for their families.
