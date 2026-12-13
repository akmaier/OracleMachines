# X144: Z₃ row-operation transcripts certify Tseitin mod 3 after row-equivalent rewriting, recovered blind under renaming and sign flips; 45 / 45 correct, every corrupted transcript rejected, ≤ 0.33 s where CDCL times out from n = 40

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X144 (AA9 beyond q = 2).

## Construction (`experiments/claude_x144_mod3_transcript.py`; a new standalone checker; verifiers unchanged)

* **Instances.** Tseitin mod 3 on a random connected 3-regular graph: x_e ∈ Z₃ per edge, oriented + at the smaller endpoint and − at the larger; vertex v: Σ s_e x_e = c_v (mod 3); the total charge is made nonzero, which gives UNSAT.
  * **verbatim:** the vertex equations;
  * **rowequiv:** a random matching of adjacent pairs (v, u); v's equation is replaced by v + k·u, with k ∈ {1, 2} random. Supports become 4 or 5 edges with coefficients in {1, 2}, and u's equation is kept;
  * **flipped:** rowequiv with one constant changed.
* **Truth:** Z₃ elimination on the generator's equations: 37 UNSAT, 8 SAT.
* **CNF:**
  * each x_e is one-hot over three literals (an at-least-one clause plus three at-most-one pairs);
  * each equation has one clause per violating value combination;
  * variables are renamed and sign-flipped, and clauses shuffled.
* **Recovery with the map withheld:**
  1. Find the one-hot triples: a 3-clause whose three negated pairs are all present.
  2. Label each triple arbitrarily (literal position = value). **Every bijection of Z₃ is affine** (S₃ = AGL(1, 3)), so a linear constraint stays linear under any labelling; only its coefficients and constant change. No global labelling search is needed.
  3. Group the remaining clauses by the triples they touch. A group is an equation iff it is exactly the violating set of some Σ a_i x_i = k, with a_i ∈ {1, 2} and k tried exhaustively (2^d · 3 candidates).
  4. Run Z₃ elimination with multiplier tracking. A combination whose variable part vanishes and whose constant is nonzero is the **transcript**: the cited groups with multipliers in {1, 2}, plus the labellings of the triples used.
* **Checker (standalone):**
  * every cited triple must be one-hot in the source (all four clauses present);
  * every cited group's clauses must be source clauses, and must be exactly the violating combinations of the re-derived equation under the cited labellings;
  * the multiplier-weighted sum must have zero coefficients and a nonzero constant.
* **Soundness:** under the one-hot clauses, each cited group forces its equation, so a weighted sum of 0 = k ≠ 0 means UNSAT.
* **Controls on every UNSAT transcript:** one cited group dropped, one uncited equation added, one multiplier changed (1 ↔ 2), one cited group missing a clause.
* **Comparator:** V89 CDCL with a 10 s slice.
* **Run:**
  * **command:** `python3 -m experiments.claude_x144_mod3_transcript`;
  * **base:** `9966856f`;
  * n = 10, 20, 40, 70, 100, three seeds each.
* **Results file:** `run.json` sha256 `3bbe70a3…`.

## Result: 45 / 45 answers correct

| kind | inputs | UNSAT / SAT | transcripts accepted | equations cited | recovery CPU | check CPU | CDCL (10 s) on UNSAT |
|---|---|---|---|---|---|---|---|
| verbatim | 15 | 15 / 0 | 15 / 15 | n | 3–36 ms | 3–28 ms | UNSAT for n ≤ 20; timeout for n ≥ 40 |
| rowequiv | 15 | 15 / 0 | 15 / 15 | ≈ 0.6–0.8 n | 19–303 ms | 17–293 ms | one timeout at n = 20; timeout for n ≥ 40 |
| flipped | 15 | 7 / 8 | 7 / 7 | ≈ 0.75 n | 21–326 ms | 23–317 ms | timeout for n ≥ 40 |

* **SAT flipped instances** are reported consistent by elimination, and CDCL finds a model in ≤ 20 ms.
* **Corrupted transcripts:** drop one 37 / 37, add one 22 / 22 (not applicable on verbatim, where every equation is cited), change a multiplier 37 / 37, group missing a clause 37 / 37. **All rejected.**
* **CDCL timed out on 23 of the 37 UNSAT inputs.** The algebraic route certifies each in ≤ 0.33 s, with inputs up to 6,648 clauses.
* **Rewritten rows have up to 5 one-hot edges,** so 3⁵ − 3⁴ = 162 clauses per group. Recognition tries 2⁵ · 3 = 96 candidates per group, which dominates recovery and checking (about 10× AA9's mod-2 cost per row).

## Consequence

* **AA9's certificate extends to q = 3** with one-hot value encodings, signed renaming and row-equivalent rewriting, at a cost of O(groups · 2^d · 3 · 3^d). The affine-relabelling fact makes blind recovery a local problem per group.
* **Not covered:**
  * q = 5 (one-hot over 5 literals, where not every bijection of Z₅ is affine, so a global labelling search would be needed);
  * compact encodings (two-bit values with a forbidden pattern);
  * equations hidden among unrelated clauses on the same triples.

## Files

* Code: `experiments/claude_x144_mod3_transcript.py`
* Results: `experiments/results/x144-mod3-transcript/run.json`
