# G22-10: of the 16 originals with a serial fit, only 2 have every witness byte bound at execution. All 16 have timing. Execution-time binding is the gap, not timing

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task G22-10.

- **Module:** `experiments/claude_g22_10_first_hashing.py`, frozen at the claim commit.
- **Results:** `experiments/results/g22-10-first-hashing/run.json`, one row per original file, with:
  - the receipt;
  - the source identity and how it was bound before the call;
  - every witness / sidecar role with its full digest and when it was first hashed;
  - whether the bytes are archived.
- **Repository only.**

## Selection

**The 16 originals** are those with at least one serial combined fit (F21-10 / the midnight review): 9 SAT and 7 UNSAT. 12 are in W6 (D20) and 4 are K20-21 controls.

**A qualifying trial** is a success whose worker CPU and checker CPU come from the same receipt with a serial timer, and whose sum is ≤ 10.0 s. K20-22's threaded readings are excluded. "First" means the first qualifying trial in F21-04's trial order.

## Trace (first qualifying trial per original)

| Original | Label | Trial | worker + checker | Witness: first hashed | Qualifying trials |
|---|---|---|---:|---|---:|
| 02401 | SAT | R19-02 `02401_p0_v7k23` | 4.902 | model: after the call | 1 |
| 02582 | UNSAT | S19-02 `02582__v7k23` | 9.279 | cert: after | 2 |
| 02583 | SAT | D17-02 `02583__v7k25` | 4.054 | model: after | 4 |
| 02774 | UNSAT | S19-02 `02774__v7k23` | 6.693 | cert: after | 3 |
| 02776 | UNSAT | S19-02 `02776__v7k23` | 6.465 | cert: after | 3 |
| 02807 | SAT | D17-02 `02807__v7k25` | 4.813 | model: after | 6 |
| 02830 | UNSAT | S19-02 `02830__v7k23` | 8.547 | cert: after | 3 |
| 02871 | SAT | D17-02 `02871__v7k25` | 5.335 | model: after | 3 |
| 02895 | SAT | D17-02 `02895__v7k25` | 4.920 | model: after | 4 |
| 02903 | SAT | D17-02 `02903__v7k25` | 6.140 | model: after | 6 |
| 02910 | UNSAT | S19-02 `02910__v7k23` | 9.263 | cert: after | 3 |
| 03446 | SAT | S19-02 `03446__v7k23` | 9.255 | model: after | 3 |
| 4779d39e (K20-21) | SAT | `4779d39ea2f2b052_0` | 9.470 | **model: at execution** | 3 |
| abd18d3c (K20-21) | SAT | `abd18d3ca409479a_0` | 9.777 | **model: at execution** | 3 |
| 992c071e (K20-21) | UNSAT | `992c071e4b8fe218_0` | 9.678 | cert: at execution; **rup: after** | 3 |
| a2e7b373 (K20-21) | UNSAT | `a2e7b37318bada8d_0` | 9.525 | cert: at execution; **rup: after** | 3 |

**Source identity holds in all 16:**
- every original was bound before its call: the W6 manifest's `bytes_sha256` for the 12, K20-21's manifest for the 4;
- the archived `.cnf` bytes equal the original digest in 16 / 16;
- every witness and sidecar byte is in a tracked archive (D21-01, E21-01 or the recoveries) in 16 / 16.

## Two flags, kept separate

| Flag | Originals |
|---|---:|
| **missing timing** (no checker CPU in the receipt) | **0 / 16** (by construction: these are the serial fits) |
| **missing execution-time binding** (some witness or sidecar digest first measured after the call) | **14 / 16** |

**The 14 break down as follows:**
- **All 12 D20 originals.** D20's witness digests were first measured at inventory (D20-10 / D20-15), after the calls. The receipts recorded the replay verdict and CPU, not the witness bytes.
- **The two K20-21 UNSAT controls.** K20-21 recorded `witness_sha256` for the certificate at execution, but that 159-byte certificate names its `.rup` sidecar by file name only (`"proof": "992c071e4b8fe218_0.rup"`). The sidecar's digest was first measured afterwards, by E21-01. So the bytes of the proof itself, the part the checker actually verifies, were never bound at execution.

**Only the two K20-21 SAT controls (4779d39e, abd18d3c) have every witness byte bound at execution.** Their model digest was recorded by the run that produced and checked it.

## Reading

- **The 16 serial fits are timing-complete.** Their *identity* rests on bytes first hashed after the call for 14 of them.
- **What the evidence does show:** the archived bytes are sound (they replay) and equal what F21 / E21 measured.
- **What the evidence does not show:** that these bytes are the ones the timed call produced and checked. The exceptions are the two K20-21 SAT models.
- **A certificate that refers to a sidecar by name needs the sidecar's digest recorded at execution too**, or the binding stops at the wrapper.

## Review correction, December 22 at 04:00

The generated JSON field `originals_with_execution_bound_trial_anywhere` counts four originals with a top-level file digest. The [recount of all 53 fitting calls](../../experiments/results/cnf-opus-dec22-early-review/audit.json) finds only **two** original inputs with every witness digest recorded at execution. Each of the six UNSAT control calls still lacks the proof file digest. The first-trial conclusion above holds. We kept the original JSON for comparison and assigned the correction to H22-01.

## Reproduce

```sh
python3 -m experiments.claude_g22_10_first_hashing   # repository only, < 2 s
```
