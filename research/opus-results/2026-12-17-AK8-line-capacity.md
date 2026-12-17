# AK8 — line-referenced capacity certificates halve v5's CPU (2.2× on o5_64, 2.1× on W6 02870); verdicts equal on every convertible certificate

Task (todo.md AK8): an AJ9 follow-up. Capacity certificates whose local clauses name their source lines (as AH10 does
for orderings) let a verifier skip indexing the source. That should halve v5's CPU on o5_64 and W6 02870, with verdicts
equal on AJ9's corpus.

**Verdict: confirmed on speed, with a coverage caveat.**

- **Speed.** The new verifier takes 1.66 s against v5's 3.65 s on o5_64 (2.20×), and 1.11 s against 2.35 s on W6 02870 (2.11×). CLI, best of 3, at load 22–25.
- **Verdicts.** They equal v5's on all 544 corpus certificates that can be expressed in the new format, and on 6 / 6 line-field mutations.
- **Coverage caveat.** 853 of AJ9's 1,397 certificates cannot be converted:
  - 842 list local clauses whose literal order (or duplicates) differs from every source line;
  - 11 have a source that fails the one-clause-per-line layout.

## Format and verifier

`verifier/verify_capacity_lines.py` is new; v1–v14 are unchanged.

**`oracle-cert-4L`.** This is oracle-cert-4's `capacity_hall`, with `pigeon_lines` and per-hole `local_lines` (body line numbers) replacing the literal lists.

- **Meaning:** the certificate stands for its expansion, with each line replaced by the clause on it. It is accepted iff v4 accepts that expansion.
- **Layout condition on the source** (otherwise REJECT): header lines start with c / p; the body has only digits, '-', ' ' and newlines; each non-empty line is one clause ending in ' 0' with no other '0' token. A named line is then a source clause, so v4's membership test reduces to "not a tautology".

**Speed path.**

- **One parse.** The whole body is parsed once at C level (`map(int, body.split())`), with clause k on line k when no empty line precedes the end.
- **Canonical forms from one slice.** A hole whose lines are consecutive gets its canonical form (`canon_flat`'s value) straight from one token slice. It does not build 7,000 per-line lists.
- **Tautology tests** are made only on pigeons and carrier holes. A referencing hole must equal a carrier up to signed renaming, which preserves complementary pairs, so the verdict stays v4's.
- **Everything else is v4's logic:** the proof check, references, coverage and capacities. Holes with `subsets` build the source index.

## Panel

All code is in `experiments/claude_ak8_line_capacity.py`, frozen at `28067d315`.

- **Producer:** each pigeon or local clause is looked up as an exact body line, so the expansion reproduces the original lists byte for byte.
- **Equivalence:** v5 in-process on each original certificate against the new verifier in-process on its 4L form.
- **Mutations** of o5_64's 4L certificate. The expected verdict is v5 on the expanded mutant, or REJECT when no expansion exists.
- **Timing:** CLI runs.

Results are in `experiments/results/ak8-line-capacity/` (`run.json`, `corpus.jsonl`).

**Corpus** (AJ9's 1,397):

- 544 converted;
- 544 / 544 verdicts equal (539 accept, 5 reject);
- not converted: 842 "local clause not a line", 11 "layout".

**Mutations on o5_64** (every one gave the same verdict as expected):

| Mutation | New verifier | Expected |
|---|---|---|
| A local line pointing at another clause | REJECT (not RUP) | v5 REJECT |
| A line out of range | REJECT | expansion impossible |
| A bool as a line number | REJECT | expansion impossible |
| A pigeon line swapped with a local line | REJECT | v5 REJECT |
| A carrier's local line dropped | REJECT | v5 REJECT |
| A referencing hole's local line dropped | REJECT (bad reference) | v5 REJECT |

**Cost.**

| certificate | certificate bytes (4 → 4L) | v5 CLI | new CLI | ratio |
|---|---|---|---|---|
| o5_64 | 10.9 MB → 3.8 MB | 3.65 s | 1.66 s | **2.20×** |
| W6 02870 | 7.0 MB → 2.5 MB | 2.35 s | 1.11 s | **2.11×** |

In earlier single runs at load about 19–20 the ratios were 2.24× and 2.05×.

**Where the new verifier's time goes** (o5_64, about 1.4–1.7 s):

| Stage | CPU |
|---|---|
| hash + JSON | 0.12 s |
| layout check | 0.09 s |
| one C-level parse | about 0.35 s |
| canonical forms of 64 holes from slices | about 0.3 s |
| the carrier's RUP proof | about 0.15 s |
| start-up | the rest |

## Conclusion

AK8 is **confirmed for the speed claim**. Naming source lines instead of repeating the clauses lets the verifier skip the source index and per-clause objects. That halves v5's CPU on both large certificates, and shrinks the certificates about 2.8×.

**Equivalence is confirmed wherever the format can express the certificate** (544 / 544 plus 6 mutations). Covering the other 842, whose local clauses are reorderings of source lines, would need a per-clause literal-order field or a set comparison, which costs part of the gain.
