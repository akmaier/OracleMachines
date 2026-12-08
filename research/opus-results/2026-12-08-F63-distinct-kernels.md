# F63: distinct strong kernels per split

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F61.

* **Base revision:** `85c8b77c`.
* **Replay command (~2 min):** `python3 -m experiments.claude_f63_distinct_kernels`
* **Code:** [`experiments/claude_f63_distinct_kernels.py`](../../experiments/claude_f63_distinct_kernels.py).
* **Output:** [`run.json`](../../experiments/results/claude-f63-distinct-kernels/run.json).

## Setup

* **Inputs.** F46's 11 g = 7 and F55's 12 g = 8 split refutations.
* **Kernels.** Every joint cover's strong kernel is rebuilt with F17's
  `strong_kernel` under `F42.both_sides()`, with `F58.hoisted()` active.
  F58 showed identical hashes on exactly these inputs.
* **Recorded per input:** distinct kernel hashes, the kernels that contain
  the empty clause, and kernel sizes.

## Results

| set | inputs | joint covers | distinct kernels | per input | kernels with the empty clause | per input |
|---|---:|---:|---:|---:|---:|---:|
| g = 7 | 11 | 1,408 | 344 (24 %) | 10–81 | 786 (56 %) | 32–110 |
| g = 8 | 12 | 3,072 | 473 (15 %) | 9–73 | 1,920 (62.5 %) | 64–222 |

Kernel sizes range from 1 clause (the empty clause alone, after
normalization) to about 146 clauses.

## Reading

* **Most of the split's kernels are redundant.**
  * At g = 8, only 15 % of the joint covers give distinct kernels.
  * 62.5 % of them contain the empty clause, so normalization alone
    refutes them. Yet each one is still built and normalized at full cost,
    and that cost sets F56's per-kernel floor.
* **Where the empty clause comes from.** In replay's strong lane, an
  active table contributes `tuple(diagonal[s] for s in eligible)`. Here
  `eligible` is the table's enabled ports minus the excluded ones, and the
  empty clause arises when all of them are excluded.
  * A port's exclusion is decided by its own group's forced cover (F52's
    precondition).
  * A table touches at most two groups (its own and, for cross tables,
    the y end's).
  * So an empty clause depends only on the cover choices of at most two
    groups. **Every joint cover that extends such a partial choice is
    refuted**, whatever the other groups choose.
* **Consequence.** The split can enumerate partial assignments
  (one or two groups) and prune every joint cover that extends a refuting
  one. Only the remaining joint covers need kernels.
  * In these data that skips 56–62 % of the kernels before any is built.
  * A hash memo on the remaining ones adds little, because hashing
    requires building the kernel.
* **F66** is added to implement the pruning soundly, as a split variant
  with an F17-checkable certificate, and to measure it at g = 9.
