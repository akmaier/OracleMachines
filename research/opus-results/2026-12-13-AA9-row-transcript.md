# AA9: a GF(2) row-operation transcript certifies parity contradictions after row-equivalent rewriting, with the map withheld; corrupted transcripts are rejected; recovery and checking both take milliseconds where CDCL times out

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA9.

## Construction (`experiments/claude_aa9_row_transcript.py`; a new standalone checker; verifiers unchanged)

* **Scope.** W4 / W7 check Tseitin mod-q contradictions whose vertex equations appear verbatim. This run is the **parity (q = 2) analogue**. Mod 3 / 5 would need a one-hot variable encoding and is not covered.
* **Instances:**
  * **verbatim:** Tseitin parity on a random connected 3-regular graph, n = 20–400 vertices, odd total charge (UNSAT);
  * **rowequiv:** a random matching of adjacent vertex pairs (v, u); v's equation is replaced by v ⊕ u (support ≤ 4, the symmetric difference of the incident edges) and u's is kept. That is an invertible row operation: the system is equivalent, but v's clause group no longer appears in the source;
  * **flipped:** rowequiv with one right-hand side flipped.
* **Truth** of every generated system comes from GF(2) elimination on the generator's own equations: 37 UNSAT, 8 SAT. Charge parity is not used, since row operations change the sum of the right-hand sides.
* **CNF.** Each equation is encoded by all 2^{k−1} clauses excluding its violating assignments; variables are renamed, signs flipped and clauses shuffled.
* **Recovery with the map withheld.**
  * Clauses are grouped by variable set. A group is an XOR equation iff it holds exactly 2^{k−1} clauses excluding exactly one parity class.
  * GF(2) elimination over the recovered equations then either finds a set summing to 0 = 1 (the **transcript**: the cited clause groups, coefficient 1 each) or reports consistency.
* **Checker (standalone).** For every cited group:
  * every clause must be a source clause;
  * enumerating its 2^k assignments must show it excludes exactly one parity class, i.e. the checker re-derives the equation itself.

  The cited equations are then summed: the variable part must vanish and the constant must be 1.
* **Corrupted transcripts:** one cited equation dropped; one uncited equation added; one cited group with a clause removed, so it is no longer a parity constraint.
* **Comparator:** V89 CDCL with a 10 s slice.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa9_row_transcript`;
  * **base:** `8a25d8d2`;
  * n = 20, 50, 100, 200, 400, three seeds each.
* **Results file:** `run.json` sha256 `330b2af5…b967`.

## Result: 45 / 45 answers correct

| kind | inputs | UNSAT / SAT | transcripts checked | equations cited | recovery CPU | check CPU | CDCL (10 s) |
|---|---|---|---|---|---|---|---|
| verbatim | 15 | 15 / 0 | 15 / 15 | n (all) | 0.3–6.2 ms | 0.3–5.4 ms | UNSAT for n ≤ 50 (0.01–6.3 s), timeout for n ≥ 100 |
| rowequiv | 15 | 15 / 0 | 15 / 15 | ≈ 0.55 n | 0.4–9.0 ms | 0.3–6.0 ms | UNSAT for n ≤ 50 except one timeout; timeout for n ≥ 100 |
| flipped | 15 | 7 / 8 | 7 / 7 | ≈ 0.55 n | 0.4–8.8 ms | 0.3–5.9 ms | SAT in ≤ 9 ms; UNSAT timeouts for n ≥ 100 |

**Corrupted transcripts:** every one is rejected, 37 of 37 for drop-one and not-parity, and 22 of 22 for add-one.
* **drop one:** "sum is not 0 = 1";
* **add one:** the same;
* **not parity:** "cited group is not a parity constraint".
* On verbatim inputs every equation is already cited, so the add-one control does not apply there.

* **The certificate is not restricted to equations that look identical.** After row-equivalent rewriting, no clause group of a rewritten vertex appears in the source. The transcript instead cites the rewritten equations themselves, re-derived semantically by the checker, about 0.55 n of them, and their sum is 0 = 1.
* **Flipping one right-hand side** makes the system SAT in 8 of 15 cases and leaves it UNSAT in 7, depending on whether the flipped row's change can be absorbed. The transcript route reports consistency exactly when elimination does, and is correct on all 15.
* **CDCL times out on every UNSAT input from n = 100,** as expected for Tseitin formulas in resolution. The algebraic route answers them in under 10 ms.

## When construction and checking beat direct recovery

* **Here, direct recovery is itself cheap:** grouping by variable set plus GF(2) elimination, ≤ 9 ms at n = 400. Checking a transcript is ≤ 6 ms, so at most about 1.5× faster.
* **The checker's per-group cost is O(2^k · k).** That is negligible for sparse rows (k ≤ 4) and grows exponentially with row width.
* **A transcript only pays when recovery is expensive.** For example: rows hidden among many unrelated clauses, so that grouping is ambiguous; wide rows; or q > 2 with one-hot encodings, where recognizing an equation from its clauses costs far more than checking a supplied one. None of these were measured here.

## Files

* Code: `experiments/claude_aa9_row_transcript.py`
* Results: `experiments/results/aa9-row-transcript/run.json`
