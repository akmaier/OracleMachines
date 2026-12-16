# AD8: Merging buffer equivalence classes recovers the interface blind on 25 / 25 of AC9's signed-shuffled controls (AC9: 13 / 25). A miter decides fragment interchangeability on 48 / 48 graphs up to n = 30 in ≤ 13 ms including the check: 28 checked RUP refutations and 20 checked distinguishing pins. It agrees with pin enumeration on all 32 graphs where both run, and is ~150× faster at n = 12

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD8.

## Method (`experiments/claude_ad8_buffer_miter.py`, base `c3e5ba4a`)

### (1) Interface recovery modulo buffers

On AC9's 25 signed-shuffled cover fragments (P_n, C_n with chords, n = 5–9; same seeds), the procedure is:
1. Equivalence pairs (u ∨ w), (¬u ∨ ¬w) are merged into classes by union-find over the variables.
2. A class is an **input class** when no member is defined by a gate with ≥ 2 inputs (AC9.recover's AND / OR definitions).
3. The output is AC9's undefined, unused gate.

**Correct** means exactly n input classes, each planted input in exactly one of them, every input class containing a planted input, and the output equal to the planted o.

### (2) Miter

For A(G) (direct) and B(G, C) (cover) over shared inputs v_1 … v_n, B's internal variables and output are renamed apart, and the miter is A ∧ B ∧ (o_A ∨ o_B) ∧ (¬o_A ∨ ¬o_B). Tseitin fragments are functional, so the miter is UNSAT iff the projected relations agree.

* **Solver:** V89's CDCL.
* **UNSAT:** the learned-clause proof is checked by check_rup on the miter.
* **SAT:** the model's values on v form a pin; both circuits are evaluated on it and must differ.

**Graphs:** for n = 5–12, 16, 20, 24, 30, four graphs each:

| graph | does the cover set C cover it? |
|---|---|
| P_n + chord (1, 3) | yes |
| P_n + chord (0, 2) | no |
| C_n | yes |
| C_n + chord (0, 2) | yes when n is odd (0 ∈ C), no when n is even |

AC9's pin enumeration (2^{n+1} pins) is run alongside up to n = 12.

**Results files:** `run.json` `426a783e…`, `miter.jsonl` `e55d4255…`.

## Result

**Interface recovery:**

| | AC9 (no merging) | merged classes |
|---|---|---|
| blind interface correct | 13 / 25 | **25 / 25** |
| controls containing a buffer class | 12 | 12 (each resolved to one class holding the planted input and its buffer) |

**Miter:**

| | value |
|---|---|
| graphs | 48 (n = 5 … 30) |
| verdict = "C is a vertex cover" | **48 / 48** |
| UNSAT with checked RUP proof | 28 |
| SAT with a checked distinguishing pin | 20 |
| agreement with pin enumeration (n ≤ 12) | 32 / 32 |
| max solve + check CPU | 12.8 ms |
| n = 30: P30 + chord (1, 3) / C30 | UNSAT, 6.8 / 12.8 ms |
| n = 30: P30 + chord (0, 2) / C30 + chord (0, 2) | SAT, 4.3 / 7.3 ms |
| n = 12: pin enumeration vs miter | 0.29–0.33 s vs 1.1–2.8 ms |

**What the distinguishing pins look like:** they always include the uncovered chord's endpoints 0 and 2. CDCL's pins may also set other vertices that cover no edge (e.g. 10101 at P5), and each is verified by evaluating both circuits. AC9's minimum-weight pin (10100, o = 0) is one of them.

## Reading

* **AC9's two limitations are removed.**
  * Buffers hide only which member of an equivalence class is the input, and class-level recovery is exact.
  * The 2^{n+1} pin enumeration is replaced by one miter whose cost here is milliseconds up to n = 30, with a checkable certificate either way.
* **The miter's cost is a solver cost, not a guarantee.** It is tiny on these edge-predicate fragments because unit propagation through the Tseitin gates nearly decides it. For fragments whose equivalence needs real search, the miter is a SAT instance like any other (an AD5-style complement entry, not a bounded cell).

## Files

* Code: `experiments/claude_ad8_buffer_miter.py`
* Results: `experiments/results/ad8-buffer-miter/run.json`, `miter.jsonl`
