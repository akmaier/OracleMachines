# V20-10 — sibling leaves of the Golomb tree barely share lemmas: identical clauses repeat in at most 1.8 % of the 2.01M proof lines (36,089 lines), so deriving shared lemmas once would not shrink the certificate meaningfully; no rebuild

Task (todo.md V20-10): do sibling leaves in U19-05's Golomb tree share learned clauses, so that a certificate deriving shared lemmas once under the common prefix would shrink the 2.0M lines? Report the overlap on the depth-16 and depth-22 siblings, and the rebuilt certificate's size and checker CPU.

## Method (`experiments/claude_v20_10_sibling_overlap.py`, frozen before the run in `eecb90dd0`)

**Input.** U19-05's `cases.jsonl`, streamed in 184 s of CPU.

**Sibling groups.**

| Leaves | Parent | Groups |
|---|---|---|
| depth-10 | the root | 1 group of 1,014 |
| depth-16 | the 10 capped depth-10 cases | 10 groups, 639 leaves |
| depth-22 | the one capped depth-16 case | 1 group of 64 |

**Measures, per group.**

- proof lines (non-empty clauses);
- distinct clauses (as sorted literal sets);
- lines whose clause occurs in two or more siblings;
- the saving bound, lines − distinct: the lines saved if every repeated clause were derived once.

This exact-repeat count is an upper bound for a shared-lemma certificate. A lemma L from case σ moved up to the parent prefix π is sound only as L ∨ ¬(σ \ π), unless L is derivable under π alone, which can only lower the gain.

## Results

| Depth | Groups | Cases | Lines | Distinct | Lines in ≥ 2 siblings | Saving bound | Lines with no sep variable |
|---|---|---|---|---|---|---|---|
| 10 | 1 | 1,014 | 569,951 | 554,942 | 18,389 | 15,009 (2.6 %) | 136,265 |
| 16 | 10 | 639 | 1,215,513 | 1,198,503 | 23,400 | 17,010 (1.4 %) | 481,135 |
| 22 | 1 | 64 | 224,365 | 220,295 | 5,318 | 4,070 (1.8 %) | 224,365 |
| **all** | | 1,717 | 2,009,829 | | | **36,089 (1.8 %)** | |

No clause repeats within a single case; the per-case distinct sums equal the line counts.

All depth-22 lines are free of sep variables. Those leaves assign all 22 sep variables, so the learned clauses cannot contain them.

**Reading.** V89 learns almost entirely different clauses in different leaves, even among the 64 siblings below one depth-16 prefix: 98.2 % of the depth-22 lines are unique to their leaf. The leaves' refutations go through clauses that mention the leaf's own positions, and CDCL with different units reaches different conflicts. Exact sharing would save at most 36k of 2.01M lines (1.8 %). Sharing modulo subsumption, or learning under the parent prefix first and then splitting (a cube-and-conquer style with inherited lemmas), was not measured. The second option would change the proofs, not just deduplicate them.

**Answer: no.** Sibling leaves share at most 1.8 % of their lines as identical lemmas, below the 10 % threshold fixed before the run, so a shared-lemma rebuild was not run. Shrinking the Golomb certificate needs a different split or proof strategy, not lemma reuse across finished leaf proofs. U19-04's heavy tail (V20-18) is the more promising lever.

Results: `experiments/results/v20-10-sibling-overlap/run.json`.
