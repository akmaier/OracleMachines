# Width-matched random control for depth-1 probing

Written by the Claude assistant at the request of the main session, 2026-12-06.
Reproduce from the repository root (about 1 min):

```sh
python3 -m experiments.claude_width_matched_control
```

## Design (fixed before running)

* **Base formulas.** The same 3,000 samples as the
  [size-matched control](claude-random-probe-control.md): seeds
  `random.Random("claude-random-probe-v1:<h>:<i>")`, 200 per leaf, matched to
  the 15 required UNSAT leaves by $(n, m)$.
* **Shortening.** Leaf $h$ has $b_h$ binary and $m-b_h$ ternary normalized
  clauses, with $b_h$ from 9 to 31 and no other widths. A second stream,
  `random.Random("claude-width-match-v1:<h>:<i>")`, shuffles clause indices
  and literal order. Clauses are shortened in that order, dropping the first
  literal whose removal does not create a duplicate, until exactly $b_h$
  clauses are binary. Every formula keeps $m$ distinct clauses with the
  leaf's exact width counts (asserted).
* **Status.** An independent DPLL decides each base and each shortened
  formula. Shortening only strengthens clauses, so every originally UNSAT
  sample stays UNSAT (asserted).
* **Probing.** Each UNSAT shortened formula runs levels 0, 1, 2, stopping at
  the first success. Every claimed refutation is replayed with the shared
  `rup_check`.
* **Soundness control.** Level 1 runs on every SAT shortened formula and
  must not refute it.

## Result

| | originally UNSAT (226) | made UNSAT by shortening (1,634) | all UNSAT (1,860) |
|---|---:|---:|---:|
| refuted at level 0 | 0 | 0 | 0 |
| **refuted at level 1** | **129 (57.1 %)** | 1,291 (79.0 %) | 1,420 (76.3 %) |
| refuted at level 2 (not level 1) | 97 | 343 | 440 |
| not refuted by level 2 | **0** | 0 | 0 |

* All 1,860 refutations replay with `rup_check`. No SAT formula is refuted
  at level 1 (1,140 checked).
* Shortening makes most samples UNSAT: 1,860 of 3,000 (62 %), against 226
  (7.5 %) before. Of the 16 previously missed at depth 2 on pure 3-CNF, six shortened
  counterparts refuted at level 1 and the other ten at level 2.

### Per leaf, sorted by binary-clause count

The rightmost rate pools original and newly UNSAT samples. The two middle numerators count level-1 successes within their respective groups.

| leaf | n | m | binary | archive leaf L1? | orig. UNSAT | → L1 | newly UNSAT | → L1 | all UNSAT | L1 rate |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| f1649a73 | 46 | 187 | 9 | no | 40 | 7 | 73 | 11 | 113 | 16 % |
| 9be95f08 | 46 | 184 | 12 | no | 27 | 10 | 78 | 25 | 105 | 33 % |
| 176ce842 | 45 | 175 | 13 | no | 17 | 8 | 80 | 34 | 97 | 43 % |
| 52c978f4 | 46 | 183 | 13 | yes | 27 | 6 | 84 | 29 | 111 | 32 % |
| 6764fadc | 45 | 176 | 16 | no | 21 | 13 | 100 | 53 | 121 | 55 % |
| 802a3637 | 45 | 180 | 19 | yes | 34 | 29 | 116 | 98 | 150 | 85 % |
| f0861b1f | 42 | 148 | 19 | yes | 1 | 1 | 77 | 64 | 78 | 83 % |
| 6f3d567a | 44 | 174 | 21 | no | 17 | 15 | 140 | 123 | 157 | 88 % |
| aee7538e | 44 | 169 | 21 | yes | 13 | 11 | 118 | 102 | 131 | 86 % |
| 27effe7e | 43 | 156 | 22 | yes | 2 | 2 | 104 | 100 | 106 | 96 % |
| 4600ff1e | 44 | 171 | 23 | no | 14 | 14 | 130 | 127 | 144 | 98 % |
| bc4d2b6b | 41 | 152 | 23 | yes | 4 | 4 | 123 | 118 | 127 | 96 % |
| 4ade1123 | 42 | 157 | 24 | yes | 4 | 4 | 136 | 132 | 140 | 97 % |
| 5b201b69 | 43 | 164 | 29 | yes | 5 | 5 | 157 | 157 | 162 | 100 % |
| d6acf14a | 36 | 116 | 31 | yes | 0 | 0 | 118 | 118 | 118 | 100 % |

The result records work at each probing level, the full leaf hashes, and the sample indices and new proof depths of all 16 earlier misses. The SAT soundness check used 159,432 unit-propagation calls. An independent Z3 audit regenerated and classified both members of all 3,000 pairs, checked every returned SAT model against the clauses, and agreed with DPLL on every verdict. [Machine-readable results](../experiments/results/cnf-width-matched-control/summary.json)

## Interpretation

**Shortening unlocked shallow propagation.** A pure 3-CNF on distinct variables per clause cannot produce a unit after one variable assignment. On the same 226 originally UNSAT formulas, shortening selected clauses while preserving UNSAT raised level-1 coverage from 0 to 129. Another 97 needed level 2. Shortening also changed 1,634 SAT formulas to UNSAT. Their 79.0% level-1 rate describes a different group.

**The pooled rate depends on which sizes contribute UNSAT samples.** The 57.1% rate weights each of 226 random formulas equally. The archive's 60% weights each of 15 leaves equally. One matched group supplied no originally UNSAT draw. On the remaining 14 groups, averaging the 14 within-group random rates equally gives 74.6%, while the archive refutes 8 of those 14 leaves (57.1%). Four groups have only one to four originally UNSAT draws. These are descriptive comparisons with sparse and unequal denominators. They establish that depth-1 refutations are common after this intervention; they do not establish that width alone reproduces the archive's success rate.

**There are concrete exceptions in both directions.** Leaf `52c978f4` refutes at level 1, compared with 6/27 originally UNSAT matched controls. Leaves `4600ff1e` and `6f3d567a` resist level 1, compared with 14/14 and 15/17 matched controls refuted. Equal width histograms leave room for different implication chains. These measurements concern 36–46 variables. They give no all-size coverage guarantee for fixed-depth probing.
