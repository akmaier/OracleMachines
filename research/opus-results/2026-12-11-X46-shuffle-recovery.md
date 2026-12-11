# X46: recovering signed renamings under clause shuffles

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X46 (measured alternative, after X36 / X42).

## Method (from the shuffled renamed clauses only)

1. **Recognize.** Find the pigeons and holes, so k = (m − 1)/n. For each family (V72 order, V62 Sinz, V72 adder), regenerate the original. A family matches iff the multiset of sign-free clause keys (sorted absolute variables) is equal.
2. **Recover the flip set.**
   * **Unique keys.** Where a key occurs exactly once in the original, the input clause's signs against the original's give the flip of each of its variables, and these must be consistent.
   * **v2: multi-clause groups.** In the adder, an XOR gate's 8 clauses are invariant under flipping any even subset of its 4 variables, and a majority gate's clause pair is invariant under flipping all 3. So 30–37 % of the variables lie in no unique-key clause.
     * Each multi-clause key group then allows a set of flip patterns over its variables.
     * Propagation fixes every variable whose value is forced in some group.
     * Free choices are allowed only when propagation stalls, since any flip set that passes step 3 is valid for transport. There is no backtracking; a dead end declines.
3. **Confirm.** Flipping the recovered set must map the input exactly onto the original's clause multiset.
4. **Transport.** Take the family's explicit certificate (X31 order, W42 Sinz, W112 adder) and un-flip it (W98). Check it with the standalone verifier on the shuffled renamed bytes. This is valid because capacity_hall checks clause membership, not clause order.

* **Inputs.** V88 renamings (key `x46`) of order, Sinz and adder PHP at k = 2, 3, 4 and n = 16, 32, 64, each with its clause order shuffled (seed 46046). That is 27 instances.
* **Command:** `python3 -m experiments.claude_x46_shuffle_recovery`

## Result

| family | instances | recognized | recovered by unique keys alone | recovered with group propagation (free choices) | verified on shuffled renamed bytes | within 10 s (recovery + verify) |
|---|---|---|---|---|---|---|
| order | 9 | 9 | 9 | — | **9** | 8 (order_4_64: 11.8 s) |
| Sinz | 9 | 9 | 9 | — | **9** | 9 |
| adder | 9 | 9 | 0 (30–37 % of variables undetermined) | **9 (0 free choices)** | **9** | 5 (adder 2_64: 11.8 s, 3_64: 23.1 s, 4_32: 12.6 s, 4_64: 51.5 s) |
| **total** | 27 | 27 | 18 | 9 | **27** | **22** |

## Findings

* **Clause shuffles no longer block transport. 27 / 27 certified on the shuffled renamed bytes**, where X36 / X42 refused every shuffle.
* **The gate symmetries in the adder are resolved by their neighbours.** Each XOR / majority variable also appears in clauses of adjacent gates, so propagation fixed every variable with no free choice. The flip set is unique even though no single adder clause determines it.
* **The cost is the instance size, not the search.**
  * Recovery is linear in the clauses: at most 18.8 s, at 340k clauses.
  * The verifier's cost grows because un-flipped holes cannot share proofs (X36): adder 4_64 needs 32.8 s to verify.
  * X43's signed proof sharing would remove that factor.

## Files

* Code: `experiments/claude_x46_shuffle_recovery.py`
* Result: `experiments/results/x46-shuffle-recovery/run.json`
