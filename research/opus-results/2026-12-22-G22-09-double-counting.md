# G22-09: the 502 calls hold 220 original CNFs and 238 distinct bundles. The D20 check key counts 2 bundles twice. One source carries nine different witnesses

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task G22-09.

- **Module:** `experiments/claude_g22_09_double_counting.py`, frozen at the claim commit.
- **Results:** `experiments/results/g22-09-double-counting/run.json`.
- **Input:** F21-04's per-original inventory, 502 calls. Each call has its original CNF digest and its witness roles with full digests, sidecars included. Repository only.

## Three identity views

| | calls | original CNFs | witness only | exact role set (source + witnesses) | successes with a witness |
|---|---:|---:|---:|---:|---:|
| **all four deposits** | **502** | **220** | **238** | **238** | 492 |
| D20 | 90 | 19 | 30 | 30 | 81 |
| K20-21 | 12 | 4 | 8 | 8 | 12 |
| K20-22 | 200 | 200 | 200 | 200 | 200 |
| Y20-18 | 200 | 200 | 199 | 199 | 199 |

**Repeats if every call were counted as separate evidence:**
- 282 calls repeat an original CNF;
- 254 successes repeat an exact bundle.

**Witness-only and exact role set coincide.** No witness set is shared by two different sources: 0 cases. This is expected, because every witness format records its `cnf_sha256`. So a witness never silently merges two inputs.

**Overlaps between deposits:**

| Pair | shared sources | shared exact bundles |
|---|---:|---:|
| K20-22 & Y20-18 | 200 | **198** |
| D20 & K20-21 | 3 | 1 |
| every other pair | 0 | 0 |

The two K20-22 / Y20-18 sources without a shared bundle:
- **02156:** two different valid models, K20-22 `15f4905e…` vs Y20-18 `4faf49b7…` (as F21-03 found);
- **02780:** K20-22 certified it, while Y20-18 left no file.

## Same source bytes, different witnesses

7 sources have more than one distinct witness set. **The extreme case is d9748eb3…**, an R19-01 source labelled UNSAT, with **9 distinct witness sets**, from three arms (v7k23, v7j, v7k23t) over repeated runs. Two examples:

| Call | cert.json | rup |
|---|---|---|
| `d9748eb3…__v7k23__0` | `e493bfb8…` | `c9337aef…` |
| `d9748eb3…__v7j__0` | `9a64c4e8…` | `c9337aef…` |

The RUP proof is byte-identical in all nine. The certificates (165–168 bytes, `oracle-cert-1`) differ only in the `proof` field, which names each call's own sidecar file, e.g. `d9748eb30378b8eb__v7j__0.rup`. Counted by exact role set, these are 9 bundles but only 1 proof. Counted by original CNF, they are 1 input.

The full call list is in `run.json` → `example_same_source_different_witnesses`.

## E21-11's and F21-02's distinct-check definitions

| | Scope | Key | Checks |
|---|---|---|---:|
| F21-02 | D20 index units (90) | sorted (role, sha256) of the unit's files + the tracked source digest, if any | **32** (= its recorded 32 launches) |
| E21-11 | D20 (same key, through E21-03's `replay_unit`) + every Y20-18 record | D20 as F21-02; Y20-18 one check per record | 32 + 199 = **231** |

**The two definitions agree on D20 (32).** E21-11 adds 199 Y20-18 checks without deduplication. Those 199 records are 199 distinct role sets, so no Y20-18 check is repeated.

**The D20 key overcounts by 2 against the exact role-set view (32 vs 30).** For sources 1eff9688 and 13392f92, some units carry the source as a `cnf` role, while others take it from a tracked file (`source_tracked`). The bytes are identical, but the key differs. So two identical bundles are each checked twice.

## Reading

- **Evidence counts should be stated per view:**
  - **calls:** 502;
  - **original inputs:** 220;
  - **distinct bundles:** 238, of which 30 are D20.
- **Per original input, several bundles can share one proof** (d9748eb3 above). A count of distinct proofs would need the proof bytes compared on their own, as with the RUP above.
- **The E21-11 / F21-02 launch counts are check counts.** They are not bundle counts: 2 D20 bundles are checked twice.

## Reproduce

```sh
python3 -m experiments.claude_g22_09_double_counting   # repository only, < 1 s
```
