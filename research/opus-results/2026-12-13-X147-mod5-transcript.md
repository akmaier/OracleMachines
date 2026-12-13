# X147: Z₅ row-operation transcripts with a global labelling search: every edge labelled and every equation recovered blind on 45 / 45 instances (q = 5 and a q = 3 cross-check), 41 UNSAT transcripts accepted, all corruptions rejected, ≤ 0.56 s

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X147.

## What is new over X144 (`experiments/claude_x147_mod5_transcript.py`; one module for any prime q)

* **The obstacle.** X144 used the fact that every bijection of Z₃ is affine. For Z₅ only 20 of the 120 bijections literal → value are affine. A vertex constraint is linear under a labelling only if each edge's labelling is in the right affine class, so the labelling must be found, not chosen.
* **Global labelling:**
  * **Seed:** take a 3-edge group with nothing labelled. Label its first edge by one of the 6 coset representatives of AGL(1, 5) in S₅, and its second edge by each of the 120 bijections. Accept when the third edge's literal is a bijective function of v₁ + a·v₂ for some a ∈ {1, …, 4}, which also labels the third edge.
  * **Propagate:**
    * a group with one unlabelled edge labels it by the same test (a₁ = 1, the other coefficients tried, at most 4^(d−2) candidates);
    * a group with two unlabelled edges and some labelled ones brute-forces one edge over all bijections and derives the other.
  * **Why it pins the class:** with one edge's labelling affinely correct, a wrong (non-affine) labelling of a second edge makes the group non-linear. So each accepted labelling is correct up to an affine map, and affine maps only change coefficients and constants.
* **Equations:** each fully labelled group's allowed tuples must be exactly one hyperplane a·x = c, with the normal vector found from the differences by elimination mod q and checked against all q^d tuples.
* **Transcript** (elimination mod q with multiplier tracking): the cited groups with their coefficients, constants and multipliers ∈ {1, …, q − 1}, plus the labellings of the one-hot sets used.
* **Checker (standalone):**
  * every cited set must be one-hot in the source;
  * every cited group's clauses must be source clauses, and exactly the violating tuples of its claimed equation under the cited labellings;
  * the weighted sum must have zero coefficients and a nonzero constant.
* **Instances:** Tseitin mod q on random connected 3-regular graphs, one-hot values, renamed and sign-flipped, shuffled.
  * Kinds: verbatim; rowequiv (v ← v + k·u, k ∈ {1, …, q − 1}, supports of 4–5 edges); flipped.
  * Sizes: q = 5 at n = 10, 20, 40 and q = 3 at n = 10, 20, three seeds each.
* **Controls:** one cited group dropped; one multiplier changed; one labelling with two literals swapped (non-affine for q = 5); one cited group missing a clause.
* **Comparator:** V89 CDCL, 10 s slice.
* **Run:**
  * **command:** `python3 -m experiments.claude_x147_mod5_transcript`;
  * **base:** `439ec5d5`.
* **Results file:** `run.json` sha256 `7fdace1a…`.

## Result: 45 / 45 answers correct

| | q = 3 | q = 5 |
|---|---|---|
| inputs | 18 | 27 |
| edges labelled / equations recovered | all / all | all / all |
| UNSAT transcripts accepted | 16 / 16 | 25 / 25 |
| SAT reported consistent | 2 (correct) | 2 (correct) |
| largest input | 1,488 clauses | 43,860 clauses |
| max recovery CPU | 0.013 s | 0.56 s |
| max check CPU | 0.006 s | 0.31 s |

* **Corrupted transcripts:** drop one 41 / 41, multiplier changed 41 / 41, swapped labels 41 / 41, group missing a clause 41 / 41. **All rejected.**
* **CDCL timed out on 14 of the 41 UNSAT inputs** (all q = 5 inputs at n ≥ 20 except two verbatim at n = 20). The transcript route certifies each in ≤ 0.9 s, recovery plus check.
* **Rewritten rows with 5 edges have 5⁵ − 5⁴ = 2,500 clauses each,** which dominates input size. Labelling and fitting are linear in it.

## Consequence

* **AA9's algebraic certificate now covers Tseitin mod 2, 3 and 5 blindly,** under renaming, sign flips, one-hot value encodings and row-equivalent rewriting.
* **The only additional step for non-affine symmetric groups is the global labelling search.** It is cheap because each group's linearity test pins every edge to its affine class.
* **Not covered:**
  * compact (binary) value encodings, where a "one-hot set" no longer exists syntactically;
  * composite moduli, where Z_q is not a field.

## Files

* Code: `experiments/claude_x147_mod5_transcript.py`
* Results: `experiments/results/x147-mod5-transcript/run.json`
