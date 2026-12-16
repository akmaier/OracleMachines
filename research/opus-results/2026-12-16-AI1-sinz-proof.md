# AI1 (proved for the generator's own numbering): Sinz's sequential-counter hole has a structured capacity proof against v4's sequential counter of exactly P·k + P + 1 RUP lines, for every P > k ≥ 1, with no search. It was checked on 459 holes (k = 1–6, P to 400): all valid, line count exact. On whole Sinz-encoded wphp sources up to k = 5, n = 64 (225,665 clauses), one such proof plus 63 signed references is accepted by v4 in ≤ 1.45 s, with the proof built in ≤ 0.1 s. Running this on W6's own sinz source (02582, a frozen-run timeout) additionally needs the register map recovered from its bytes, which was not done here

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AI1.

## Statement and proof (`experiments/claude_ai1_sinz_proof.py`)

**Sinz hole** over x₀ … x_{P−1} with capacity k. Registers s(i, j) mean "at least j of x₀ … x_i", for j = 1 … k. Clauses:
* (¬x_i ∨ s(i, 1));
* for i ≥ 1: (¬s(i−1, j) ∨ s(i, j)), and for j ≥ 2, (¬x_i ∨ ¬s(i−1, j−1) ∨ s(i, j));
* for i ≥ 1: (¬x_i ∨ ¬s(i−1, k)).

**v4's `at_least(lits, k+1)`** on fresh t[i][j], read as "t[i][j] ⇒ at least j + 1 of x₀ … x_i":
* (t[P−1][k]);
* (¬t[0][0] ∨ x₀), and (¬t[0][j]) for j ≥ 1;
* for i ≥ 1: (¬t[i][0] ∨ t[i−1][0] ∨ x_i), (¬t[i][j] ∨ t[i−1][j] ∨ x_i) and (¬t[i][j] ∨ t[i−1][j] ∨ t[i−1][j−1]).

**Proof.** For i = 0 … P−1, emit L(i, 1) … L(i, k) and then M(i); finally emit the empty clause.
* L(i, j) = (¬t[i][j−1] ∨ s(i, j)): if the counter says at least j, Sinz's register says at least j.
* M(i) = (¬t[i][k]): never at least k + 1.

**Each line is RUP.**

*L(i, j), i ≥ 1.* Assume t[i][j−1] and ¬s(i, j).
1. (¬s(i−1, j) ∨ s(i, j)) gives ¬s(i−1, j).
2. L(i−1, j) gives ¬t[i−1][j−1].
3. The counter's two clauses give x_i and, for j ≥ 2, t[i−1][j−2].
4. L(i−1, j−1) gives s(i−1, j−1).
5. (¬x_i ∨ ¬s(i−1, j−1) ∨ s(i, j)) is falsified. For j = 1, (¬x_i ∨ s(i, 1)) is falsified instead.

*L(0, j).* For j = 1: (¬t[0][0] ∨ x₀) and (¬x₀ ∨ s(0, 1)). For j ≥ 2: t[0][j−1] is a false unit.

*M(i).* Assume t[i][k]. M(i−1) gives ¬t[i−1][k], so the counter gives x_i and t[i−1][k−1]. L(i−1, k) gives s(i−1, k), and (¬x_i ∨ ¬s(i−1, k)) is falsified. M(0) is a unit of the counter for k ≥ 1.

*Empty clause.* M(P−1) contradicts the unit t[P−1][k].

**Line count:** P·k + P + 1 = O(P·k). ∎

## Check

**Holes.** k = 1–6 and P from k + 1 to 60, then stride 17 to 400. 459 holes, each checked by `verify_certificate.check_rup` on its local clauses plus v4's counter.

| | result |
|---|---|
| valid | **459 / 459** |
| line count = P k + P + 1 | **459 / 459** |
| largest proof | 2,689 lines, checked in 0.08 s |

**Whole sources.** wphp(k, n) with every hole Sinz-encoded. The certificate is hole 0 with the structured proof plus 63 signed references, verified by **v4**.

| k | n | clauses | v4 | proof built | v4 verify |
|---|---|---|---|---|---|
| 2 | 64 | 41,153 | accepted | 0.017 s | 0.26 s |
| 3 | 64 | 86,273 | accepted | 0.035 s | 0.51 s |
| 4 | 64 | 147,777 | accepted | 0.060 s | 0.87 s |
| 5 | 64 | 225,665 | accepted | 0.094 s | **1.45 s** |

The same holds at n = 8 and 32, all accepted.

**Results files:** `run.jsonl` `39df4f6e…`, `run.json` `734edb84…`.

## Reading

* **This is AH7's slowest family made structural,** like AE1 (totalizer) and AF1 (commander). There is no CDCL search, and the proof is linear in the hole: at k = 5, n = 64 the certificate is built in 0.1 s and checked in 1.45 s. AH7 / AI6 timed out at 60 s on the same shape.
* **What a portfolio route still needs for W6's 02582** (wphp_sinz_5_64, a frozen-run timeout): recovering the order x₀ … x_{P−1} and the registers s(i, j) from the bytes. Here they come from the generator's own numbering, so this step was not needed.

  Recovery is syntactic: s(i, 1) from the binary clause (¬x_i ∨ s); the chain order from the (¬s ∨ s′) binaries; higher registers from the ternaries. Then the route must emit this proof. If W6's generator uses a Sinz variant (for example with s(i, j) only for j ≤ i + 1), the lemmas need the matching skip. That is the next step and is not done here.

## Files

* Code: `experiments/claude_ai1_sinz_proof.py`
* Results: `experiments/results/ai1-sinz-proof/run.jsonl`, `run.json`
