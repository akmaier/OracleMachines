# AF10: AE9's condition admits an all-r proof for the variant F2u (both chains forward; the x chain carries two units). For every r ≥ 2 and every row set R, every automorphism fixes every boundary variable. For F2ur (the reversed x chain) the unit step is proved for r ≥ 3, but the propagation step is not; F2ur is checked exhaustively up to r = 5 with no counterexample. No failing r or row set exists up to r = 5 in either variant

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF10.

## Setting (AE9)

**Rows.** Row j has a_j, x_j, y_j. R is a set of binary clauses over two distinct roles of {a, x, y}, with signs, using all three roles; the same R is placed in every row.

**Interface.** The a chain is (a_0), (¬a_j ∨ a_{j+1}). The x chain differs by variant:

| variant | x chain |
|---|---|
| F2u | (x_0), (x_1), (¬x_j ∨ x_{j+1}) |
| F2ur | (x_{r−1}), (x_{r−2}), (¬x_{j+1} ∨ x_j) |

**Claim.** Every signed automorphism σ satisfies σ(a_j) = +a_j and σ(x_j) = +x_j for all j. Equivalently, no row set gives an ambiguous projection.

## Facts used

* **(F1)** R has no unit clauses, and its clauses lie inside one row. The only clauses joining two rows are the chain clauses, one per consecutive pair on each chain.
* **(F2)** R's primal graph on {a, x, y} is connected. Two distinct edges on three vertices share a vertex, and one edge cannot use all three roles. So every row is connected in the primal graph G.
* **(F3)** σ maps unit clauses to unit clauses and preserves G with its clause labels: the clauses on {u, v} map to the clauses on {σu, σv}.

## Proof for F2u, all r ≥ 2

### Step 1 (units): σ fixes a_0 and x_0 with sign +

The unit literals are +a_0, +x_0 and +x_1, so σ permutes the variable set U = {a_0, x_0, x_1}, preserving positive sign. Count the clauses on each pair of U:

| pair | clauses | why |
|---|---|---|
| {x_0, x_1} | exactly one, (¬x_0 ∨ x_1) | F1 |
| {a_0, x_1} | none | different rows, no chain joins them |
| {a_0, x_0} | m ∈ {0, …, 4} | R's a–x clauses |

σ preserves these counts.

* **m = 0.** a_0 is the only variable of U with no clause to the others, so σ(a_0) = +a_0. Swapping x_0 and x_1 would send (¬x_0 ∨ x_1) to (¬x_1 ∨ x_0), which is not a clause. So σ fixes x_0 and x_1.
* **m ≥ 2.** The three pair counts 1, m, 0 are distinct, so σ fixes every pair. Hence it fixes x_0, the variable common to the two non-empty pairs, and then a_0 and x_1.
* **m = 1.** U forms a path a_0 – x_0 – x_1, so x_0 is fixed and σ either fixes U or swaps a_0 ↔ x_1. Suppose it swaps, with r ≥ 3.
  * The common neighbours of a_0 and x_1 are exactly {x_0, a_1}. Here a_1 ∈ N(x_1) through R's a–x clause in row 1, and y_0 ∉ N(x_1), y_1 ∉ N(a_0), x_2 ∉ N(a_0).
  * σ maps this set to itself and fixes x_0, so σ(a_1) = ±a_1.
  * Now x_2 ∈ N(x_1), so σ(x_2) ∈ N(a_0) \ {x_0, a_1} ⊆ {y_0}.
  * But a_2 ∈ N(x_2) (the a–x clause in row 2), so σ(a_2) ∈ N(y_0) ⊆ {a_0, x_0}.
  * σ(x_1) = a_0 and σ(x_0) = x_0 already, and σ is injective. Contradiction, so for r ≥ 3, σ fixes U.
  * For r = 2, AE9's exhaustive check (F2u, r = 2: 0 of 4,050 ambiguous) excludes the swap.

### Step 2 (propagation along both chains, by induction on j)

**Hypothesis.** σ fixes, with sign +, every a_i and x_i for i ≤ j. Step 1 gives the base case j = 0.

**The cut.** Let Fix = {a_i, x_i : i ≤ j}. In G − Fix:
* every y_i with i ≤ j is isolated, since its neighbours lie in row i (F1) and are in Fix;
* rows j + 1 … r − 1 form one connected component C. Each row is connected (F2), and consecutive rows are joined by the chain edges. C has 3(r − 1 − j) ≥ 3 variables.

σ fixes Fix pointwise, so it permutes the components of G − Fix preserving size. Hence σ(C) = C.

**The step.** The only neighbour of a_j in C is a_{j+1} (F1), so σ(a_{j+1}) = ±a_{j+1}. The only clause on {a_j, a_{j+1}} is (¬a_j ∨ a_{j+1}), and σ(a_j) = +a_j, so σ(a_{j+1}) = +a_{j+1}. The same argument with (¬x_j ∨ x_{j+1}) gives σ(x_{j+1}) = +x_{j+1}.

By induction, σ fixes every boundary variable for every r ≥ 2 and every R. ∎

**Scope.** The proof uses only F1, F2, the unit pattern, and, in the m = 1 case, that R's a–x clause recurs in every row. Binary width matters only through F2.

## F2ur: what is proved and what is not

* **Unit step, proved for r ≥ 3.** The unit variables are a_0, x_{r−1} and x_{r−2}. a_0 shares no clause with either, because they lie in rows r − 1 and r − 2 ≥ 1. So a_0 is fixed as the only isolated variable of U. Swapping x_{r−1} and x_{r−2} would reverse the one clause between them, so the x units are fixed too. At r = 2, AE9 covers the case exhaustively.
* **Propagation, not proved.** Step 2's cut needs a full prefix of rows fixed. In F2ur the fixed variables sit at opposite ends (a_0 at the bottom, x_{r−1} and x_{r−2} at the top). Removing a fixed a_j leaves G connected through the x chain, and removing a fixed x_k leaves it connected through the a chain. Ruling out σ(x_{k−1}) ∈ {a_k, y_k} directly splits into many cases on R's sign patterns, which I did not complete. A proof would show that σ preserves the row partition; the chain argument from both fixed ends then finishes it.

## Check (`experiments/claude_af10_chain_proof_check.py`)

Every signed automorphism (AC8.isomorphisms) of all 4,050 row sets:

| variant | r = 2, 3 (AE9) | r = 4 | r = 5 | capped | max \|Aut\| |
|---|---|---|---|---|---|
| F2u | 0 ambiguous | **0** moving a boundary variable | **0** | 0 | 16 / 32 = 2^r |
| F2ur | 0 ambiguous | **0** | **0** | 0 | 16 / 32 = 2^r |

The largest groups have 2^r elements, consistent with only the per-row y_j moves (for example y_j ↦ ¬y_j when R treats both y signs alike) and nothing on the chains.

**Results files:** `run.jsonl` `c9ad73d1…`, `run.json` `07e28a5a…`.

## Files

* Check: `experiments/claude_af10_chain_proof_check.py`
* Results: `experiments/results/af10-chain-proof/run.jsonl`, `run.json`
