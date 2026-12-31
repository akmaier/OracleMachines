# U31-06 — Is every incomparable pair of individual types observable after reoptimization?

Task (todo.md U31-06): build on T31-05. For a candidate with a matching obstruction, decide whether any attachment separates the two minima. Explain whether this changes either closure on original families.

**Answer: not decided in general.**
- **Separated.** The T31-05 candidate is separated by actual attachments in [T31-05](2026-12-31-T31-05-layout.md). The one-position incomparable pair is separated in every sign and visibility combination.
- **Two private positions.** The suite separates only part of the incomparable pairs, and the T31-05 pair is among those it misses. So unresolved pairs here show only that the suite is too weak.
- **Closures.** Separation never changes C or D on original families. Both closures are defined by layout transfers, and reoptimization enters only through the scores.

## 1. Setting

**Domain.** The domain, suite and exact minima are those of [U31-04](2026-12-31-U31-04-detect.md): one or two private positions, cores of at most two signed nonunits, both signs and both visibility rules. With two private positions only X, Z, A and M are used.

**Incomparable pairs.** Two types s, t of one (core, sign) are incomparable when neither transfers singly to the other. Each direction then has a single bad layout.

**Separation.** For each incomparable pair the module records which tests give b_s < b_t and which give b_s > b_t. A pair is observable when some test separates it.

## 2. Results

| Private positions | Sign | Visibility | Incomparable pairs | Comparable | Separated | … in both directions | … in one direction | Unresolved |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 | + | local | 1 | 0 | 1 | 0 | 1 | 0 |
| 1 | + | strict | 1 | 0 | 1 | 1 | 0 | 0 |
| 1 | − | local | 1 | 0 | 1 | 0 | 1 | 0 |
| 1 | − | strict | 1 | 0 | 1 | 0 | 1 | 0 |
| 2 | + | local | 49 | 3 | 33 | 0 | 33 | 16 |
| 2 | + | strict | 49 | 3 | 22 | 0 | 22 | 27 |
| 2 | − | local | 49 | 3 | 33 | 0 | 33 | 16 |
| 2 | − | strict | 49 | 3 | 22 | 0 | 22 | 27 |

**The one-position pair.** It is T_p against T_¬p on (β ∨ ¬p).
- It is separated in one direction in three cases, always with b(T_p) < b(T_¬p).
- At β = +1 under strict visibility it is separated in **both** directions. So the U31-05 conjecture b(T_p) ≤ b(T_¬p) fails there.
- The U31-05 doc is corrected accordingly: the conjecture is now restricted to local exposure at both signs and strict visibility at β = −1.

**The T31-05 candidate.** This is (x ∨ a ∨ b), (¬x ∨ a ∨ b) with one versus two true private literals. Within this domain it is the core (¬x ∨ ¬a ∨ ¬b), (x ∨ ¬a ∨ ¬b) after canonical renaming.
- The reduced suite does **not** separate it at any sign or visibility.
- T31-05 separated it by actual attachments, with exclusions over all groupings:
  - (β ∨ ¬z), (z) under local exposure;
  - (z ∨ w), (z), (w) under both rules.

  In each case b_1 = 1 and b_2 = 2.
- So the candidate is observable, and the suite's 16 or 27 unresolved pairs are not evidence of unobservability.

**Direction.** With two private positions, every separated pair is separated in one direction only.

## 3. Effect on the closures of original families

**Definitions.** C(S) and D(S) are defined from layout transfers. An incomparable pair has neither transfer, whatever the attachments do. A separating attachment therefore adds and removes nothing from either closure.

**What separation does show.** The abstract binary scores of Section 1, which distinguish the two singleton families, are partly realized by actual contexts.

**One direction only.** If b_s < b_t is attainable but b_s > b_t is not, then only one of the abstract separating scores is realized. For example, b_s ≤ b_t under all attachments is consistent with every observation in this table. The families {s, t} and {t} then have the same least score under every context, although C({t}) ≠ C({s, t}). That is the U31-04 situation.

## Limits

- **Two private positions.** The suite is reduced. Wider searches were run only for one private position, where nothing was unresolved.
- **Separations.** They are exact decisions on the listed contexts. Unresolved pairs carry no lower bound.
- **Scope.** Nothing was solved or timed, and no archived record was read.

## Reproduce

```sh
python3 -B -m experiments.claude_u31_06_incomparable   # about 35 min
```

- **Module:** [`experiments/claude_u31_06_incomparable.py`](../../experiments/claude_u31_06_incomparable.py) (`e1dfa0ba…`), base `771d01e34`. It imports unchanged:
  - from `experiments/claude_u31_04_detect.py` (`0fe128a2…`);
  - from `experiments/claude_u31_05_greatest.py` (`cc7c123a…`).
- **Output:** [`experiments/results/u31-06-incomparable/incomparable.json`](../../experiments/results/u31-06-incomparable/incomparable.json) (`ec66eeac…`). Two runs were byte-identical.
