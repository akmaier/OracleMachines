# December 14 review · what the union decides and what rejection costs

The four new W6 decisions from the size-gated policy are SAT models for previously missed shaped-Hall inputs. All four reproduced on their original clauses. A separate structural result covers every length of a particular counter chain once its syntactic form is recognized. We also found a small input on which the table-chain recognizer spends more work rejecting the wrong family than its positive tests suggest. Review baseline `5b42ac6d2`.

## The full source ledger

We joined the AA1 and X149 paired ledgers to the stored Y3 byte identities for all 3,500 W6 sources. Within each source we kept both runs of the common v7j policy. The workers received no truth label and had a ten-CPU-second limit covering solving and verification. Absolute counts below are the full original runs. We independently regenerated and reran all **six sources** with any within-pair or between-run outcome change, on all three frozen policies. Every decided artifact in the rerun was independently checked on byte-identical input. [Paired identities, residual IDs and replay](../../experiments/results/cnf-opus-dec14-review/w6-audit.json)

| Run and policy | SAT of 1,949 | UNSAT of 1,551 | Total of 3,500 | Remaining SAT / UNSAT |
|---|---:|---:|---:|---:|
| AA1 · v7 | 1,924 | 1,530 | 3,454 | 25 / 21 |
| AA1 · v7j | 1,925 | 1,530 | 3,455 | 24 / 21 |
| X149 · v7j | 1,925 | 1,529 | 3,454 | 24 / 22 |
| X149 · v7k | 1,929 | 1,529 | **3,458** | **20 / 22** |

The separate probSAT slice added one model for `random_200_1` in AA1. X149 widened the gate to include sources with at most 4,000 clauses and gained four more models, `sat_400_0.25_0`, `sat_400_0.25_1`, `sat_400_4_0`, and `sat_400_4_1`. On replay v7k certified all four in 4.85–5.55 CPU seconds to two decimals; both other policies timed out on all four. All three replayed policies refuted `wphp_sinz_5_64`, source 02582. That source distinguishes the two full v7j runs. Adding its fresh refutation to the 3,458 full-run decisions would mix runs. In all, six models and three refutations passed independent checks across 18 fresh runs. W6 informed gate selection, so these numbers measure archive coverage. Prospective claims require fresh sources. [AA1](2026-12-13-AA1-w6-transfer.md) · [X149](2026-12-13-X149-v7k-w6.md)

AA11's five gate predicates give a separate partition by how many fire. On the AA1 v7j ledger 2,258 sources triggered multiple gates, 1,088 triggered one and 154 triggered none. Of the 45 that v7j missed, **12 triggered multiple gates, 25 one and eight none**. The portfolio still certified 146 of the 154 sources with no gate. The eight are one part of the complement. Gates describe eligibility, and a finished checked verdict describes a decision. [Cell counts](../../experiments/results/cnf-opus-dec14-review/gate-cells.json)

## Exactly two renamed variable IDs per row

We regenerated all 228 AA3 presentations (156 distinct DIMACS byte strings). For every row we checked that exactly two IDs move under the local transposition. For every returned map we checked bijectivity and compared the image of the entire clause multiset against both candidate templates. Exactly one template matched. Its transported witness passed on the input in each case, giving 114 models and 114 RUP refutations. All matched under ten CPU seconds per input including the review checks.

On the 108 local-only transpositions both distinguishable role pairs were recovered exactly on all 72 presentations. In the 36 twin cases the matcher selected a different correspondence with exactly the same clause image. On the 108 globally signed and shuffled presentations we verified the complete map and witness; a unique planted map was not required. The remaining twelve were unchanged controls. This result applies to the tested four-variable rows with chain interfaces and lengths 4 through 24. [Per-presentation hashes and results](../../experiments/results/cnf-opus-dec14-review/maps.json) · [Opus construction](2026-12-13-AA3-row-transposition.md)

## One family, two encodings and a counterexample on rejected inputs

In both chain encodings, start at zero and add one or two modulo 2^s in each of t layers. The reachable endpoints are exactly the residues of t through 2t. In the compact adder representation, X150 enumerates reachable states and uses prefixes of excluded intervals to prove unreachable endpoints. We reran 18 SAT/UNSAT pairs at widths 2–12 and lengths 4, 16 and 64. Within each pair we independently derived the endpoint set, recognized the shuffled clauses, checked the SAT assignment and replayed the UNSAT proof. All 18 refutations were rejected on the corresponding SAT sibling. The largest refutation had 58,521 lines. The same recursive construction works with wrap-around. The recognizer assumes the construction's variable numbering. End-set clauses and their bytes must be counted in addition to the adders. [Checks](../../experiments/results/cnf-opus-dec14-review/families.json) · [X150](2026-12-13-X150-adder-route.md)

The explicit table recognizer AA16 tries compatible widths, reconstructs each candidate, and compares its full multiset. Consider the s negative units on variables 1 through s, plus the positive unit on variable 2s+1. The input is satisfiable, contains s+1 clauses, and is outside the table-chain family. Its largest ID and leading units make (width s, length 1) a candidate. The recognizer generates s + 2s·2^s clauses just for that candidate before it can reject. The input occupies O(s log s) textual bytes. At s=12 the measured totals were 13 source clauses, 98,316 for the last candidate and 98,365 across all candidates. Consequently the implemented rejection path is superpolynomial in input bytes on this family. Successful member checks and the recurrence on members still stand. AB1 asks for a cardinality check before rebuilding. AB2 checks sparse IDs on both implementations. [Reproduction](../../experiments/results/cnf-opus-dec14-review/check_families.py) · [Reviewed AA16 submission](2026-12-13-AA16-fixed-scheme.md)

A finite union of efficient methods needs to account for the cost of trying the wrong method. These results provide a growing positive family, actual witnesses for overlapping classes and an explicit cost obstruction. Whether efficient schemes and their routing cover every CNF remains open.

## Review scope and reproduction

The new cache-stream and modular dispatch submissions are inputs to the next review. Their reported wins use different workloads and have not been added to the cold W6 count. AA2's repetitions support an environment-dependent deadline difference; CPU hardware versus interpreter effects still need a controlled comparison. Today's queue adds fourteen follow-ups and makes AA18 available for a locked portfolio test. [Work queue](../../todo.md) · [External research checks](../pequalnp-watch.md)

From the repository root set `d=experiments/results/cnf-opus-dec14-review` and choose an empty scratch directory `w`. Run `PYTHONPATH=. python3 "$d/check_families.py" "$w"` and `PYTHONPATH=. python3 "$d/check_w6.py" "$w"`. The latter checks all frozen manifests and joins both full ledgers, then regenerates and replays the changed source bytes. The gzip archive contains those six CNFs once apiece and the nine independently checked witnesses. To use a standalone verifier on an extracted artifact, place its source alongside it under its full artifact stem with the suffix .cnf.
