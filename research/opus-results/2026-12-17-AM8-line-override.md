# AM8 — literal-order overrides close AK8's coverage gap: 1,380 / 1,397 corpus certificates expressible, all with v5's verdict; ≥ 2.1× v5 on both large certificates

Task (todo.md AM8): AK8's coverage gap. A per-clause literal-order field (or a set comparison) should make the 842
unconverted corpus certificates expressible, with equal verdicts on all 1,397, while keeping at least 1.8× v5's speed on
o5_64 and W6 02870.

**Verdict: confirmed, apart from 17 certificates that remain inexpressible.**

- **Coverage.** With optional overrides, 1,380 of AJ9's 1,397 certificates become expressible (AK8: 544). All 1,380 get v5's verdict.
- **The 17 still inexpressible:**
  - 11 have a source that breaks the one-clause-per-line layout, which is a precondition of the format;
  - 6 name a local clause that is not a source clause at all.

  10 of the 17 are accepted by v5; those are certificates the format cannot express, not wrong verdicts.
- **Speed.** Re-timed back-to-back at load about 21: 2.17–2.29× v5 on o5_64 and 2.13–2.23× on W6 02870, above 1.8× on both. The panel's own single timing of 02870 read 1.40×, because v5 happened to run fast in that sample. AK8 had measured 2.11×.

## The change

This applies to `verifier/verify_capacity_lines.py` (the oracle-cert-4L verifier, AK8's new file). The new fields are optional, so earlier 4L certificates are unaffected.

- **The fields.** `pigeon_override` and a per-hole `local_override` each map a clause index to that clause's literals in the certificate's own order.
- **Validity.** Each override must have exactly the literal set of its named line (repeats allowed), so it still names that source clause. The expansion uses the override's list.
- **Speed path.** Holes with overrides use `canon_flat` on their (overridden) lists. The fast slice path stays for holes without overrides.

**Producer** (`experiments/claude_am8_line_override.py`):

1. Index source lines by literal set (the first line for each set).
2. A clause whose set is no source line makes the certificate inexpressible.
3. A clause whose literal order differs from its line gets an override.

Across the corpus: 836 certificates need overrides, with 11,677,059 overridden clauses in total. Most corpus certificates list local clauses in sorted or otherwise reordered form.

## Results

Results are in `experiments/results/am8-line-override/` (`run.json`, `corpus.jsonl`, `retime.json`).

| | count |
|---|---|
| corpus certificates | 1,397 |
| expressible (converted) | **1,380** (AK8: 544) |
| verdict equal to v5 | **1,380 / 1,380** |
| converted with overrides | 836 |
| not expressible: source layout | 11 |
| not expressible: local clause not a source clause | 6 |

**Cost** (CLI, best of 3, user + system CPU of the child):

| certificate | v5 | 4L | ratio | run |
|---|---|---|---|---|
| o5_64 | 2.50 s | 1.13 s | 2.22× | panel |
| W6 02870 | 1.57 s | 1.12 s | 1.40× | panel (v5 fast sample) |
| o5_64 | 3.41 / 3.10 s | 1.49 / 1.43 s | 2.29× / 2.17× | re-time ×2 |
| W6 02870 | 2.07 / 1.98 s | 0.93 / 0.93 s | 2.23× / 2.13× | re-time ×2 |

The large certificates need no overrides: their clauses match the source lines verbatim. So the fast path is unchanged for them.

## Conclusion

AM8 is **confirmed**. Literal-order overrides make 1,380 of 1,397 corpus certificates expressible in the line-referenced format, all with v5's verdict, while the large certificates keep their 2.1–2.3× speed-up over v5.

The 17 that remain cannot be expressed by line references at all: 11 sources fail the layout, and 6 certificates name a clause the source does not contain.
