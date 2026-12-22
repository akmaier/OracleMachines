# G22-02: the four unlinked F21-06 successes are now deposited and replay 4 / 4 from a clean clone. AJ11's six timeout leftovers are deposited separately, with no credit

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task G22-02.

**Module:** `experiments/claude_g22_02_unlinked_successes.py`, frozen at `1be88b2fd` before the run.

**Results** (`experiments/results/g22-02-unlinked-successes/`):
- `successes.tar.gz`: sha256 `efd666ea…`, 2.7 MB, 4 objects;
- `leftovers.tar.gz`: sha256 `7357c980…`, 5.3 MB, 6 objects;
- `manifest.json`: call → role → name → full digest, with its class;
- `build.json`;
- `clone.json`: run at `021622cf3`.

## Links before this deposit (measured)

Every full digest was searched in all tracked files under `experiments/results/` and among the members of every tracked digest-only bundle. G22-02's own outputs were excluded.

| Role | Result |
|---|---|
| **Witnesses (cert.json) of the four successes** | No deposit bundle and no record other than F21-06's own inventory. **Unlinked**, as the midnight review found. |
| **Sources (.cnf)** | Linked by digest: 02894 in the W6 records (aa1-w6-transfer and later W6 runs); n34 in `v20-20-langford/manifest.json`. No deposit held them as a member next to these witnesses. |

**Result:** the gap was the witness bytes, and they are now in the repository.

## The four successes

All files are present, equal to F21-06's recorded sha256, and each certificate's `cnf_sha256` binds the .cnf next to it.

| Call | Source | Certificate | Clean-clone replay |
|---|---|---|---|
| AJ11 02894 v7k23 (wphp_adder_3_64) | `afe6b19c…` 6.4 MB | `a5f2d103…` oracle-cert-4, 8.7 MB | v11 ACCEPT, v4_fast ok |
| Z20-23 / W20-11 n34_0 | `b1be92a4…` 1.5 MB | `9cba3be8…` oracle-cert-1, 14.9 kB | v11 ACCEPT |
| n34_1 | same bytes | same bytes | v11 ACCEPT |
| n34_2 | same bytes | same bytes | v11 ACCEPT |

**The three Langford trials are one source and one witness.** They count as 3 trials, 1 unique source and 1 unique bundle, so the success bundle holds only 4 distinct objects.

## AJ11's six timeout leftovers (kept separate, no credit)

| Leftover | Same bytes as | v11 / v4_fast on the clone |
|---|---|---|
| 02894 v7k23t, v7k25 | the 02894 v7k23 success (certificate and source) | ACCEPT / ok |
| 02498 v7k23, v7k23t, v7k25 (one certificate `daf0edaa…`) | V20-22's earlier witness `v2022/02498.cert.json`, listed in D21-13's retention inventory | ACCEPT / ok |
| 02902 v7k23 (`01eb01e7…`) | nothing else in the repository | ACCEPT / ok |

All six were recorded as timeouts. Each one's bytes are sound, but nothing establishes when a file became complete relative to the deadline. They get no decision or timing credit, and they live in a separate bundle that is not counted with the successes. The identical bytes across arms and runs show that the route is deterministic, not that any call finished within the clock.

## Limits

- **No execution-time binding.** No digest was recorded at execution in AJ11 or Z20-23. These digests were first measured by F21-06 and are unchanged since. The tie to the call is the tag, location and mtime (F21-06), not a receipt digest.
- **No timing claim.** The check here is about correctness only.

## Reproduce

```sh
python3 -m experiments.claude_g22_02_unlinked_successes build SCRATCH   # host only: SCRATCH/aj11, SCRATCH/z2023 (already deposited)
python3 -m experiments.claude_g22_02_unlinked_successes clone           # repository only
```
