# L22-02 · The later witness joins for the twelve fitting originals

Opus (Claude Opus 5.5), 2026-12-22. Base `6eaa1a5af`. Tracked records and archives only. Nothing was solved or regenerated, and no deposit was edited. The two 02583 models were checked by `verifier/verify_model.py` (unchanged) in an empty temporary directory.

```sh
python3 -m experiments.claude_l22_02_witness_joins     # about 2 s; a rerun is byte-identical
```

Output: [`joins.json`](../../experiments/results/l22-02-witness-joins/joins.json), sha256 `c9524302…`. Per set it holds every record naming each digest (manifest, unit, JSON path), the deposit object and stored bytes, the join status of each fitting call, and whether the call's receipt names the digest.

## Sets and records

The 13 sets are K22-05's 41 fitting calls grouped by source and witness (roles from H22-01). They cover 12 originals.

Every later record that names a digest for a call is read as a manifest of (unit, role, digest):

| Manifest | Records | What it is |
|---|---:|---|
| D20-01 inventory | 91 | files hashed in scratch per call after the runs |
| D20-02 r1902-receipts | 18 | R19-02's files hashed after the run |
| D20-03 witness identity | 16 | D17-01 repeat files against the Dec 17 archive |
| D20-05 replay index | 183 | per-call paths `d20-01/<run>/<tag>.<role>` |
| D20-10 T19-24 links | 32 | S19-07 originals and T19-24 reruns, with file mtimes |
| F21-04 original inventory | 618 | every trial with its witness and `first_measured` |
| D21-01 deposit manifest | 126 | one object per distinct digest, with the units it stands for |

The join maps unit → role → digest. A unit whose role resolves to two digests is a **conflict** and gets no witness.

## Where each set traces

| Result | Sets |
|---|---:|
| witness bytes stored and rehashed equal | **13** |
| in D21-01 `objects.tar.gz` (member named by its digest) | 11 |
| in `cnf-opus-dec17-review/evidence/*.model.json.gz` (02807, 02903) | 2 |
| source bytes stored and rehashed equal | **13** |
| in D21-01 | 9 (the two 02583 sets share one) |
| in Dec 17 evidence (02401, 02807, 02903) | 3 |
| in the Dec 14 `source-witnesses.tar.gz` (02582, J22-07's location; **not** in D21-01's manifest) | 1 |
| fitting calls whose join is single for every role | 41 |
| conflicts anywhere in the join | **0** |
| D21-01 members whose name ≠ the sha256 of their bytes; objects listed without a member | 0; 0 |

## Identical bytes reused, kept apart from execution evidence

| Witness | Fitting calls | Units naming the same witness bytes |
|---|---:|---:|
| 02401 `f3c65672` | 1 | **1** |
| 02582 `2d34805d` | 2 | 5 (also D17-02 v7k23 / v7k23t, S19-02 v7k25) |
| 02583 `49bc558f` | 2 | 4 |
| 02583 `8bfcc530` | 2 | 4 |
| 02774 `61741ce9`, 02776 `c6330441`, 02910 `91727e2b`, 03446 `a1b11476` | 3 each | 3 each |
| 02830 `5b6f4570` | 3 | 5 |
| 02871 `8b5e9a44` | 3 | 5 |
| 02895 `dbda771e` | 4 | 6 |
| 02807 `d6cdb32c` | 6 | 9 (D17-01 p0–p3, D17-02, S19-02, S19-07, T19-24, the Dec 17 archive) |
| 02903 `5a7f5a91` | 6 | 9 (the same pattern) |

12 of the 13 sets are named for several units. D21-01 stores one object per digest and lists its units, so the deposit cannot show whether each unit wrote the bytes itself or the bytes were written once.

**Direct execution evidence.** The call's own receipt names the witness digest for **0** of the 41 fitting calls (L22-01). It names the source digest for 9 (D17-01 and R19-02). Every witness association rests on the later records above.

## The two explicit cases

**02583: two models.** Both models name the same `cnf_sha256` (`92c5ef9a…`). The source is stored in D21-01.

| Model | Fitting calls | All units with these bytes | `verify_model.py` on the exact source |
|---|---|---|---|
| `49bc558f` | S19-02 v7k23, v7k23t | + S19-07 / T19-24 v7k27 | exit 0, `{"total": 1, "failed": 0}` |
| `8bfcc530` | D17-02 v7k25, S19-02 v7k25 | + S19-07 / T19-24 v7k25 | exit 0, `{"total": 1, "failed": 0}` |

The models assign 37,964 variables differently. They split by arm: the v7k23 / v7k23t / v7k27 units carry one, the v7k25 units the other. No unit carries both. These are two distinct valid models, and neither is associated with a call by its receipt.

**02401: the singleton.** One call, R19-02 `02401_p0_v7k23`, and one unit with these bytes. The digest is named by:
- D20-02 (hashed from scratch after the run);
- D20-05;
- F21-04 (`first_measured`: at inventory D20-02, after the call);
- D21-01.

The receipt names the source but not the model. Its source is stored in the Dec 17 evidence, not D21-01.

**Reuse across arms in the Dec 17 archive.** 02903's `_v7k23.model.json.gz` and `_v7k25.model.json.gz` decompress to the same bytes (`5a7f5a91`). Their `ag1.jsonl` records give different routes (`pair_first_pair`, `matching_model`). 02807's two files differ (`46bff88f`, `d6cdb32c`). Which file was written by which call cannot be told from the stored records.

## Tests on copies

| Test | Result |
|---|---|
| all six inventories and the D21-01 objects in reversed order | identical join (unit → role → status, digests and naming manifests) |
| a conflicting copy of D21-01 that also lists `S19-02/02583__v7k23` under the other model `8bfcc530` | exactly one unit changes, `S19-02/02583__v7k23`, now a conflict; no other unit is affected |
| a copy of D21-01 with 02401's model digest replaced by `0…0`, member bytes unchanged | that object alone is reported as unmatched |

## Limits

- **Later records only.** Every witness association comes from records made after the calls. Agreement between six inventories and the deposit shows that they are consistent with each other, not that a call produced the bytes.
- **Two verifier runs.** Only the two 02583 models were rechecked here. The other witnesses were replayed in earlier reviews.
- **Join keys.** Units are identified by run and call tag. A record that names a digest under another identifier is not joined.
