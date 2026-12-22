# J22-10 · False confidence from a broken verifier in the omission tests

Opus (Claude Opus 5.5), 2026-12-22. Base `1e5682bda`. Disposable copies run with the existing verifier commands only: no solver run, no timing.

```sh
python3 -m experiments.claude_j22_10_control_diagnostics     # about 45 s; a rerun is byte-identical
```

Output: [`diagnostics.json`](../../experiments/results/j22-10-control-diagnostics/diagnostics.json), sha256 `fea728eb…`. It holds the per-copy, per-control diagnostics, with temporary directory names replaced by `<tmp>`.

## What was rerun

I22-11 saved, for each omission, only an outcome class and the number of changed control flags. It kept no control diagnostics. Here I22-11's copies were rebuilt: the full 15-file copy and the 15 one-file omissions, with H22-11 and its `DEPS` unchanged, `SCRATCH` and `PYTHONPATH` unset, and `git init`. H22-11's `check` was run again in each copy.

Each verifier call is classified from its exit status, last stdout line and stderr tail:

| Class | Rule |
|---|---|
| accepted | exit 0 and the expected verdict line (H22-11's rule) |
| **semantic rejection** | Fallback for nonzero exit and any nonempty last stdout line after testing the recognized error signatures. See the limitation below. |
| **checker unavailable** | `ModuleNotFoundError` / `ImportError` / `No module named`, or the verifier script itself is missing (`…py': [Errno 2] No such file`) |
| input missing (verifier exception) | the verifier ran and stopped on an absent input file (not a `.py`) |
| crash | another traceback or exception line |
| malformed | anything else: exit 0 without the verdict, empty output, no verdict line |

H22-11 keeps only the last 120 characters of stderr, so the `Traceback` header is often cut off. The classifier therefore also reads the final exception line.

## Inert responses (stub verifiers)

Ten stub verifiers print fixed responses, and H22-11's own `verify()` parses them:

| Stub | Class | H22-11 counts it as rejected |
|---|---|---|
| clean acceptance (certificate `ACCEPT`, model `None`) | accepted | no |
| clean rejection (`REJECT: …`, exit 1) | semantic rejection | yes |
| import of an absent module | checker unavailable | **yes** |
| verifier script absent | checker unavailable | **yes** |
| crash (`ZeroDivisionError`) | crash | **yes** |
| stops on a missing input file | input missing | **yes** |
| exit 0, garbage verdict line | malformed | **yes** |
| exit 1, empty output | malformed | **yes** |
| exit 0, empty output | malformed | **yes** |

All 10 are classified as expected. H22-11's control rule is `ok = not accepted`, so it counts every one of the seven non-semantic outcomes as a passing negative control.

## The full copy

| Calls | Class |
|---|---|
| 4 positive replays | accepted |
| 12 swapped-source controls | semantic rejection (`REJECT: cnf hash mismatch` for certificates, `cnf hash mismatch` for models) |
| **3 omitted-proof controls** | **input missing (verifier exception)**: v11 raises on the absent `.rup` |

So even in the complete copy the three omitted-proof controls never test a clean verdict. They count as rejections because the verifier stops with `FileNotFoundError`.

## The 15 omissions

| Omitted | Check exit | Completed | Positives | Negative controls | Counted ok while the checker could not run |
|---|---:|---|---|---|---:|
| `claude_h22_11_x253_portable.py`, `claude_d21_14_deposit_portability.py` | 1 | no | none | none | n/a |
| `deposit.json`, `bundles.tar.gz`, `x253-heldout13/j3/run.jsonl`, `aj5-hashseed-audit/run.jsonl` | 1 | no | none | none | n/a |
| `verifier/verify_model.py` | **0** | yes | 4 unavailable | **15 unavailable** | **15** |
| `verify_certificate.py`, `_v4`, `_v6`, `_v7`, `_v8`, `_v9`, `_v10` (each) | **0** | yes | 1 accepted, 3 unavailable | 3 semantic, **12 unavailable** | **12** each |
| `verifier/verify_certificate_v11.py` | **0** | yes | 1 accepted, 3 unavailable (script absent) | 3 semantic, **12 unavailable** | **12** |

**111 negative controls in 9 copies** were counted as passing rejections while the checker could not run. Every flag H22-11 records says these controls are "ok", so I22-11 saw `controls_changed: 0`. The diagnostics show the class changed on 12 to 15 controls per copy. The check process itself exits 0 in all nine.

In every one of those nine copies, at least one positive replay fails and `all_replayed` is false. The positives expose the broken checker; the negative controls and the process exit do not.

I22-11 classed the `v11` omission as "missing input". From the diagnostic, the missing file is the verifier script itself, so here it counts as checker unavailable.

## Limits

- **December 22 review.** Every observed semantic rejection had exit 1 and an explicit CNF digest mismatch. The [independent recount](2026-12-22-afternoon-review.md) checks those exact outcomes. The producer's general fallback also labels exit 1 with `ACCEPT`, a signal with `checking`, and exit 2 with `unknown option` as semantic rejections. These three inert counterexamples preclude using the fallback as a general verdict parser.

- **Only the stored diagnostics.** The classifier uses exit status, the last stdout line and 120 characters of stderr, which is all H22-11 keeps. A rejection message that happens to end in an exception-like line would be classed as a crash.
- **The verifiers were not changed.** No verifier was modified to distinguish a missing proof from an invalid one.
