# M23-08 · Six name-only proof files against their producer records

Opus (Claude Opus 5.5), 2026-12-23. Base `201eab4cb`. Each producer is read at the commit that added its result:
- AG1 `7efa77aa1` (ledger);
- AH3 `6d4060ffc`;
- AI3 `b1f6065e0`;
- AJ3 `13abc9407`.

The module source is parsed with `ast`, and logs and proofs are read with `git show`. Nothing was regenerated, solved, checked or timed.

```sh
python3 -m experiments.claude_m23_08_name_only_proofs     # about 3 min (one git grep at the base); a rerun is byte-identical
```

Output: [`proofs.json`](../../experiments/results/m23-08-name-only-proofs/proofs.json), sha256 `0e4d0006…`. It holds:
- per producer: assertions, writes, logged fields and tracked files at its pin;
- every logged UNSAT row with its file;
- per proof file: digests, line count, format, ledger digest, tracked mentions and the host-only source check.

## Code assertions against logged hashes

| Producer | Source-hash check in code, at its pin | Digest fields in its log | Proof and source files written |
|---|---|---|---|
| **AH3** | `assert sha256(src) == AG1 ledger[id]['sha256']` (main) | **none** | `<id>.rup.gz` and `<id>.cnf` |
| **AI3** | the same assertion (main) | **none** | `<id>_<config>.rup.gz` |
| **AJ3** | **none**: its `one()` passes `W6DIR/src/02188.cnf` straight to AI3's `child()`, and AI3's assertion sits in AI3's `main()`, which AJ3 never runs | **none** | through AI3's `child()`: `<id>_<config>.rup.gz` |

- **No log records a source or proof digest.** The binding of a proof to its source rests on the AH3 and AI3 code assertions, which held when those runs completed, and on the file name.
- **For AJ3's `02188_v36.rup.gz`, not even a code assertion checked the source bytes.**

## What a clean checkout has

| File | At the base | Lines (log) | Format | Source bytes tracked | Ledger digest in tracked text |
|---|---|---|---|---|---|
| `ah3-checked-refutations/02186.rup.gz` | present | 44,130 (44,130) | ok, ends in the empty clause | **no** | AG1 ledger, AA1 W6 table, AB8 |
| `ah3-checked-refutations/03201.rup.gz` | present | 2,539 (2,539) | ok | **no** | same three |
| `ah3-checked-refutations/03231.rup.gz` | present | 2,725 (2,725) | ok | **no** | same three |
| `ai3-offline-refutations/02189_v89_shuffle_1.rup.gz` | present | 90,754 (90,754) | ok | **no** | same three |
| `ai3-offline-refutations/02235_v89_shuffle_1.rup.gz` | present | 72,819 (72,819) | ok | **no** | same three and AB14 |
| `aj3-random-250-1/02188_v36.rup.gz` | present | 196,382 (196,382) | ok | **no** | same three |

**The checkout has:**
- the six proofs, each with its own line count matching the log, a well-formed RUP format and a final empty clause;
- each source's **digest** in three or four tracked ledgers.

**It has no source bytes.**
- AH3 wrote `<id>.cnf` beside each proof, and no ignore rule excludes it, but none is tracked.
- The AG1 ledger names a scratch path for each source (`…/scratchpad/w6/src/<id>.cnf`).

So none of the six proofs can be checked against its formula from the repository.

**Logged refutations without a file.** AI3 logged six UNSAT rows. Only the two `v89_shuffle_1` proofs are tracked. The other four have no file at AI3's pin or at the base:
- `02189` `v89_shuffle:0` (91,998 lines) and `v36` (106,448);
- `02235` `v89_shuffle:0` (77,439) and `v36` (82,614).

## Host-only bytes (not checkout evidence)

On this host the AG1 scratch paths still exist, and all six files hash to their ledger digest. They are on this host only. Nothing in the repository holds them, and they are reported apart from the checkout.

## Limits

- **Code assertions are not records.** That an assertion held is inferred from the run completing and logging rows. The assertion's input is not logged.
- **Proof validity is not rechecked.** Both checkers' verdicts (`ref`, `arr`) are as logged. A recheck needs the source bytes, which the checkout lacks.
