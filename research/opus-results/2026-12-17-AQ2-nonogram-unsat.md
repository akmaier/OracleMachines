# AQ2 — AP4's 15 × 15 count-mismatch nonograms: refuted by unit propagation alone (1-line RUP proofs), checked in about 2 s each

Task (todo.md AQ2, a checked UNSAT refutation): AP4's 15 × 15 count-mismatch nonograms refuted with checked certificates
within 60 s, by a cardinality argument (row totals against column totals) instead of search.

**Verdict: confirmed on the outcome; the cardinality argument is unnecessary.**

- V89 refutes both sources at level 0 in under 1 s: its proof is the single empty clause, which unit propagation already derives.
- `verify_rup_array` checks each proof in about 1.2 s.
- Total: about 2 s per source, far inside 60 s.

**Why unit propagation suffices.** The lengthened run makes that row's placements so constrained that the column clues' placements contradict it through the placement → cell equivalences. No global counting is needed. The union missed these sources at 10 s because of the encoding's size (about 300,000 clauses), not their difficulty.

## Method (`experiments/claude_aq2_nonogram_unsat.py`)

- **Source:** AP4's canonical 15 × 15 count-mismatch sources (k = 0, 1).
- **Refutation:** V89 CDCL with a 300 s cap.
- **Check:** the proof is checked by `verify_rup_array`.

Results are in `experiments/results/aq2-nonogram-unsat/run.json`. Load average was about 26.

| k | clauses | V89 | proof lines | check | total |
|---|---|---|---|---|---|
| 0 | 302,932 | UNSAT, 0.9 s | 1 (the empty clause) | ACCEPT, 1.3 s | about 2 s |
| 1 | 299,175 | UNSAT, 0.8 s | 1 | ACCEPT, 1.1 s | about 2 s |

## Conclusion

AQ2 is **confirmed** on its outcome: both missed 15 × 15 count-mismatch nonograms have checked refutations in about 2 s. The certificate is trivial, because unit propagation over the placement encoding already exposes the contradiction. The planned cardinality certificate was not needed.

These misses, like AP7's Golomb case, come from the union's handling of large inputs rather than from hardness.
