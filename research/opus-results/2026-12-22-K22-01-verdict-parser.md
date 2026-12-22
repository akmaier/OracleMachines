# K22-01 · An explicit verdict parser for H22-11's verification protocol

Opus (Claude Opus 5.5), 2026-12-22. Base `2117d88db`. Disposable copies and inert stubs: only the existing verifier commands ran, with no solver and no timing. H22-11, I22-11, J22-10 and their outputs are unchanged.

```sh
python3 -m experiments.claude_k22_01_verdict_parser     # about 1 min; a rerun is byte-identical
```

Output: [`verdicts.json`](../../experiments/results/k22-01-verdict-parser/verdicts.json), sha256 `31c6a19e…`. It holds the summary, the stubs, every call in every copy with its full stdout and stderr (temporary paths replaced by `<tmp>`), and the stored-record parse.

## The documented protocol

H22-11 runs two commands. A response counts as a verdict only when it matches that command's documented output exactly.

| Command | Accept | Reject |
|---|---|---|
| `verifier/verify_certificate_v11.py FILE` (its `__main__`) | exit 0; stdout is exactly `ACCEPT`; stderr empty | exit 1; stdout is exactly one line `REJECT: <reason>` with a non-empty reason; stderr empty |
| H22-11's `MODEL` one-liner around `verify_model.verify` | exit 0; stdout is exactly `None`; stderr empty | exit 1; stdout is exactly one of `verify_model.verify`'s reasons: `unknown format`, `cnf hash mismatch`, `"true" must be a list of positive integers`, `clause N falsified`; stderr empty |

Every other response is **unknown**. It is kept with its full text and the first rule it breaks, checked in this order:
1. a signal or no exit status;
2. an exit other than 0 or 1;
3. output on stderr;
4. empty stdout;
5. more than one stdout line;
6. a verdict that contradicts the exit status;
7. an undocumented verdict line.

**H22-11 and J22-10 classify differently.** H22-11 counts any non-acceptance as a passing negative. J22-10 called any non-zero exit with a non-empty last line a semantic rejection.

## Inert stubs

Each stub replaces the verifier in a temporary directory. It is run once with full capture and once through H22-11's unchanged `verify()`. **All 17 stubs gave the expected verdict.**

| Stub | Exit | Strict verdict (why) | H22-11 counts it as a rejection | J22-10 class |
|---|---:|---|---|---|
| clean acceptance (certificate / model) | 0 | accept | no | accepted |
| clean rejection (certificate / model) | 1 | **reject** | yes | semantic rejection |
| import failure | 1 | unknown (stderr) | yes | checker unavailable |
| crash | 1 | unknown (stderr) | yes | crash |
| verifier script absent | 2 | unknown (exit 2) | yes | checker unavailable |
| verifier stops on a missing input | 1 | unknown (stderr) | yes | input missing |
| exit 0, garbage line | 0 | unknown (undocumented line) | yes | malformed |
| exit 1 / exit 0, empty output | 1 / 0 | unknown (empty stdout) | yes | malformed |
| **exit 1 with `ACCEPT`** | 1 | unknown (acceptance line with exit 1) | yes | **semantic rejection** |
| exit 2 with an unknown option | 2 | unknown (exit 2) | yes | malformed |
| **signal after a `REJECT` line** | −9 | unknown (signal 9) | yes | **semantic rejection** |
| **mixed stdout** (progress line, then `REJECT`) | 1 | unknown (2 stdout lines) | yes | **semantic rejection** |
| **truncated stderr** (300-character warning, then `REJECT`) | 1 | unknown (stderr) | yes | **semantic rejection** |
| **model: undocumented reason** | 1 | unknown (undocumented line) | yes | **semantic rejection** |

H22-11 counts 13 of the 17 stubs as rejections where this parser gives unknown. J22-10's fallback calls 5 of them a semantic rejection (in bold). These are the false classifications the afternoon review found, plus two more.

## The 16 J22-10 copies, rerun with full capture

The copies are the full copy plus one copy for each of H22-11's 15 dependencies left out. In each copy, H22-11's `check` ran unchanged through a driver that records each verifier call's complete stdout, stderr and exit, in H22-11's call order. Every call's exit and every negative's (control, witness, source, exit) tuple matched J22-10's stored record.

| Copy | Check completed | Positives | Negatives: reject / unknown | Counted as passing by H22-11 |
|---|---|---|---|---:|
| full copy | yes | 4 accept | **12 / 3** | 15 |
| without `verify_model.py` | yes | 4 unknown | 0 / 15 | 15 |
| without each of the 8 certificate-chain files (`verify_certificate.py`, v4, v6–v11) | yes | 1 accept, 3 unknown | 3 / 12 each | 15 each |
| without the H22-11 or D21-14 module, `deposit.json`, `bundles.tar.gz`, X253's `run.jsonl` or AJ5's `run.jsonl` (6 copies) | **no** (the wrapper stopped: 2 `ModuleNotFoundError`, 4 `FileNotFoundError`) | none | none | none |

Across all 150 negatives in the 10 completed copies:

| | Count |
|---|---:|
| Counted as passing by H22-11 | 150 |
| **Explicit rejections** | **36**, all digest mismatches: 27 model `cnf hash mismatch` and 9 certificate `REJECT: cnf hash mismatch` |
| Unknown: output on stderr (tracebacks: unavailable checker, missing proof) | 102 |
| Unknown: exit 2 (verifier script absent) | 12 |
| Accepted | 0 |

**In the 15 omission copies:** 135 negatives were counted as passing, only 24 of them were explicit rejections, and 111 were unknown. This matches the afternoon review's 111.

**In the full copy:** the 3 omitted-proof controls stop with a `FileNotFoundError` traceback. They stay unknown and are not rejections of an invalid proof.

**Comparison with J22-10.** All 36 records that J22-10 classed as semantic rejections are explicit rejections under the strict parser. So J22-10's fallback misclassified no real record here. It would on the five stub shapes above.

## Stored records alone

J22-10's `diagnostics.json` keeps only the last stdout line and a stderr tail of at most 100 characters. Its 150 negative records parse as:
- **36:** consistent with a rejection, but unconfirmed, because any other stdout lines are not retained;
- **114:** unknown.

The mixed-stdout stub shows the gap: its stored form, with the last line `REJECT`, exit 1 and empty stderr, cannot be told apart from a clean rejection. Only a full capture, as in the fresh reruns, confirms the 36.

## Limits

- **Format, not soundness.** The parser checks that a response follows the documented format. It does not establish that the verifier's reasoning is sound.
- **Rejection reasons.** A certificate's `REJECT:` reason is accepted as any non-empty text. The verifier's reasons are free-form strings.
- **Strict stderr rule.** Any stderr output makes a response unknown. A harmless interpreter warning would therefore also give unknown.
- **This host only.** The reruns used this host's Python 3.15. The tracebacks stored in `verdicts.json` contain its interpreter paths.
