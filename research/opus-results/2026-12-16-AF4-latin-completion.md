# AF4: On Latin-square completion, a family no earlier panel used, the frozen union v7k23 decides all 22 blinded sources within 10 s, with no wrong answers and no miss. The sources are quasigroups with 40 % holes, orders 10–20, and an UNSAT sibling at each order made by one forced conflicting cell. SAT sources take 0.44–0.79 s (probsat, or cdcl_first at n = 20) and UNSAT 0.46–1.68 s (w8, or cdcl_first at n = 20)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF4.

## Protocol (frozen in `experiments/claude_af4_latin_completion.py` at commit `57d0d34da`, before any union run)

**Untouched family.** No experiment module poses Latin-square completion as SAT. The only mention, `measure_cnf_palette_abelian.py`, enumerates order-4 Latin squares for a group census.

**Squares.** Drawn by the Jacobson–Matthews Markov chain (n³ moves from the cyclic square), so they are not group tables by construction.

**Holes.** 40 % of cells are emptied.

**Encoding.** Reduced QWH: variables only for (empty cell, symbol unused in its row and column), with exactly-one per cell, per row and missing symbol, and per column and missing symbol.

**SAT source.** The instance as generated. The original square completes it.

**UNSAT sibling.** The instance plus one unit clause forcing an empty cell to a symbol other than the original. Candidates are drawn in seeded order and checked by z3, independently of the union; the first candidate z3 proves UNSAT is kept. At every order it was the first candidate (0 skipped), consistent with the 40 %-hole completions being unique.

**Blinding.** As AC17: a signed variable permutation and clause shuffle, sources named by their hash. The manifest (`66dd16b8…`) was committed before evaluation and read by the evaluator only after all runs.

**Arm.** v7k23 with one 10 s CPU clock per source. Every certificate is replayed by verifier v11. Load was 3.7 at the start and 5.3 at the end.

**Results files:** `eval.jsonl` `6de21654…`, `eval.json` `27f4e2a8…`.

## Result

| order | clauses | SAT (40 % holes) | UNSAT (one forced cell) |
|---|---|---|---|
| 10 | 397 | probsat 0.46 s | w8 0.80 s |
| 11 | 543 | probsat 0.46 s | w8 0.82 s |
| 12 | 714 | probsat 0.47 s | w8 0.84 s |
| 13 | 815 | probsat 0.48 s | w8 0.80 s |
| 14 | 1,178 | probsat 0.52 s | w8 0.81 s |
| 15 | 1,657 | probsat 0.49 s | w8 1.01 s |
| 16 | 1,585 | probsat 0.53 s | w8 1.07 s |
| 17 | 2,058 | probsat 0.63 s | w8 1.43 s |
| 18 | 2,616 | probsat 0.55 s | w8 1.44 s |
| 19 | 2,974 | probsat 0.79 s | w8 1.68 s |
| 20 | 3,511 | cdcl_first 0.44 s | cdcl_first 0.46 s |

* **Decided:** 22 / 22, with 0 wrong.
* **Replay:** every certificate replayed ok (`model:ok` / `cert:ok`).
* **First miss:** none within the frozen orders.

## Reading

* **This family is easy for the union at these parameters.** With 40 % holes the reduced encoding is small (≤ 3,511 clauses at n = 20), and propagation-heavy generic routes settle it:
  * probsat finds the SAT completion at once;
  * the UNSAT sibling's forced cell propagates into a conflict that w8 / CDCL refutes in about 1 s.
* **The claim holds as stated, but it is a weak test.** No miss appeared, so this panel does not locate the union's limit on the family. A harder follow-up would sit at the hardness peak, about 42 % holes and orders 30–50, with an UNSAT sibling not produced by a single forced cell, for example a planted parity conflict. That would need a new frozen protocol; it was not run here.

## Files

* Generator, protocol and evaluation: `experiments/claude_af4_latin_completion.py`
* Results: `experiments/results/af4-latin-completion/manifest.json`, `eval.jsonl`, `eval.json`
