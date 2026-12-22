# K22-11 · Direct receipt identities and inferred joins in the 270-input panel count

Opus (Claude Opus 5.5), 2026-12-22. Base `b6b2afbcc`. Stored ledgers and manifests, plus disposable copies. No solver or verifier ran.

```sh
python3 -m experiments.claude_k22_11_identity_ledger     # about 18 s; a rerun is byte-identical
```

Output: [`ledger.json`](../../experiments/results/k22-11-identity-ledger/ledger.json), sha256 `a05c4a31…`. It holds all 978 rows, the 270 keys and the three copy tests.

## Per-row ledger

All **978** panel receipt rows are listed, each with ledger and line:

| Ledger | Rows |
|---|---:|
| X255 grid run 1 | 94 |
| X255 | 278 |
| X259 | 330 |
| X260 | 276 |

Each row gets the following fields:

| Field | Meaning |
|---|---|
| `digest_in_row` | any 64-hex value in the row itself; this would be a direct identity |
| `command` | the ledger's reproduce command: **documented** (J22-04's quoted line) or **missing** (X255 grid) |
| `argument` | how the row's set reaches its manifest: **named in the command** (`x195-heldout2=DIR`, `x243-heldout11/j1=DIR`), **elided** (`...`), or a **path fixed in the code** (x246: X248 / X255 read `x246-wphp-stops/run.jsonl`) |
| `binding` | J22-04's unchanged `bind()`: resolved, ambiguous or unresolved, with the matching manifests |
| `identity` | `direct` only with a digest in the row, otherwise `inferred: <argument>` |

## Result

| | Rows | Keys |
|---|---:|---:|
| **Digest in the row (direct)** | **0** | **0** |
| inferred, set named in the command (x195, x243) | 116 | 36 |
| inferred, elided argument (x202, x211, x215, x225, x228, x237, x239, x240) | 462 | 144 |
| inferred, path fixed in the code (x246), command documented | 306 | 90 (shared with the grid) |
| inferred, path fixed in the code (x246), **command missing** (X255 grid) | 94 | |
| **Total** | **978** | **270** |

Every row resolves through `bind()`. The 270 keys give **270 distinct inferred digests**. **None rests on a direct receipt identity**: the receipts carry only `set`, `id`, `run` and `truth`.

The 18 x243 keys each match two manifests, `j1` (named in the command) and `j3`, which agree on every digest.

So the 270-input count is a count of **inferred** identities. It holds only as long as:
- the manifests chosen by set prefix and id list are the ones the runs read;
- every matching manifest agrees.

## The count with a conflicting or absent manifest

Each copy is a temporary git repository holding only the four ledgers, the manifests of the eleven sets and J22-04. All 978 rows are kept in every copy.

| Copy | Resolved | Ambiguous | Unresolved | Distinct digests |
|---|---:|---:|---:|---:|
| as stored | 270 | 0 | 0 | **270** |
| x243 `j3`: one key's digest changed (conflict with `j1`) | 269 | **1** (`x243:wphp__sinz_4_28`) | 0 | 269 |
| x202 manifest removed (an elided argument) | 252 | 0 | **18** | 252 |
| x246 manifest removed (the code-fixed path) | 180 | 0 | **90** | 180 |

A conflicting manifest withholds the conflicting key and assigns no digest. An absent manifest leaves its set's keys unresolved. In every copy, the count falls by exactly the keys whose inferred identity lost its support, and no inferred identity is promoted to direct evidence.

## Limits

- **Bytes the runs read.** No receipt records which file the run actually read, so the ledger cannot show it. The inference rests on:
  - the set prefix and id list;
  - the command line where it is documented;
  - the manifests' git history: J22-04 found every manifest committed before its ledger and unchanged since.
- **The pre-run sha256 assertion.** It is conditional and unrecorded (J22-04) and adds no direct evidence.
