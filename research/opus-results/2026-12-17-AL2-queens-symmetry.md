# AL2 — queens at χ − 1 colours: Q6 refuted with a checked symmetry-breaking certificate in 10.8 s; Q8 still out of reach at 60 s

Task (todo.md AL2): AK4's queens misses at χ − 1 colours (Q6 at 6, Q8 at 8) are refuted with checked certificates
within 60 s. The method: colour-symmetry breaking on a row clique (justified as v13 definitions of a colour renaming),
then CDCL on the residual formula with its RUP proof.

**Verdict: confirmed for Q6, refuted for Q8.**

| Instance | Symmetry-breaking certificate | Plain V89 baseline |
|---|---|---|
| Q6, 6 colours | accepted by v13; 10.8 s total, of which 10.7 s is the check | timeout at 60 s |
| Q8, 8 colours | timeout at 60 s: the residual stays hard (no V89 refutation within 120 s in a pilot) | timeout at 60 s |

## Certificate (`experiments/claude_al2_queens_symmetry.py`)

The source is AH4's `colouring(Q_n, k)` with k = n. The row-0 cells (0, c) form a k-clique.

1. **Onto lemmas.** For every colour a, derive (x(0,a) ∨ … ∨ x(k−1,a)): "row 0 uses colour a". The proof is V89's refutation of row 0's own colouring clauses plus the units ¬x(c, a), with the target clause appended to every line. With the target false, those lines are exactly the refutation, so they are RUP.
2. **Definitions** (a colour renaming that depends on the colouring):
   - p(v,c,a) = x(c,a) ∧ x(v,a);
   - y(v,c) = OR over a of p(v,c,a), meaning "v has row-0 cell c's colour".
3. **Lemmas.** The colouring clauses over y, each from short helpers, plus the units y(c, c):
   - **ALO:** via ¬x(v,a) ∨ OR_c y(v,c), which uses the onto lemma for a;
   - **AMO:** via ¬p(v,c,a) ∨ ¬y(v,c′), which uses the row clique's edge in colour a;
   - **edges:** via ¬p(v,c,a) ∨ ¬y(w,c), which uses AMO at c and the edge v–w in colour a.
4. **Residual.** V89 on the same colouring formula plus the units x(c, c), its proof lines renamed from x(v,a) to y(v,a). The y lemmas are exactly that formula, renamed.

Everything runs in one 60 s CPU slice: build, both CDCL runs, and the v13 check. Load average was about 22.

## Results

Results are in `experiments/results/al2-queens-symmetry/run.json`.

| instance | clauses | defs | lines | onto | residual CDCL | v13 check | total | plain V89 |
|---|---|---|---|---|---|---|---|---|
| **Q6 / 6** | 2,316 | 1,512 | 17,299 (17,256 lemma + 43 residual) | 0.06 s | 0.008 s | 10.7 s | **10.8 s, UNSAT ok** | timeout 60 s |
| Q8 / 8 | 7,680 | — | — | — | not finished | — | timeout 60 s | timeout 60 s |

**What this shows.**

- **Q6.** Once row 0's colours are fixed, the 6-colouring dies almost at once: 43 learned lines. The cost moves entirely to justifying the symmetry break, about 17k lemma lines in 10.7 s of checking. AK9's array checker would roughly halve that.
- **Q8.** Fixing row 0 is not enough. The residual has many more symmetric partial colourings, and V89 needed more than 120 s in a pilot. Stronger breaking would be needed, such as fixing a second clique's colours relative to the first, or using the board's 8 geometric symmetries.

## Conclusion

AL2 is **confirmed for Q6 at 6 colours**, AK4's first UNSAT miss. A colour-renaming certificate with a 43-line residual refutation is accepted by v13 in 10.8 s, where plain CDCL times out at 60 s.

**Refuted for Q8 at 8 colours.** Single-row symmetry breaking leaves a residual that V89 cannot refute within the budget.
