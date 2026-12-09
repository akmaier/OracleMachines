# W32: certificate size of a growing family

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W32.

* **Code:** [`experiments/claude_w32_certificate_growth.py`](../../experiments/claude_w32_certificate_growth.py).
* **Output:** [`run.json`](../../experiments/results/w32-certificate-growth/run.json).
* **Replay:** `python3 -m experiments.claude_w32_certificate_growth`. The
  certificates (about 150 MB) are regenerated and not committed.

## Family

Weak PHP UNSAT, with kn + 1 pigeons and n holes of capacity k:

* at-most-k by Sinz, totalizer, bubble or commander;
* k = 2, 3 and n = 8, 16, 32, 64, 128;
* original and one clause shuffle.

That is up to 588,033 clauses. For each input:

* V74's capacity certificate is found with W13's canonical classes, under a
  60 s cap;
* it is written as `capacity_hall` and checked by
  `verifier/verify_certificate.py`;
* V89's CDCL is run for comparison, also under a 60 s cap.

## Results

**80 / 80 certificates emitted and verified,** every size, encoding and
presentation. The shuffled certificates are **identical** in size to the
originals, which is W13's canonical classes at work.

Fitted exponents in n (least squares over n = 8 … 128):

| encoding, k | bytes ∝ n^a | proof lines ∝ n^b | standalone verify CPU ∝ n^c |
|---|---|---|---|
| Sinz 2 / 3 | 2.06 / 2.07 | 0.99 / 0.99 | 1.99 / 2.02 |
| totalizer 2 / 3 | 2.07 / 2.09 | 0.98 / 0.98 | 2.04 / 2.04 |
| bubble 2 / 3 | 2.08 / 2.07 | 1.00 / 0.99 | 1.99 / 2.10 |
| commander 2 / 3 | 2.07 / 2.08 | 1.08 / 1.14 | 1.95 / 1.99 |

The largest case, at n = 128, is listed below. The input has Θ(kn²)
clauses.

| encoding, k = 3, n = 128 | clauses | certificate | find | verify |
|---|---|---|---|---|
| Sinz | 344,065 | 7.8 MB | 12.9 s | 2.7 s |
| totalizer | 343,681 | 8.2 MB | 21.6 s | 3.3 s |
| bubble | 588,033 | 13.4 MB | 38.9 s | 5.2 s |
| commander | 432,897 | 13.0 MB | 17.8 s | 5.5 s |

**CDCL found no proof within 60 s at any size, n = 8 included.** That is the
known exponential behaviour of resolution on PHP-type formulas.

## Findings

**Each certificate has exactly one hole with a proof.** All other holes cite
it by `ref`, so the proof part is a single at-most-k refutation over
kn + 1 literals. Its length is linear in n: exponent ≈ 1.0, or 1.1 for
commander.

**Certificate bytes and verification CPU grow as about n², which is linear
in the input size.** The bulk is each `ref` hole's own local clause list,
which the verifier needs to recompute the canonical form.

**This is a growing family with polynomial-size, standalone-checkable
certificates in every tested encoding and presentation.** CDCL, by
contrast, does not finish even the smallest member.

## Caveat

These are measured fits over n = 8 … 128 and V74's actual output, not a
proof. The argument for the general case would run as follows:

* every hole component of these encodings is the same encoder on m = kn + 1
  literals;
* one at-most-k counter refutation of size O(m) serves all n holes by
  `ref`;
* the Hall-type counting step adds O(n · m) for the pigeons.

That is consistent with the fits, but it has not been written as a proof
here.
