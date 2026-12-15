# X242: the ordering route leaves the 10 s clock at n = 150 (renamed) and n = 140 (transformed), and the bound is reading the input: parsing is ≈ 52 % of the steps' sum and indexing ≈ 18 %, while the proof check is ≈ 22 % and detection + certificate ≈ 7 %. The certificate stays tiny and v8 accepts all 36

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X242.

## Setup (`experiments/claude_x242_ordering_bound.py`, base `267fe1ff`)

**Inputs:** V43 orderings n = 100–180 in steps of 10, built as the panels build them (X75-transformed and V88-renamed), 2 seeds each: 36 inputs. Each runs in a fresh process, 2 at a time; n = 180 is 5.8 M clauses.

**The route's steps,** each timed alone with a 60 s cap:
1. parse (X225's fast reader);
2. X222.fast_detect on the clauses of length ≥ 2;
3. X192.cert_for (the oracle-cert-8 ordering certificate);
4. the clause index;
5. verify_certificate_v10.check_ordering.

**Also:** the standalone v8 replay of every certificate.

**Results files:** `run.jsonl` `34adb7ec…`, `run.json` `907e351d…`.

## Result

* **36 / 36 detected, checked in process, and accepted by v8.**
* **Per form and n** (maximum of 2 seeds, CPU s). Parse is the dominant step at every size.

| n | clauses | renamed: parse / detect / cert / index / check = sum | transformed: parse / detect / cert / index / check = sum |
|---|---|---|---|
| 100 | 0.98 M | 1.42 / 0.17 / 0.04 / 0.61 / 0.71 = 2.95 | 1.51 / 0.17 / 0.04 / 0.63 / 0.97 = 3.32 |
| 120 | 1.70 M | 2.66 / 0.29 / 0.07 / 1.06 / 1.24 = 5.32 | 2.96 / 0.29 / 0.06 / 1.11 / 1.64 = 6.05 |
| 130 | 2.16 M | 3.43 / 0.42 / 0.08 / 1.37 / 1.60 = 6.87 | 3.91 / 0.42 / 0.09 / 1.38 / 2.16 = 7.94 |
| 140 | 2.71 M | 4.49 / 0.51 / 0.11 / 1.75 / 1.97 = **8.80** | 5.12 / 0.53 / 0.11 / 1.82 / 2.75 = **10.34** |
| 150 | 3.33 M | 5.64 / 0.53 / 0.13 / 2.09 / 2.41 = **10.80** | 6.57 / 0.55 / 0.14 / 2.22 / 3.48 = 12.95 |
| 160 | 4.05 M | 6.98 / 0.74 / 0.16 / 2.47 / 2.93 = 13.28 | 8.43 / 0.80 / 0.16 / 2.68 / 4.39 = 16.45 |
| 180 | 5.77 M | 11.13 / 1.08 / 0.24 / 3.85 / 4.52 = 20.76 | 13.20 / 1.13 / 0.24 / 3.91 / 6.38 = 24.74 |

* **First n above 9.5 s:**
  * renamed: n = 150, matching the panels (n = 145 renamed at 10.1 s, n = 150 timed out);
  * transformed: n = 140 (the panels' 140_transformed at 9.8 s, 145 / 150 timed out).
* **Scaling:**
  * the clause count grows as about n³ / 2;
  * every step is linear in the clause count (parse ≈ 1.7–2.3 µs per clause);
  * the transformed form's check costs about 30 % more: X75's clause permutation and duplicated literals give a larger index.

## Reading

* **The ordering family is bounded by reading the input, not by proving.** Detection plus certificate take ≈ 7 %, and the certificate is O(n²) literals. Parsing plus indexing a 3–6 M-clause file is ≈ 70 % of the clock.
* **What would move the bound:**
  * a faster reader, e.g. one pass over the bytes with int conversion in bulk, or the clause index built during the parse;
  * a check that streams the file against the certificate instead of indexing every clause.

  Both are worth a few n (the sum grows about 25 % per +10 n). Neither changes the family's n³ growth.
* **This also limits every other route on multi-million-clause inputs:** the parse is shared by all of them.

## Files

* Code: `experiments/claude_x242_ordering_bound.py`
* Results: `experiments/results/x242-ordering-bound/run.jsonl`, `run.json`
