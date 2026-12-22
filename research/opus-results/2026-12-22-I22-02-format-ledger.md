# I22-02 · H22-04's lost format field, repaired in a separate ledger

Opus (Claude Opus 5.5), 2026-12-22. Base `e594896cc` (row frozen at the following commit). Stored archives only; no solver calls, no replays (those are in the review's `verify_archives.py`, re-run byte-identically in I22-01).

```sh
python3 -m experiments.claude_i22_02_format_ledger      # ~4 s
```

Outputs: [`ledger.json`](../../experiments/results/i22-02-format-ledger/ledger.json) (92 records, canonical JSON, sha256 `35184849…`) and [`check.json`](../../experiments/results/i22-02-format-ledger/check.json) (summary, comparison with the review, controls).

## Cause

The scan in `experiments/claude_h22_04_x253_scope.py` reads each witness's `format` and derives the kind from it. When `main()` gathers hits per source digest, it builds each witness entry as `dict(where, kind, proof, size, sha256)` and leaves `format` out. The candidate list then reads `w.get('format')`, which is `None` for all 92. Kind, digests and replays are unaffected. H22-04 and its `scope.json` stay as they are: the scan's digest equals the committed blob before and after this run (`5e89c34a…`).

## Ledger

Each of the 92 candidates (id, archive, member) is read again from its archive. Each record holds:

- the member's sha256 and size;
- the witness's own `format`, and the kind derived from it next to the scan's kind;
- the witness's `cnf_sha256`;
- the source member stored beside it (`<stem>.cnf`, or for G22-11 the cnf role in `deposit.json`) and that member's sha256;
- the manifest's original digest;
- the proof named by the witness: its name, its member and the sha256 of the stored bytes.

| Format | Records | Kind |
|---|---:|---|
| `oracle-model-1` | 81 | model |
| `oracle-cert-1` | 9 | certificate, each with a `.rup` member |
| `oracle-cert-11` | 2 | certificate, self-contained (adder-chain layers; no proof file) |

The 92 records cover 46 inputs with 53 distinct witness files: 80 records from dec16-noon paired evidence, 8 from dec16-review ripple replays and 4 from G22-11.

- **Same as the scan:** for all 92, the witness digest equals `scope.json`'s and the format-derived kind equals the scan's kind.
- **Bound to the original:** for all 92, both `cnf_sha256` and the stored source member equal the manifest digest.
- **Format restored:** the scan has `format: null` on all 92.

## Checks

- **Round trip:**
  - The ledger, parsed back, equals the records.
  - Re-serialising gives identical bytes.
  - A second, independent pass over the archives gives equal records.
- **Against the review's 92 checked records** (`cnf-opus-dec22-morning-review/checked.json`, joined on id, archive and member): 92/92 present. Format, verdict, witness digest, proof digest and source digest agree on all 92, and there are 0 disagreements.
- **Controls on copies of the ledger:** each is compared with the archive-derived records.

  | Copy | Result |
  |---|---|
  | One certificate's format flipped | rejected (`format` field) |
  | One witness digest altered | rejected |
  | One record dropped | rejected (1 missing) |
  | One record duplicated | rejected (duplicate key) |
  | Unchanged copy (positive control) | accepted |

## Notes

- **`random3__200_12`:** its four `oracle-cert-1` records share one proof digest (`42f049ec…`). That proof differs from the saved direct-RUP proof for the same input, as the review noted.
- **Scope:** the ledger covers the candidates in the reviewed H22-04 selection only. The scan's boundaries are unchanged; see H22-04 and I22-07.
