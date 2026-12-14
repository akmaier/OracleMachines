# AB11: covering codes as an independent exact-cover control: every code verified exhaustively before encoding; perfect codes give SAT, removing a codeword leaves its ball uncovered (UNSAT by an empty clause), and the counting-impossible (5, 1) case is UNSAT by a 20-line RUP proof; every witness checked independently, and v7j agrees on all five it runs

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB11.

## Construction (`experiments/claude_ab11_covering_code.py`, base `bb9e0956`)

**The external construction:** a binary code C of length n covers radius r if every word of {0,1}^n lies within Hamming distance r of a codeword. It is perfect if the radius-r balls around codewords partition the space.

**The exact-cover encoding** (candidate centres K, one variable per centre): for every word w,

* one at-least-one clause over the centres of K within distance r of w (empty if there are none);
* all pairwise at-most-one clauses over the same centres.

SAT iff some subset of K forms a perfect code.

**Exhaustive verification before encoding:** every code's coverage is computed word by word (uncovered words, and how many words are covered exactly once).

**Freezing:** the parameters (start (3, 1); larger pair (7, 1); counting control (5, 1)) and the [7, 4] Hamming code (zero syndrome under the parity-check matrix with columns 1–7) were frozen in `protocol.json` (`e307edd3…`) and committed (`AB11: freeze parameters`) before the run.

**Witnesses,** each checked independently of the solver that produced it:

* **SAT:** V89's model decoded to centres and re-verified exhaustively as an exact cover;
* **UNSAT:** the empty at-least-one clause of an uncovered word (a one-line refutation), or V89's refutation checked by v6's RUP checker;
* **policy:** the frozen v7j worker's verdict (10 s), with its artifact checked by v4 / verify_model.

**Results file:** `run.json` (`5cf7b911…`).

## Result

| instance | n, r | K | exhaustive cover check of K | CNF vars / clauses / bytes (SHA-256) | truth and independent witness | v7j (10 s) |
|---|---|---|---|---|---|---|
| repetition code | 3, 1 | {000, 111} | perfect: all 8 words covered exactly once | 2 / 8 / 42 B (`eddedcfb…`) | SAT; chosen {000, 111}, exact cover verified | SAT (v67, 0.42 s), model ok |
| code after removing 111 | 3, 1 | {000} | **uncovered: 011, 101, 110, 111** | 1 / 8 / 38 B (`3a6d307e…`) | UNSAT; word 111's at-least-one clause is empty | — (empty clause) |
| all centres | 3, 1 | 8 words | — | 8 / 56 / 475 B (`48807426…`) | SAT; {011, 100}, verified | SAT (pair_first, 0.42 s), ok |
| [7, 4] Hamming code | 7, 1 | 16 | perfect: 128 / 128 exactly once | 16 / 128 / 581 B (`8f137e1c…`) | SAT; all 16 codewords, verified | SAT (v67, 0.43 s), ok |
| Hamming minus 0000000 | 7, 1 | 15 | **uncovered: the 8 words of B₁(0000000)** | 15 / 128 / 565 B (`e2ac821c…`) | UNSAT; empty at-least-one clause | — (empty clause) |
| all centres | 7, 1 | 128 | — | 128 / 3,712 / 40 KB (`b0478422…`) | SAT; a 16-word perfect code (a coset of a Hamming code), verified | SAT (cdcl, 5.2 s), ok |
| all centres (counting control) | 5, 1 | 32 | — | 32 / 512 / 5.1 KB (`8a17bd81…`) | UNSAT (6 ∤ 32); V89 refutation, 20 lines, v6 RUP ok | UNSAT (w8, 0.43 s), v4 ok |

**Every witness passes its independent check, and v7j agrees on all five instances it runs.** The two UNSAT instances with an empty clause are refuted by that clause; the policy reads such a file as the empty clause.

**The counting control is easy for both solvers:** the impossibility 6 ∤ 32 is global, but the exact-cover constraints at a few neighbouring words already conflict, giving a 20-line refutation.

## Reduction cost and the family it covers

**Cost:** 2^n words; |K| variables; per word 1 + C(|K ∩ B_r(w)|, 2) clauses.

* With all centres that is 2^n (1 + C(V, 2)) clauses, V = Σ_{i ≤ r} C(n, i): 56 for (3, 1), 512 for (5, 1), 3,712 for (7, 1).
* The encoding is exponential in n but polynomial in the size of the space it describes.

**Family:** existence of a perfect r-covering (exact cover by Hamming balls) inside a given candidate set: perfect Hamming / repetition codes and their cosets (SAT), and any candidate set missing a needed centre (an uncovered word gives an immediate empty clause).

## Reading

As an independent control, the construction gives an exact-cover family with externally known truth, verified exhaustively before encoding:

* **Hamming / repetition codes:** perfect;
* **removed word:** leaves an uncovered ball;
* **(5, 1):** fails by counting.

The current portfolio decides every instance of it at these sizes, via v67, pair_first, CDCL and w8. Larger frozen pairs, e.g. (15, 1), with 32,768 words and 15-literal at-least-one clauses, would be the next size step.

## Files

* Code: `experiments/claude_ab11_covering_code.py`
* Results: `experiments/results/ab11-covering-code/protocol.json`, `run.json`
