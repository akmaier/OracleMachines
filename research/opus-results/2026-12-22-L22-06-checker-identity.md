# L22-06 · Negative transcripts re-classified with explicit checker identities

Opus (Claude Opus 5.5), 2026-12-22. Base `dfb51b029`. Only K22-01's saved transcripts are read (exit, stdout and stderr per call). Nothing was re-run. The classifier is separate code and does not import K22-01's parser.

```sh
python3 -m experiments.claude_l22_06_checker_identity     # < 1 s; a rerun is byte-identical
```

Output: [`identity.json`](../../experiments/results/l22-06-checker-identity/identity.json), sha256 `d92413e3…`. It holds the checker table, every negative with its checker, verdict and reason, per-copy counts, unique pairs and the 13 fixtures.

## Checker identities and the rule

Each transcript is bound to a checker by its `kind` through a fixed table:

| Kind | Checker | Acceptance | Rejection |
|---|---|---|---|
| `cert` | `verifier/verify_certificate_v11.py` (CLI) | stdout exactly `ACCEPT`, exit 0 | one line `REJECT: <reason>`, exit 1 |
| `model` | H22-11's MODEL one-liner around `verifier/verify_model.py`'s `verify()` | stdout exactly `None`, exit 0 | one of `verify()`'s documented reasons, exit 1 |

Both protocols require empty stderr.

| Case | Verdict |
|---|---|
| a kind outside the table | unknown: *no checker identity* |
| a response that fits the other checker's protocol but not its own | unknown: *other protocol's response* |

A negative counts as an **explicit rejection** only when all three hold in the same copy:
1. it exactly matches its own checker's rejection;
2. it is a swapped-source call, with `source_from` set and different from the witness;
3. a positive of the **same checker and witness** is exactly accepted.

Unknowns are then split by stderr:
- *checker unavailable*: `No module named`, `can't open file`;
- *proof file missing*: a `FileNotFoundError` naming a `.rup`;
- other.

Unique pairs are (checker, witness, replacement source). A pair repeated within one copy counts once there and is flagged as a duplicate swap.

## Reconciliation

| | Count |
|---|---:|
| copies | 16 |
| copies whose wrapper stopped before any test | 6 |
| negative calls | 150 |
| **explicit rejections** | **36** |
| **unknown** | **114** |
| — checker unavailable | 111 |
| — proof file missing (full copy, omitted proof) | 3 |
| accepted negatives | 0 |
| **unique pairs** | **12** |
| duplicate swaps within a copy | 0 |
| agreement with K22-01's verdicts | 150 / 150 |
| agreement with the evening review's recount (36 / 12; 111 + 3 + 6) | yes |

| Pairs | Copies in which each is rejected |
|---|---|
| 3 model swaps (`random3__200_0` ← `164_15`, `200_22`, `200_24`) | 9 each: the full copy and the eight certificate-verifier omissions |
| 9 certificate swaps (`164_15`, `200_22`, `200_24` crossed) | 1 each: the full copy only |

**Per copy.**
- **Full copy:** 12 rejections and 3 proof files missing, with all 4 positives accepted.
- **Eight certificate-verifier omissions** (`verify_certificate.py`, v4, v6–v11): 3 model rejections each. The 12 certificate negatives have *checker unavailable*, and only the model positive is accepted.
- **`verify_model.py` omission:** all 15 negatives have *checker unavailable*, and no positive is accepted. The certificate checker also fails without that file.

All 114 unknowns are *stderr only*. No transcript has an unknown kind, another protocol's response or an accepted negative.

## Fixtures

These are copies of the full copy's transcripts. All 13 gave the expected verdict and reason.

| Fixture | Verdict, reason |
|---|---|
| certificate swap; model swap (controls) | reject, documented rejection |
| kind `drat` | unknown, no checker identity |
| a certificate transcript with the model checker's `cnf hash mismatch` | unknown, other protocol's response |
| a model transcript with `REJECT: cnf hash mismatch` | unknown, other protocol's response |
| the certificate positive for the witness removed | unknown, no accepted positive for this checker and witness |
| that positive present with exit 1 | unknown, no accepted positive |
| the swap duplicated in one copy | reject, flagged duplicate; unique pairs still 12 |
| `REJECT` line plus a traceback on stderr | unknown, mixed stdout and stderr |
| `REJECT` line with exit 0 | unknown, rejection with exit 0 |
| `ACCEPT` on a negative | accepted (control failed) |
| an extra stdout line before `REJECT` | unknown, not exactly one stdout line |
| `source_from` equal to the witness | unknown, not a swapped-source call |

## What these checks cannot establish

- **Source binding only.** All 36 rejections are `cnf hash mismatch` on a swapped source. None presents a logically invalid proof or model for its own correctly bound source. Proof checking itself is not exercised.
- **Identity by table.** The transcripts record `kind`, not the command line. The checker identity comes from the table above, as H22-11's harness runs it, and is not read from the transcript.
