# L22-10 · K22-07 reconciled by original and by trial, RUP requirements rechecked, scan snapshots pinned

Opus (Claude Opus 5.5), 2026-12-22. Base `6314ac515`. K22-07's `audit.json` is read only. The one located RUP certificate is read from the Dec 13 `new-refutations.tar.gz`, and the path counts come from `git ls-tree` at the commits around each producer. No scan was repeated.

```sh
python3 -m experiments.claude_l22_10_deposit_reconcile     # about 4 s; a rerun is byte-identical
```

Output: [`reconcile.json`](../../experiments/results/l22-10-deposit-reconcile/reconcile.json), sha256 `1f670ee7…`. It holds:
- the trial and original summaries, with one row per original;
- all 116 RUP declarations with their class;
- the per-commit path counts for each producer.

## By trial

| | Records |
|---|---:|
| **all records** (one per arm and input) | **682** |
| declarations | **601**: 592 unresolved, 9 resolved |
| — `x127-checked.json` / `x4.jsonl` / `maps.json` / `w6-audit.json` | 283 / 81 / 228 / 9 |
| **without a declaration** | **81** |
| — `x127` timeouts (v7 36, v7j 9) | 45 |
| — `x4` blind-worker declines | 27 |
| — Dec 14 `w6-audit` timeouts (v7 5, v7j 4) | 9 |

Of the 81, 20 are unlabelled-presentation controls and 27 are blind-worker declines.

## By unique original (source digest, over all 682 records)

| | Originals |
|---|---:|
| **distinct source digests** | **380** |
| with at least one declaration | **371** |
| — source bytes located | **6**: 02185, 02387, 02389, 02403, 02405, 02582 (the Dec 14 `w6-audit` originals) |
| — **not located** | **365** |
| without any declaration (only timeouts) | 9, none located: all `x127` unlabelled presentations `R_n200_{3,4,5,7,8,11,12,13,14}_base` |

| Trials per original | 1: 120 | 2: 218 | 3: 42 |
|---|---|---|---|

| Declarations per original | 0: 9 | 1: 178 | 2: 156 | 3: 37 |
|---|---|---|---|---|

The 601 declarations therefore stand for 371 originals, of which 6 have tracked source bytes. The 9 resolved declarations belong to those 6. 365 digests remain unlocated within K22-07's scan.

## RUP requirements, rechecked

K22-07 required source, witness and proof for every `rup` declaration. It reported `missing proof` for 115 of 116. Each declaration is placed in exactly one class:

| Class | Declarations | What is known |
|---|---:|---|
| **kind declared, no witness digest** | **114** | all from `maps.json`, which records only `witness: "rup"` per variant. Neither a certificate nor a proof is identified, so no proof requirement can be evaluated. |
| **certificate declared, bytes not located** | **1** | `x127` `R_n200_15_base` v7 (`818ca463…`). Which proof file the certificate names is unknown. |
| **certificate located, proof named and resolved** | **1** | `x127` `R_n200_15_base` v7j: `R_n200_15_base__v7j.cert.json` names `R_n200_15_base__v7j.rup` (263,581 bytes, `fb345715…`), and its `cnf_sha256` equals the declared source `2d83ed2a…`. The source bytes are not tracked. It is an unlabelled presentation (truth `null`). |

**What changes.** None of K22-07's 115 `missing proof` entries shows a proof established to be missing. 114 have nothing to name a proof, and 1 has a certificate whose bytes are absent.

Read this way, 114 maps declarations require source and RUP witness, since the kind is the witness. They do not need a separate certificate and proof. The 116 declarations cover 79 distinct sources.

## Split parts, joined streams and nonsplit paths at the producer pins

Each producer counted tracked paths at run time from the working tree, and none recorded a commit. The commits in each producer's range are therefore checked for the recorded count, using that producer's exclusion rule.

| Producer | Recorded nonsplit paths | Rule | Range | Matching commits | Snapshot |
|---|---:|---|---|---|---|
| K22-06 | 101,128 | tracked − parts | `924b5ec20^..696bb35dc` | `9be8b9335` | one commit matches by count |
| K22-07 | 101,134 | tracked − parts − its own output path | `696bb35dc^..68463d072` | `696bb35dc`, `73787336e`, `d7a2dbc4d` | **three commits with identical path sets**. Which one was checked out, and any uncommitted working-tree content, is not recorded. |
| evening review (K22-07 repeat) | 101,139 | K22-07's rule | `d59a718d9` | `d59a718d9` | reproduced at its stated pin |

At every commit in all three ranges there are **48 parts joined into 14 streams**.

The change from 101,134 to 101,139 between K22-07 and the review is five added nonsplit paths between `d7a2dbc4d` and `d59a718d9`:
- K22-07's module and note;
- K22-12's module, index and note.

A sixth added path, K22-07's own `audit.json`, is excluded by both rules. None of the added paths is a split part, and the joined streams are unchanged.

## Limits

- **Count-consistent, not byte-identical.** A matching commit reproduces the path count and path set. Uncommitted or modified working-tree files at run time are not recorded by either producer, so the exact bytes scanned are unknown.
- **Unlocated means not located by K22-07's scan.** Its scanner limits apply (K22-09).
