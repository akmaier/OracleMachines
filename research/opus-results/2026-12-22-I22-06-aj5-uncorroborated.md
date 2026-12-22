# I22-06 · What the records hold for the 140 uncorroborated AJ5 reports

Opus (Claude Opus 5.5), 2026-12-22. Base `655097d9c`. Records only; no solver calls, no replays.

```sh
python3 -m experiments.claude_i22_06_aj5_uncorroborated     # ~1 s
```

Output: [`records.json`](../../experiments/results/i22-06-aj5-uncorroborated/records.json) (summary, per-family table, the 14 neither cases, one record per input).

## Population and fields

The population comes from I22-01's table:
- **140 inputs:** AJ5 reported an answer, but no bundle or raw proof checks it.
- **14 inputs:** neither an AJ5 answer nor checked evidence.

Each input carries four groups of fields:

- **Label provenance.** The X253 manifest's truth label, and how the generator set it, read from the `put()` calls in `experiments/claude_x253_heldout13.py`. There are two routes:
  - a construction flag or literal: `False` for UNSAT families, `True`, `tag == 'sat'` or `sat` for SAT;
  - the truth value returned by the family's `instance()` (parity and mod families).
- **Source bytes.**
  - *Matching bytes:* tracked storage holds bytes with the original digest (H22-04's `source_bytes`, plus G22-01's `focus-sources.tar.gz`).
  - *Reference alone:* the digest is only mentioned.
  - The fields also record whether the digest that G22-01 says was bound at execution equals the original.
- **Retained checker output.**
  - The receipt's replay strings: 6 AJ5 calls and 2 X253 calls per input.
  - Checker CPU.
  - Whether a witness is retained (G22-01 inventory and the H22-04 scan).
- **What the records establish or cannot establish**, derived from these fields.

## The 140 reports

| Family | Inputs | AJ5 SAT / UNSAT | Label set by | Agree with label | Matching bytes |
|---|---:|---:|---|---:|---:|
| shaped_hall | 24 | 12 / 12 | construction (`True` / `False`) | 24 | 1 |
| adder_chain | 20 | 10 / 10 | construction (`tag == 'sat'`) | 20 | 0 |
| php_mix | 15 | 0 / 15 | construction (`False`) | 15 | 0 |
| parity | 14 | 0 / 14 | `instance()` return | 14 | 0 |
| wphp | 13 | 6 / 7 | construction (`sat` / `False`) | 13 | 1 |
| planted3 | 12 | 12 / 0 | construction (`True`) | 12 | 0 |
| mod3_compact, mod3_onehot, mod5_compact, mod5_onehot | 10 each | 0 / 10 each | `instance()` return | 40 | 0 |
| ordering | 2 | 0 / 2 | construction (`False`) | 2 | 0 |
| **Total** | **140** | **40 / 100** | 86 construction, 54 `instance()` | **140** | **2** |

**Agreement and stability:**
- Every certified AJ5 call agrees with the generator label. 139 inputs were certified in all six calls.
- `shaped_hall__sat_345_2_2` was certified only by `v7k23`, in all three rounds.

**Retained checker output:**
- Replay strings: 600 `cert:ok` and 237 `model:ok` across 837 certified calls.
- 0 checker CPU readings and 0 retained witnesses. G22-01's inventory notes that the receipt keeps the replay outcome only, because AJ5 deleted the witness after replay. H22-04's scan found none either.

**Source bytes:**
- **Reference alone:** 138 inputs. The digest equals the one bound at execution for all 140.
- **Matching bytes:** `shaped_hall__sat_345_2_2` and `wphp__sinz_3_116`, both in G22-01's `focus-sources.tar.gz`. These are the only two of the 140 on which X253 itself certified neither arm.

**X253's own receipts:** both arms certified on 82 inputs, `v7k23` only on 56, and neither arm on those 2.

## The 14 neither cases

None of these has a certified call in X253 or AJ5, and none has tracked source bytes.

| Input | Label | Set by |
|---|---|---|
| `php_mix__3_35_0` … `_4` | UNSAT | construction (`False`) |
| `ordering__160_transformed`, `ordering__160_renamed` | UNSAT | construction (`False`) |
| `ordering__155_drop_pred`, `ordering__160_drop_pred` | SAT | construction (`True`; one predecessor clause dropped) |
| `wphp__totalizer_3_116`, `wphp__commander_2_116`, `wphp__order_3_116`, `wphp__bubble_2_116`, `wphp__adder_3_116` | UNSAT | construction (`False`) |

## What the archived records can and cannot establish

**Can establish:**
- **Agreement:** for all 140, every AJ5 certified call recorded the same answer as the generator label. There is no disagreement anywhere.
- **Source binding:** for all 140, the source digest bound at execution equals the original digest (G22-01).
- **Replay reports:** each certified call recorded a replay outcome string. This is the run's own report of its checker.

**Cannot establish:**
- **Re-checking any of the 140 answers:** no witness is retained.
- **That the replay strings are correct:** there is no checker log or witness to run again.
- **Checker time:** there are 0 readings, so no timed coverage.
- **That the generator labels are correct:**
  - 86 come from construction flags in generator code.
  - 54 come from `instance()` return values.
  - Neither kind is a checked proof.
- **Inspecting the input bytes:** 138 of the 140 inputs (and all 14 neither cases) exist here only as a digest. Getting their bytes back would mean regenerating them, which is outside this batch.
