# J22-09 · Scope of I22-07's negative findings for the 154 unchecked X253 inputs

Opus (Claude Opus 5.5), 2026-12-22. Base `1e5682bda`. Tracked files only: nothing was recovered or generated, and no solver ran.

```sh
python3 -m experiments.claude_j22_09_negative_scope          # all tracked files, about 20 min on 4 workers
python3 -m experiments.claude_j22_09_negative_scope parts    # the split gzip files joined from their parts, about 10 min
```

Outputs:
- [`scope.json`](../../experiments/results/j22-09-negative-scope/scope.json), sha256 `e8a97d32…`: the summary, fixtures, unreadable files and one entry per input.
- [`parts.json`](../../experiments/results/j22-09-negative-scope/parts.json), sha256 `88f0a585…`.

## A wider scanner

I22-07 found the H22-04 scanner misses or downgrades several cases:
- it silently skips upper-case digests, nested archives and `.bz2`;
- it downgrades witnesses to mentions when they are nested in JSON, written as JSON lines, or stored in `.txt` or extension-less files.

This module is a separate scanner; H22-04 and I22-07 are unchanged. It looks for the **154 X253 originals that I22-01 lists without a checked answer**: 42 prior SAT and 112 prior UNSAT.

| Aspect | Rule |
|---|---|
| Containers | Recognised by their bytes: gzip, bz2, xz, zip, and tar (plain or compressed), nested up to depth 4. A stream announcing 7z, zstd, lz4 or rar is listed as unsupported. A container that fails to open is listed as unreadable. |
| Digests | Every 64-hex window in every leaf stream, in any letter case; the case of each hit is recorded. |
| Source bytes | A leaf stream whose own sha256 is a wanted digest. |
| JSON layouts | A leaf with a hit is parsed as one JSON document, or else as JSON lines. Every object, at any depth, is tested. |
| Witness-shaped | A digest under `cnf_sha256`, `cnf`, `source_sha256`, `sha256` or `original_sha256`, plus a `true` list, an `oracle-cert` format prefix, a `proof` field or a `kind` of `rup`, `drat` or `lrat`. |
| Usable flag | The scanner accepts an `oracle-model` prefix with a `true` list, or an `oracle-cert` prefix with a resolved proof. This flag only selects candidates. Archive names must be unique. For a loose file either the plain name or its gzip variant suffices, even if both exist. |

## Inert fixtures

All 19 fixtures gave the expected result.

| Fixture | Result |
|---|---|
| lower-, upper- and mixed-case digest in a model | witness, usable; case recorded |
| witness nested in `{"rows": [...]}` | witness (nested), usable |
| two witnesses as JSON lines | 2 witnesses (layout `jsonl`) |
| `.txt` holding a witness | witness, usable |
| digest with no witness payload | mention only |
| source bytes | source bytes |
| tar in tar; gzip in tar; zip in tar.gz; `.bz2`; `.xz` | witness, usable |
| certificate with its proof / without it / with two same-basename proofs | usable / not usable / not usable |
| 7z magic; nesting at depth 5 | unsupported |
| truncated gzip | unreadable |

## Repository result: 154 inputs

| | Inputs | Notes |
|---|---:|---|
| Files scanned / streams | 101,127 / 117,133 | |
| Inputs with any mention | 154 | 968 mentions, **all lower case** |
| Inputs with an upper- or mixed-case mention | **0** | |
| Inputs with source bytes | **2** | `shaped_hall__sat_345_2_2` and `wphp__sinz_3_116`, both in `g22-01-aj5-witnesses/focus-sources.tar.gz` (as in I22-06) |
| Inputs with a witness-shaped object, in any layout | **0** | |
| Inputs with a usable witness | **0** | |

By prior label: SAT 42 inputs, 1 with source bytes; UNSAT 112 inputs, 1 with source bytes.

**All mentions sit in 11 files.** These are tables, manifests and inventories, and none holds a witness. Six of them name all 154 inputs:
- `x253-heldout13/j3/run.jsonl`;
- `g22-01-aj5-witnesses/inventory.jsonl`;
- `h22-04-x253-scope/scope.json`;
- `i22-01-x253-table/table.{json,csv}`;
- `i22-06-aj5-uncorroborated/records.json`.

The other five name fewer: `ac10-miss-cells/run.jsonl` (20), `x253-heldout13/j3/run.json` (16), `ac13-php-cache/run.jsonl` (5), `g22-01-aj5-witnesses/manifest.json` (2) and one experiment module (1).

## Unsupported containers and unreadable files

| Kind | Count | Files |
|---|---:|---|
| Unsupported formats (7z, zstd, lz4, rar) or nesting deeper than 4 | **0** | |
| Unreadable | **14** | the first part, `history.gz.part-0000`, of 14 split gzip files (`cnf-guard-*`, `cnf-probe-*`, `cnf-history-layers/full-{0,1}`, `cnf-stopped-origins`, `cnf-whole-pool-priority`). One part alone ends before the gzip end-of-stream marker. |

The `parts` step joined each split file from its tracked parts in order, in memory, and scanned it as one stream:
- 48 parts were joined into 14 files. The [review](2026-12-22-afternoon-review.md) counted 1,992,924,334 compressed bytes and 27,503,861,760 decompressed bytes. All 14 payloads have SQLite headers.
- all 14 are readable when joined;
- they contain **no mention, source bytes or witness** of any of the 154 digests.

## Scope of I22-07's negative findings

For these 154 inputs, none of the cases I22-07 identified hides a witness in the tracked files:
- upper-case digests;
- nested JSON, JSON lines and `.txt` layouts;
- nested and `.bz2` / `.xz` containers;
- split gzip files.

The scan identified two original inputs and no witness-shaped object in its supported layouts. It searched the joined SQLite payloads for contiguous hexadecimal digest strings without decoding database rows.

## Limits

- **Untested encodings.** A digest stored in another encoding, such as base64 or binary, would not be found.
- **Key names.** A witness that names the digest under a key outside the listed ones would be missed.
- **Size and depth.** The 512 MiB input limit applies to individual files before unpacking. The JSON parser handles payloads of at most 64 MiB. The archive depth limit is four. The joined streams are scanned separately.
