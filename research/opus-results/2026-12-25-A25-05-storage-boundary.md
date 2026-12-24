# A25-05 — The physical storage boundary

Task (todo.md A25-05): distinguish the ten U24-06 files from all other tracked deposits referenced by I22-05. For the 487 matched digests, identify any additional stored copies within those deposits by content. Separate repeated references, duplicate physical members and shared objects. Keep all deposits intact.

Script: `experiments/claude_a25_05_storage_boundary.py`. Output: `experiments/results/a25-05-storage-boundary/boundary.json` (sha256 `77d9a64e…`, identical on rerun). The output lists every stored copy of each of the 487 digests.

**Inputs, all read only and pinned:**

- T24-02's table: 252 matched positions, 560 role references and 487 digests;
- I22-05's index: every deposit location of every role;
- U24-06's `storage.json`: its ten files and copy counts;
- all 45 tracked deposit files that I22-05 names, read in memory. Each container member and each loose file is hashed by content, and gzip streams are recognised by their magic bytes rather than by name.

No producer, solver or checker was run. All 45 files have the same sha256 before and after the run, and nothing was written outside the output directory.

## The boundary

I22-05 names **45 tracked deposit files**, all of them in Git:

| Group | Files | What they hold |
|---|---:|---|
| U24-06's ten | 10 | D21-01 and D21-05 `objects.tar.gz`; E21-01 `k20-21.tar.gz` and `k20-22-y2018.tar.gz`; Dec 14 `source-witnesses.tar.gz`; five loose Dec 17 evidence files |
| other tracked deposits | 35 | Dec 16 noon `paired-evidence.tar.gz` and 24 loose `proofs/` files (12 `.cnf`, 12 `.rup.gz`); Dec 16 `ripple-replays.tar.gz`; three more Dec 17 evidence files; G22-01, G22-02 (two), G22-04 and G22-11 containers; `w44-bubble-proof/certs/bubble_3_64.cnf` |

The other 35 files hold 317 members in all.

## Copies of the 487 digests, by content

| Where | 1 copy | 2 copies | Extra copies |
|---|---:|---:|---:|
| in the ten | 36 | 451 | — |
| outside the ten (35 files) | — | — | **0** |
| all 45 files | 36 | 451 | — |

- **No additional stored copy exists.** None of the 317 members in the other 35 files has a digest among the 487. U24-06's count (451 twice, 36 once; 111,212,925 logical bytes of stored copies) is therefore the complete physical count within everything I22-05 names.
- Every stored copy is also listed by I22-05: no copy is unlisted.
- **Positive control:** every one of the 315 locations that I22-05 lists inside the other 35 files (216 digests) is found by the same content scan with its digest. The scan reads those files correctly; they simply hold none of the 487.
- **Name control:** three copies have names that do not carry their content digest. Two are loose Dec 17 model files named after the source and arm, and one is `02582.cnf` in the Dec 14 container. A search by file name would miss these; the content scan counts them.

## Three kinds of repetition, kept apart

| Kind | Count | Bytes stored |
|---|---|---|
| **Repeated references**: one digest named by several role references | 560 references over 487 digests = 73 extra references | none. A reference is a pointer in a record |
| **Duplicate physical members**: one digest stored as more than one member or file | 451 digests in 902 members, so 451 surplus members | 32,006,918 surplus logical bytes |
| **Shared Git objects**: several tracked paths with the same blob | **0** among the 45 files | — |

- All 451 duplicates are pairs in two different files, and none is within one file. In 445 cases the pair is D21-05 `objects.tar.gz` and E21-01 `k20-22-y2018.tar.gz`. In 6 cases it is D21-01 `objects.tar.gz` and E21-01 `k20-21.tar.gz` (U24-06).
- Git does not share these duplicates. Each container is one compressed blob, and its members are not separate Git objects. Every one of the 45 files has a distinct blob.
- Logical bytes: 79,206,007 distinct, and 111,212,925 over all stored copies. The difference is exactly the 32,006,918 surplus bytes.

No deposit was changed, and no deduplication is proposed. A25-06 and A25-07 use this boundary.

**Counts:** 487 digests, 560 references, 45 deposit files (10 + 35). U24-06's totals are confirmed as complete for every location I22-05 names.

Reproduce from the repository root: `python3 -m experiments.claude_a25_05_storage_boundary`.
