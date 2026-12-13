# X142: prefix-tree interval lemmas give polynomial RUP refutations of UNSAT adder chains (24 / 24 accepted; 82,081 lines at s = 16, t = 64 vs 5.5 × 10¹¹ for Y11's chain); closes AA16's certificate gap for this family

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X142.

## Construction (`experiments/claude_x142_interval_lemmas.py`; AA5's `adder_build` and verifier v1's `check_rup` unchanged)

* **Family.** AA5's ripple-adder encoding of Y11's chain: x₀ = 0, x_j = x_{j−1} + 1 + c_j (mod 2^s), 7s clauses per layer, end clauses ¬[x_t = r] for r ∈ R. While 2t < 2^s nothing wraps, the reachable set at level j is [j, 2j], and R = [t, 2t] makes the chain UNSAT.
* **Why it needed this.** AA16: Y11's value-by-value lemma chain has Θ(t·4^s) lines, exponential in the input N = Θ(t·s).
* **Lemmas.** A prefix Q fixes the top k bits of x_j, and ¬Q(x_j) is the clause negating them.
  * The **level lemma** L_j is the set of ¬P(x_j) for the maximal prefixes P lying entirely outside [j, 2j]: at most 2s clauses, the lexicographic bounds j ≤ x_j ≤ 2j in prefix form (X117's idea).
  * Each ¬P(x_j) is derived by a post-order walk over x_{j−1}'s prefix tree, restricted to [j − 1, 2j − 2]:
    * **leaf** ¬[x_{j−1} = v] ∨ ¬P(x_j) is RUP: with the input fixed to v and the output prefix fixed, unit propagation through the XOR / AND / OR gate clauses recovers the carries and c, and both v + 1 and v + 2 contradict P;
    * **inner node** ¬Q(x_{j−1}) ∨ ¬P(x_j) is RUP from its two children, where an out-of-range child is a clause of L_{j−1};
    * **root** ¬P(x_j).
* **Final step:** the same walk over x_t's tree restricted to [t, 2t], with the end clauses as leaves; its root is the empty clause.
* **Size:** ≤ 2s targets per level × O(j + s) tree nodes, i.e. O(s·t·(t + s)) lines of width ≤ 2s. That is polynomial in N.
* **Run:**
  * **command:** `python3 -m experiments.claude_x142_interval_lemmas`;
  * **base:** `c95c1fc6`;
  * s = 4, 6, 8, 10, 12, 16 and t = 4–64 with 2t < 2^s: 24 inputs.
* **Results file:** `run.json` sha256 `99cb43e8…`.

## Result: 24 / 24 certificates accepted by `check_rup` on the input

| s | t | clauses | input bytes | certificate lines | check CPU | Y11 chain lines (formula t·2^s·(2^{s+1} − 1)) |
|---|---|---|---|---|---|---|
| 10 | 64 | 4,363 | 66,109 | 47,509 | 1.70 s | 1.3 × 10⁸ |
| 12 | 64 | 5,261 | 81,735 | 58,521 | 2.07 s | 2.1 × 10⁹ |
| 16 | 8 | 897 | 12,222 | 3,121 | 0.07 s | 6.9 × 10¹⁰ |
| 16 | 32 | 3,537 | 51,725 | 24,673 | 0.78 s | 2.7 × 10¹¹ |
| 16 | 64 | 7,057 | 113,816 | **82,081** | **3.18 s** | **5.5 × 10¹¹** |

* **Fitted log–log slopes against input bytes (t ≥ 8):** lines 1.48, check CPU 1.69. The certificate grows polynomially, roughly as N^1.5, where Y11's chain grows as 4^s.
* **Build CPU** ≤ 0.22 s.

## Controls

| control | outcome | meaning |
|---|---|---|
| same certificate on the SAT sibling (R without 2t) | **rejected 24 / 24** | the certificate does not prove a false claim; the sibling's model exists (AA5.direct, 24 / 24 SAT) |
| final (empty) line removed | **rejected 24 / 24** ("no empty clause") | |
| one random line removed | accepted 24 / 24 | the leaves are redundant: unit propagation through the gates re-derives them inside their parent's check |
| one literal flipped in a random line | rejected 2 / 24, accepted 22 / 24 | the flipped clause is still implied by RUP from the earlier lines, so accepting it is sound |

Only clauses that are RUP-implied are ever accepted. Soundness is shown by the SAT-sibling rejection, not by sensitivity to editing redundant lines.

## Consequence

* **AA16's gap closes for this family.** With R = [t, 2t] and 2t < 2^s, the adder chain now has a decision (AA5) and a certificate (here), both polynomial in input bytes. The certificate is a plain RUP proof over the original variables.
* **This does not contradict AA16's general obstruction** (resolution lower bounds for PHP and Tseitin). Interval arithmetic on a chain of adders has short resolution proofs. PHP and Tseitin have none.
* **Open:**
  * wrap-around (2t ≥ 2^s), where the reachable set becomes a union of intervals: the same construction works per interval, with O(#intervals) lemmas per level;
  * adding this lemma emitter to the union for recognised adder chains (recognition is AA5's layering, which assumes the natural numbering).

## Files

* Code: `experiments/claude_x142_interval_lemmas.py`
* Results: `experiments/results/x142-interval-lemmas/run.json`
