# W70: smaller commander certificates

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W70.

* **Code:** [`experiments/claude_w70_commander_small.py`](../../experiments/claude_w70_commander_small.py)
* **Command:** `python3 -m experiments.claude_w70_commander_small`
* **Output:** [`run.json`](../../experiments/results/w70-commander-small/run.json).
  The certificates regenerate deterministically and are not committed.

## How the pattern was found

W63's proof was correct, but 554 of its 555 lines (k = 2, n = 8) were
individually redundant.

* **Greedy deletion (backward order):**
  * k = 2, n = 8: 555 → **39** lines;
  * k = 3, n = 8: 1,861 → **122** lines;
  * k = 2, n = 16: 1,095 → **83** lines.
* **What survived:** none of the N lemmas and none of the full leaf layer.
  What remained are short tree nodes forming a **decision list per group
  and level**.
* The generator below writes that pattern for all k and n.

## Lemma pattern

The notation is W63's. For group h, with literals g_0 … g_{r−1} and last
position e, take each level l = 0 … k with head = (¬t[e][l] ∨ R_h[l]):

* **Lines:** D(σ) = head ∨ ¬σ for every assignment σ of a prefix
  g_0 … g_{d−1}, with 1 ≤ d ≤ r − 1, that:
  * ends on a **true** literal;
  * has **at most l** true literals.
* **Order:** deeper prefixes first, then the root D() = L(h, l).
* **End:** finally, the empty clause.

### Why each line is RUP

Assume t[e][l], ¬R_h[l] and σ, and let j = #true(σ).

1. **Backward from ¬R_h[l].**
   * ¬R_h[l] gives ¬R_{h−1}[l] and ¬c_{l+1}.
   * σ's j true literals force c_1 … c_j through the subset clauses.
   * The chain clauses then give ¬R_{h−1}[a] for every a ∈ [l − j, l].
   * L(h−1, a) then gives ¬t[s−1][a].
2. **The rest of the group's prefix.**
   * **j = l:** any other true x in G would complete an (l+1)-subset with
     c_{l+1} false, so every literal of G outside σ is false.
   * **j < l:** the deeper lines D(σ, false …, true) are present and make
     g_d … g_{r−2} false.
3. **Forward through the counter.**
   * A false x_p keeps ¬t[p][a].
   * A true x_p moves the bound up by one level.
   * After the prefix, ¬t[e−1][l] holds, and the first counter clause of
     t[e][l] forces x_e.
4. **Closing.**
   * **j = l:** forcing x_e contradicts step 2.
   * **j < l:** x_e true forces c_{j+1}, hence ¬R_{h−1}[l−j−1] and
     ¬t[s−1][l−j−1]. Propagating forward gives ¬t[e−1][l−1], and the second
     counter clause fails.
5. **Group 0:** the counter's base clauses take the place of L(h−1, ·).

### All levels are needed

* D at level l uses L(h−1, a) for a up to l.
* The end needs L(last, k), t[m−1][k] and (¬R_last[k]).
* **Without level k the proof is rejected.** This was checked on k = 2–4
  and n = 8–32: the "levels < k" variants fail.

### Size

Per group and level, the line count is

  1 + Σ_{d=1}^{r−1} Σ_{j=1}^{min(l, d)} C(d−1, j−1)

**This is linear in m for fixed k.** It equals the measured count on all
15 instances.

## Results

All 15 certificates are checked by the standalone verifier
(`verifier/verify_certificate.py`, unchanged).

| k | n | **W70 lines** | W63 lines | W46 lines (CDCL gadgets) | W70 / W63 verify CPU | W70 / W63 MB |
|---|---|---|---|---|---|---|
| 2 | 8 | **52** | 555 | 47 | 0.006 / 0.016 s | 0.02 / 0.03 |
| 2 | 64 | **388** | 4,335 | 383 | 0.32 / 0.42 s | 1.1 / 1.3 |
| 2 | 128 | **772** | 8,655 | — | 1.4 / 1.5 s | 4.7 / 5.0 |
| 3 | 32 | **616** | 7,116 | 600 | 0.27 / 0.41 s | 0.66 / 0.94 |
| 3 | 128 | **2,465** | 28,645 | — | 3.9 / 4.5 s | 12.2 / 13.5 |
| 4 | 32 | **1,697** | 19,974 | — | 0.75 / 1.4 s | 1.6 / 2.5 |
| 4 | 128 | **6,817** | 80,454 | — | 10.5 / 13.0 s | 28.6 / 32.9 |

`run.json` has n = 16 and 64 as well.

* **About 11 times fewer lines than W63** at every size.
* **Within about 10 % of W46's searched gadget proofs** (616 against 600),
  with no solver call.
* **Verification is 1.2–3.6 times faster.**
* **Bytes shrink much less** (28.6 against 32.9 MB). Certificate size is
  dominated by the local clauses that every hole lists, not by the proof.
  A smaller certificate would need a verifier format in which a referencing
  hole gives a renaming instead of its clauses. The verifier is hashed by
  frozen manifests, so that is not done here.
* **Still not minimal.**
  * 13 of 52 lines (k = 2, n = 8) and 29 of 161 (k = 3, n = 8) are
    individually redundant.
  * Greedy deletion reached 39 and 122 lines, an order-dependent result.
