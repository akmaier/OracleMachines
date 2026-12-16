# AC16: An ordered partition of arbitrary CNFs into seven recognizable cells plus an explicit remainder. Disjointness holds by construction; 34 sources satisfy several unordered predicates, and the order resolves them. All 83 decisions in C0–C5 are checked, with 0 wrong. On W6 the structural cells take 15 (ordering) + 250 (capacity structure), and the remainder holds 3,235 / 3,500. The remainder cannot be shown empty with uniformly polynomial cells unless P = NP; with a complete search fallback it is empty, but by finite code without any polynomial bound

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC16.

**December 16 review correction.** The source ledger records 49 UNSAT and 34 SAT decisions in C0–C5. Its six C5 attempts at the five-second limit are encoded as false. The timer returns None on expiry and on a completed decline, so the file cannot establish which of those six completed. [Recount and timeout check](../../experiments/results/cnf-opus-dec16-noon/audit.json)

## Definition

**Cells.** Let T_0, …, T_6 be membership tests, each total on every finite CNF: it accepts or declines, and a time cap counts as a decline. The cell of F is the **first** i with T_i(F) accepting; if none accepts, F is in the remainder C7. The cells partition all finite CNFs. They are pairwise disjoint because membership in C_i requires every T_j with j < i to decline.

**Cost classes** used below:

| class | meaning |
|---|---|
| uniform poly | bounded by a fixed polynomial in the input bytes B for every input |
| parameterized | polynomial for each fixed value of a structural parameter, exponential in it (a recursion or probing depth) |
| finite code | a terminating program with no polynomial bound claimed |

| cell | membership test | membership cost | decision rule | witness | witness-check cost |
|---|---|---|---|---|---|
| C0 trivial | no clauses, or an empty clause | uniform O(B) | SAT / UNSAT | none needed | O(1) |
| C1 table chain | AB1.recognize_guarded | uniform O(B log B) average-hash (AC12) | AA16: reachable sets S_j = {j…2j} | path model or Y11 lemmas | poly: the table input already has t·s·2^{s+1} clauses |
| C2 adder chain | AB2.recognize_guarded | O(d(n)·L) as is; uniform O(B log B) with AC12's indexed scan | X150: S_j intervals, prefix-tree lemmas | path model or lemmas | poly (lemma count O(t·s·\|S_j\|)) |
| C3 ordering | X222.fast_detect | uniform poly (one bucketing pass plus a predecessor scan) | ordering principle is UNSAT | v10 ordering certificate | uniform poly |
| C4 blind adder | X154.recover + bijection + multiset (AB3) | parameterized (recover's probing; AC3: ≤ 3.6 s at s = 12) | X150 in template numbering, lifted | mapped model or lemmas | poly |
| C5 mixed chain | AC4's frozen rule | **parameterized**: 2^{s+1} probes per candidate control variable per layer; poly in B for table layers (2^s ≤ clauses), exponential in s for adder layers | AC4 reachability | path model / prefix-tree RUP (t·4^s lines) | parameterized |
| C6 capacity structure | X60.holes_of: pigeons, n ≥ 2 holes, (m − 1) divisible by n | uniform poly | capacity_hall (v4): per class a hole proof | v4 certificate | RUP per class proof; the proof's **construction** is CDCL or a stored table: finite code / finite table, no poly bound |
| C7 remainder | everything else | — | the portfolio's search fallbacks (CDCL, probSAT …) | model / RUP or DRAT proof | linear in the proof, which can be exponential |

## Measurement (`experiments/claude_ac16_ordered_cells.py`)

**Sources:** 3,576.
* all 3,500 W6 sources;
* AB3's 36 signed adder chains;
* 40 AC4 development chains: s = 2, 3; patterns TATA / ATAT / TTAA / TTTT / AAAA; SAT and UNSAT; canonical and signed.

**Run:** every membership test runs on every source (5 s cap each). Then the ordered cell's decision and witness check run (10 s cap), checked on the source's own clauses.

**Results files:** `run.jsonl` `f9370673…`, `run.json` `ae39c4ed…`.

**Load:** the host ran at load ≈ 19 throughout (other users' processes). CPU times are inflated, relative to earlier tasks, by an unknown factor.

| cell | W6 | AB3 | AC4 | decisions (checked) | wrong | membership CPU median / p99 / max | decide + check max |
|---|---|---|---|---|---|---|---|
| C0 | 0 | 0 | 0 | — | — | 0.1 ms / — / 21 ms | — |
| C1 | 0 | 0 | 4 | 2 UNSAT + 2 SAT ✓ | 0 | 0.4 ms / 51 ms / 0.17 s | 9 ms |
| C2 | 0 | 0 | 4 | 2 + 2 ✓ | 0 | 0.4 ms / 54 ms / 0.20 s | 4 ms |
| C3 | 15 | 0 | 0 | 15 UNSAT ✓ | 0 | 0.7 ms / 80 ms / 0.30 s | 0.78 s |
| C4 | 0 | 36 | 4 | 20 + 20 ✓ | 0 | 0.1 ms / 0.28 s / 3.2 s | 3.13 s |
| C5 | 0 | 0 | 20 | 10 + 10 ✓ | 0 | 0.1 ms / 0.31 s / **5.0 s (cap, 6×)** | 8 ms |
| C6 | 250 (170 UNSAT / 80 SAT) | 0 | 0 | membership only | — | 2.7 ms / 0.41 s / 1.3 s | — |
| C7 remainder | 3,235 (1,366 UNSAT / 1,869 SAT) | 0 | 8 | — | — | — | — |

* **Overlaps of the unordered predicates:** C1 & C5 (4), C2 & C4 (4), C2 & C5 (2), C4 & C5 (28); 34 sources lie in ≥ 2 predicates.
  * The order sends canonical chains to C1 / C2 (cheapest exact guard) and signed adders to C4 before C5.
  * Six AB3 adders at s = 10 / 12 are recorded as false at C5's 5 s limit: 2^{s+1} probes per layer. This is C5's parameterized cost made visible. Those sources sit in C4 anyway, so the partition is unaffected, but the C4 & C5 overlap count is a lower bound.
* **The AC4 sources in the remainder** are the 8 s = 2 adder-final chains (AC4's documented decline). A chain recognizer's declines fall through to C7, where the generic solver decides them (AC14).
* **W6 C6:** 250 sources with pigeonhole structure; their decisions belong to the capacity route (X208 / X216 / X251), whose class-proof construction is not bounded.

## Can the remainder be empty?

* **Not with uniformly polynomial cells, unless P = NP.** Suppose every cell, including whatever covers the former remainder, had a uniformly polynomial membership test and a uniformly polynomial decision with a checkable witness. Then running T_0, T_1, … in order and the first accepting cell's decision would decide SAT for every CNF in polynomial time.
  * So any partition whose cells are all uniform-poly has a nonempty remainder unless P = NP.
  * Concretely, this one's remainder contains random 3-CNF at the threshold (AC1: UNSAT proofs of 11–153 s), and other structures none of T_0 … T_6 accept.
* **With finite code, yes.** Add C7 = "CDCL until it answers". It always terminates, with a model or a RUP proof, so the remainder becomes empty. But its cost is finite code only: resolution lower bounds (pigeonhole, random 3-CNF) make it exponential on infinite families. The same holds for C6's class-proof construction (CDCL per class or a finite stored table: X251 covers k = 3, n ≤ 41 only).
* **The parameterized cells sit between the two.** C5 (and C4's probing) are polynomial for every fixed width s, but their probe counts grow as 2^s: AC4's proofs have t·4^s lines, and the 5 s cap was reached at s = 10. A uniform bound would need s = O(log B), which holds for table layers (their input is already 2^s wide) but not for adder layers.

## Reading

* **A disjoint, ordered cell structure exists and is cheap to evaluate.** All membership tests together cost ≤ 0.41 s at p99 on W6 (under heavy load). Disjointness comes from the order, not from the predicates: 34 sources satisfy two or more.
* **On W6 the recognizable cells are small:** 265 / 3,500 in structural cells, and only 15 have a uniform-poly decision (C3). 3,235 sources (92 %) are in the remainder, where the portfolio's search decides.
* **What is proved:**
  * disjointness, for all finite CNFs (by the order);
  * each cell's cost class as tabulated (C0–C3 uniform, given AC12's fixes for C2 and the hash caveat; C4 / C5 parameterized; C6 / C7 finite code);
  * the conditional impossibility of an empty uniform-poly remainder.
* **What is only measured:** the cell sizes and overlaps on W6, AB3 and AC4.

## Files

* Code: `experiments/claude_ac16_ordered_cells.py`
* Results: `experiments/results/ac16-ordered-cells/run.jsonl`, `run.json`
