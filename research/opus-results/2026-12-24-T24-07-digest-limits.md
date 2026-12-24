# T24-07 — The limits of counting by file digest

Task (todo.md T24-07): group the 252 matched positions by original, witness bytes, complete file set and run. Identify cross-batch reuse and ambiguity. Report exact multiplicities and distinguish repeated references from proven reuse of work. Independently check the earlier 220 complete file sets.

Script: `experiments/claude_t24_07_digest_limits.py`. Output: `experiments/results/t24-07-digest-limits/limits.json` (sha256 `dc7409d3…`, identical on rerun; about 4 s).

Inputs, all read only:

- T24-02's table and I22-05's index, both pinned;
- the tracked deposits, with members read in memory and every byte string re-hashed;
- the per-call file records: D20-05 for the D20 runs, E21-01 for K20-22, and K20-21's own row digests;
- O23-02's provenance, pinned and used only for the comparison.

No producer, solver or checker was run.

**Verdict:**

- **Counting by digest merges positions; only (run, producer tag) keeps all 252 calls apart.**

  | Counted by | Distinct |
  |---|---:|
  | (run, producer tag) | 252 |
  | complete file set | 220 |
  | witness bytes | 220 |
  | original | 215 |

  In all, 46 positions share their complete file set with another position. Keeping one position per set removes 32 references. A digest lookup returns up to six positions.
- **14 file sets are held by more than one position (46 positions).** Five of them cross batches.
- **Every one of these positions has its own per-call file record.** Among the 46, 6 are digests the K20-21 calls wrote at execution, and 40 are per-call files hashed after the call (D20-05 units). Across all 252 positions the split is 12 and 240. So the shared digests are separate files with the same bytes, written by separate calls.
- **No record shows one call reusing another call's file.** Proven reuse of work: **0**.
- **The repetition sits in storage.** 13 of the 14 sets are served by a single stored witness location, the 14th by two. Repeated references point to one stored copy. They are not evidence of repeated work, nor of shared work.
- **The 220 complete file sets are confirmed from the bytes.** All 560 role digests were re-hashed from the deposits. Every role set is exactly what its witness requires, every witness's `cnf_sha256` equals the source, and the 220 distinct sets are identical to O23-02's.

## Multiplicities over the 252 positions (147 SAT, 105 UNSAT)

| Grouping | Groups | Groups of size 1 / 2 / 3 / 4 / 6 | Groups crossing batches |
|---|---:|---|---:|
| (run, producer tag) | 252 | 252 / 0 / 0 / 0 / 0 | 0 |
| complete file set | 220 | 206 / 3 / 8 / 1 / 2 | 5 |
| witness bytes | 220 | 206 / 3 / 8 / 1 / 2 | 5 |
| original | 215 | 200 / 1 / 10 / 2 / 2 | 5 |
| run | 6 | sizes 1, 5, 8, 12, 27, 199 | n/a |

Witness bytes and complete file sets give the same partition here. No witness appears with two different cnf or rup digests.

**Originals with more than one file set (3):**

- 02583 (`92c5ef9a…`) has two. The v7k25 model `8bfcc530…` comes from D17-02 and S19-02. The v7k23 / v7k23t model `49bc558f…` comes from S19-02.
- K20-21's `992c071e…` and `a2e7b373…` have three each: a different certificate in each of the three runs.

## The 14 shared file sets

| Original | Verdict | Positions | Batches | Own per-call record | Stored witness locations |
|---|---|---:|---|---|---:|
| `13392f92…` (02903) | SAT | 6 | D17-01 4, D17-02 1, S19-02 1 | 6 per-call files, hashed after | 1 (Dec 17 review evidence) |
| `1eff9688…` (02807) | SAT | 6 | D17-01 4, D17-02 1, S19-02 1 | 6 per-call files | 1 (Dec 17 review evidence) |
| `2355d38a…` (02895) | SAT | 4 | D17-02 1, S19-02 3 | 4 | 1 (D21-01) |
| `e1087bfa…` (02871) | SAT | 3 | D17-02 1, S19-02 2 | 3 | 1 |
| `92c5ef9a…` (02583, v7k25) | SAT | 2 | D17-02 1, S19-02 1 | 2 | 1 |
| `92c5ef9a…` (02583, v7k23 / v7k23t) | SAT | 2 | S19-02 2 | 2 | 1 |
| `4779d39e…` | SAT | 3 | K20-21 3 | 3 digests written at execution | 2 (D21-01, E21-01) |
| `abd18d3c…` | SAT | 3 | K20-21 3 | 3 digests written at execution | 1 (E21-01) |
| `9d6f6505…` | SAT | 3 | S19-02 3 | 3 | 1 |
| `4026d0dd…`, `8b47d0d7…`, `f44b0650…`, `fc096599…` | UNSAT | 3 each | S19-02 3 | 3 each | 1 each |
| `63d05239…` (02582) | UNSAT | 2 | S19-02 2 | 2 | 1 |

Across the 46 positions there are 46 distinct per-call files. For K20-21 the calls wrote and hashed their own files at execution, so their identical bytes are proven to be separate productions. For the other runs, the files are separate per-call files in each run's own directory, first hashed by a later inventory (see T24-03 for the 02583 to 02903 group).

## What a digest count can and cannot say

| Question | Count by file digest | Count by (run, producer tag) |
|---|---|---|
| How many timed calls have a checked file? | 220, an undercount by 32 | 252 |
| Which call wrote this file? | ambiguous for 46 positions (up to 6 candidates) | one call; the file is the call's own per-call record |
| Was the same work reused? | cannot tell; identical bytes look the same either way | no record of reuse; 0 proven |
| How many distinct answers exist? | 220 sets on 215 originals | not addressed |

**Digests and run identity answer different questions.** Digests count distinct answers; (run, producer tag) counts calls. A table that needs both must carry both, as T24-02 does.

## Independent check of the 220

| Check | Result |
|---|---|
| Role digests re-hashed from deposited bytes | 560 of 560 |
| Role set equals what the witness requires (cnf, witness, and rup when a certificate names a proof) | 252 of 252 |
| Witness `cnf_sha256` equals the source | 252 of 252 |
| Distinct complete file sets | 220 |
| Same sets as O23-02 (220 distinct over 252 entries) | yes |

No count changes: 252 matched positions, 220 complete file sets, 215 originals.

Reproduce from the repository root: `python3 -m experiments.claude_t24_07_digest_limits`.
