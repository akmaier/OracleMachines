# W71: capacity step from UP-k-exclusivity (negative)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W71.

* **Code:** [`experiments/claude_w71_explicit_capacity.py`](../../experiments/claude_w71_explicit_capacity.py)
* **Command:** `python3 -m experiments.claude_w71_explicit_capacity`
* **Output:** [`run.json`](../../experiments/results/w71-explicit-capacity/run.json)

## Idea and profile

**Where V81's time goes.** V81.route on `wphp_sinz_5_32` spent 5.3 of
9.1 s in V68.direct_proof's lemma-by-lemma RUP search.

**The alternative.** Keep V81's greedy capacity m. Replace the search by
W69's explicit proof whenever the hole class is UP-m-exclusive. The
explicit proof is used only within two limits:

* at most 5,000 subsets in the exclusivity check;
* at most 20,000 predicted proof lines.

**Arms,** interleaved in one process:

* `v81`;
* `w71`;
* `w71k1`: the explicit proof only when m = 1, where the exclusivity
  check is linear.

## Results

0 wrong.

| set | n | v81 | **w71** | w71k1 | CPU v81 / w71 / w71k1 |
|---|---|---|---|---|---|
| W36 | 24 | 22 | 14 | 21 | 44 / 134 / 48 s |
| W12 (originals + shuffles) | 825 | 607 | **435** | 605 | 3,363 / 4,931 / 3,408 s |
| W27 held-out | 234 | 132 | 111 | 132 | 1,316 / 1,593 / 1,323 s |
| W66 PHP (at-most-one) | 20 | 20 | 20 | 20 | 5.0 / 7.6 / 7.6 s |
| W68 PHP (held-out / boundary) | 45 | 43 | 43 | 43 | 37 / 56 / 56 s |

### The explicit proof is never faster

* **Rows where it was used** (`explicit_rows`):

  | set | rows | CPU w71 / v81 | ratio |
  |---|---|---|---|
  | W12 | 294 | 1,646 / 329 s | 5.0× |
  | W27 | 49 | 238 / 40 s | 6.0× |
  | W36 | 12 | 64 / 2.6 s | 25× |
  | W66 | 20 | 7.6 / 5.0 s | 1.5× |
  | W68 | 35 | 30 / 10 s | 3.0× |

* **w71 loses 175 W12 decisions and 22 on W27.**
  * Checking UP-m-exclusivity runs C(|vs|, m) unit propagations in Python.
  * The O(m^k) proof must then be checked in-run.
  * Together these cost more than V68's search, which stops as soon as
    its lemmas suffice.
* **w71k1 is level in decisions:** 605 against 607 on W12, 132 against
  132 on W27. It is slower where it applies.

## Conclusion

* **Do not replace the capacity search by explicit proofs inside the
  route.** The search is the cheaper way to *find* a refutation.
* Explicit proofs are worth having as **certificates**: they are short to
  check, need no solver and verify on the bytes (W63–W99). They are not a
  faster way to *decide*.
