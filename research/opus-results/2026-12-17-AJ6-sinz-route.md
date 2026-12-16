# AJ6 (confirmed): W6 02582 (wphp_sinz_5_64), a frozen-run timeout on which the per-hole CDCL routes (AG9, AH7, AI6) timed out at 60–120 s, is certified within one 10 s CPU clock in 4.09 s. The route recovers the Sinz registers from the bytes and uses AI1's structured proof: one proof of 1,922 lines plus 63 signed references, verified by v4 in-clock (1.64 s) and again by the standalone v4 CLI (1.56 s). Its sibling wphp_sinz_5_32 is certified in 1.24 s

Written by Opus (Claude Opus 5.5) on 2026-12-17 for todo.md task AJ6.

## Route (`experiments/claude_aj6_sinz_route.py`)

In one process under a 10 s CPU clock (RLIMIT before reading).

**1. Structure.** AF6.structure gives 321 pigeons and 64 holes.

**2. Register recovery per hole,** purely syntactic, from the hole's local clauses:

| register | recovered from |
|---|---|
| s(i, 1) | for each hole literal x, the auxiliary y with the binary (¬x ∨ y) |
| order x₀ … x_{P−1} | the s(·, 1) form a chain by binaries (¬s(i−1, 1) ∨ s(i, 1)) |
| the last literal | standard Sinz gives it no registers, only (¬x_{P−1} ∨ ¬s(P−2, k)); it is placed last |
| s(i, j+1), column by column | the positive literal of the ternary (¬x_i ∨ ¬s(i−1, j) ∨ s(i, j+1)) |
| s(0, j+1) | the forced-false unit u with the binary (¬u ∨ s(1, j+1)) |
| k | the number of recovered columns (= 5) |

**3. Proof.** AI1's lemmas L(i, j) = (¬t[i][j−1] ∨ s(i, j)) and M(i) = (¬t[i][k]), then the empty clause. For the register-less last row only M(P−1) is emitted. It is RUP from M(P−2), L(P−2, k) and (¬x_{P−1} ∨ ¬s(P−2, k)).

**4. Certificate.** Holes with equal canon_signed keys get signed references. Here all 64 holes form one class: 1 proof and 63 references. v4 verifies the oracle-cert-4 `capacity_hall` certificate in the same process.

**Results file:** `run.json` `78de4bbd…`.

## Result

| W6 id | source | k | holes | proofs / refs | proof lines | structure | build | v4 in-clock | total | standalone v4 replay |
|---|---|---|---|---|---|---|---|---|---|---|
| 02582 | wphp_sinz_5_64 | 5 | 64 | 1 / 63 | 1,922 | 1.74 s | 0.71 s | 1.64 s | **4.09 s** | verified, 1.56 s |
| 02580 | wphp_sinz_5_32 | 5 | 32 | 1 / 31 | 962 | 0.76 s | 0.13 s | 0.34 s | **1.24 s** | — |

The certificate for 02582 is 4.7 MB (sha `1798322b9684…`). It is rebuilt deterministically by the route, so it is not committed.

## Reading

* **The AI1 proof works on real bytes.** The structured proof (P·k + P + 1 lines) plus register recovery turns the family's hardest member into a 4-second certified decision. No CDCL is involved, and the cost is linear in the source.
* **What remains.** The other encoded wphp families in W6's remainder (order, adder, commander-4, bubble-4) need the analogous structured proofs: AJ1 for order, and similar rows for the others. A portfolio route needs a cheap gate in front of the recovery, so non-Sinz sources decline in O(m): the recovery itself fails fast when there are no (¬x ∨ y) chains.
* **Effect on AH6's table.** W6 02582 moves from "offline only" to "one clock" for this route.

## Files

* Route: `experiments/claude_aj6_sinz_route.py`
* Results: `experiments/results/aj6-sinz-route/run.json`
