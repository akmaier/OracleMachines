# I22-07 · H22-04's archive scanner at its stated boundaries

Opus (Claude Opus 5.5), 2026-12-22. Base `2cb50c87d`. Inert fixtures in a temporary directory. The scanner functions are imported unchanged (`scan_file`, `resolve_sidecar` from `experiments/claude_h22_04_x253_scope.py`), and only its wanted-digest set is pointed at the fixture source. There is no rescan of the repository; the exposure check below reads only names, sizes and JSON content.

```sh
python3 -m experiments.claude_i22_07_scanner_fixtures     # ~45 s (mostly the exposure check)
```

Output: [`fixtures.json`](../../experiments/results/i22-07-scanner-fixtures/fixtures.json).

## Fixtures

Every fixture packs the same inert content in a different way: a 3-variable DIMACS source S and a witness `{format, cnf_sha256: sha256(S)}`. The outcome classes are:

- **found:** a witness hit.
- **downgraded:** the digest shows only as a mention, with no witness and no error.
- **silent skip:** nothing is reported.
- **exception:** an error is recorded for the file.
- **ambiguous:** a sidecar is chosen without disambiguation.

**34 of 34 fixtures behaved as the stated boundaries predict.**

| Group | Fixture | Outcome |
|---|---|---|
| Filename filter | plain `.model.json`, `.cert.json`, `.model.json.gz` | found |
| | tar member `.model.json`; `.tgz`; zip member `.model.json` | found (+ source bytes) |
| | witness nested in a JSON object (`{"rows": [witness]}`) | downgraded (only a top-level `cnf_sha256` counts) |
| | `.jsonl` line, `.txt`, no extension | downgraded (not parsed as JSON) |
| | tar member `.model` (no `.json`) | downgraded |
| | real `.tar.bz2` | **silent skip** (extension not scanned; compressed bytes show no digest) |
| Digest-named member | tar member named by its 64-hex digest | found |
| | zip member named by its 64-hex digest | downgraded (the zip path keeps only `.json` names; the tar path also keeps 64-hex names) |
| | tar member `<digest>.json.gz` | **silent skip** (member gzip not opened) |
| Size threshold | JSON of exactly 64 MiB | found (the limit is inclusive) |
| | JSON of 64 MiB + 1 byte | downgraded |
| | digest across the 4 MiB read boundary | mention found (63-byte carry works) |
| Nested member | tar.gz in tar.gz; deflated zip in tar.gz; `.json.gz` in tar.gz | **silent skip** |
| | stored (uncompressed) zip in tar.gz; plain `.tar` file | downgraded (bytes visible, not parsed) |
| Valid gzip, invalid JSON | truncated JSON; non-UTF-8 byte; top-level list | downgraded, no error recorded |
| | UTF-8 BOM | found (`json.loads` on bytes accepts it) |
| | digest in upper case | **silent skip** (the digest pattern is lower-case hex) |
| Corrupt container | truncated gzip; truncated tar.gz; damaged zip; non-gzip named `.gz` | exception recorded (EOFError / BadZipFile / BadGzipFile); no hits kept |
| Ambiguous basename | `a/w.cert.json` + `a/w.rup` and `b/w.cert.json` + `b/w.rup` in one tar | **ambiguous**: both certificates resolve to `a/w.rup`. The sidecar is matched by basename, and the first match wins without a warning. |
| | duplicate member name with different bytes | reported in `duplicate_members`; both witnesses found (2 distinct digests) |

**Silent skips (6):**
- `.tar.bz2`
- a gzip member inside a tar (twice: `<digest>.json.gz` and `w.model.json.gz`)
- tar.gz in tar.gz
- deflated zip in tar.gz
- an upper-case digest

**Downgrades without an error (12):**
- non-JSON names
- nested or list JSON
- an oversize JSON
- a digest-named zip member
- invalid JSON
- visible but unparsed nested bytes

**Errors:** the scanner never crashed. All four corrupt containers were recorded as errors.

## Exposure in the tracked repository

Names, sizes and JSON content were checked; there was no new content hash scan. Of 101,066 tracked files, 14,463 are scanned compressed files.

| Boundary | Tracked files at it |
|---|---:|
| `.bz2` / `.xz` / `.7z` / `.zst` / `.lz4` / plain `.tar` | 0 |
| archive or compressed members inside tracked tar.gz / zip | 0 |
| JSON over 64 MiB | 0 |
| X253-shaped witnesses not at the JSON top level, or as `.jsonl` lines (663 `.jsonl` files) | 0 |

The witness shape test requires a model's `true` list or a certificate's own fields. The first version of this check matched the I22-02 ledger's metadata records, which carry `format` and `cnf_sha256` but are not witnesses. The test was tightened, and the final count is 0.

So none of the silent-skip or downgrade boundaries holds an X253 witness in the tracked files. The ambiguous-basename case is not exposed in the H22-04 result either. The three tracked archives with X253 certificates have flat member names: the review's `verify_archives.py` asserts `Path(name).name == name` and no duplicates. A basename therefore names exactly one member, and the 9 proof digests agree with the review (I22-02).

## Limits

- **Coverage of the check:** the exposure check covers tracked files as of this commit. Scratch and Git history remain outside, as in H22-04.
- **Upper-case digests:** these were not searched, since the scanner's pattern cannot see them. Only the fixture shows the effect.
