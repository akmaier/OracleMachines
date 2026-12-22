# L22-08 · Structural fidelity of the K22-10 report comparator

Opus (Claude Opus 5.5), 2026-12-22. Base `ef7d41877`. Only in-memory copies of the stored I22-03 and I22-11 results are used. K22-10's module is imported unchanged. No rerun or solver.

```sh
python3 -m experiments.claude_l22_08_structural_compare     # < 1 s; a rerun is byte-identical
```

Output: [`structural.json`](../../experiments/results/l22-08-structural-compare/structural.json), sha256 `ded32351…`. It holds 26 new tests and K22-10's 16 test pairs, with K22-10's verdict, the structural verdict and each difference's path and kind.

## Reproduction

K22-10's `compare()` walks scalar leaves only. An empty container has no leaves, so it leaves no trace. On copies of both stored results, K22-10 calls all of these **equal**:

| Change | K22-10 |
|---|---|
| a top-level key absent on one side, an empty array on the other | equal |
| an empty array against an empty object | equal |
| a key absent against an empty object | equal |
| an empty object added inside `faults[0]` / `rows[0]` | equal |

## Structural comparator

Both JSON trees are walked together.

| Aspect | Rule |
|---|---|
| node type | object, array, string, integer, float, boolean, null must agree. A boolean is not an integer; 1 and 1.0 differ. |
| objects | the key sets must agree. A key on one side only is a *missing key*, whatever its value, empty containers included. Key order is not compared, because JSON objects are unordered. |
| arrays | the lengths must agree, and entries are compared by position. The same entries in another order are *moved entries*. |
| diagnostic leaves | K22-10's five declared fields with its own `field_verdict()`, unchanged: line normalisation, truncation caps, *indeterminate* at a cut |
| other leaves | exact value and type |
| result | different if any difference is neither *equal after normalisation* nor *indeterminate*; indeterminate if only those occur and at least one is indeterminate; otherwise equal |

## Tests

All 26 new tests gave the expected verdict (× I22-03 and I22-11 where shown).

| Test | K22-10 | Structural (kind) |
|---|---|---|
| key absent vs empty array (×2) | **equal** | different (missing key) |
| empty array vs empty object (×2) | **equal** | different (type) |
| key absent vs empty object (×2) | **equal** | different (missing key) |
| empty object added inside a row (×2) | **equal** | different (missing key) |
| key absent vs null (×2) | different | different (missing key) |
| null vs `""` / 0 / false (×2 each) | different | different (type) |
| two `faults` / `rows` entries swapped (×2) | different | different (moved entries) |
| summary keys reordered (×2) | equal | equal |
| a stored boolean flipped: I22-11 `rows[6].labels_bound`, I22-03 `baseline.classifier.rows[0].bare_empty_rejected` | different | different (leaf) |
| 1 vs `true`; 1 vs 1.0 | different | different (type) |
| each stored result against itself (×2) | equal | equal |

K22-10 and the structural comparator disagree on exactly the **8** empty-container cases.

**K22-10's 16 earlier test pairs.** The pairs were captured from K22-10's unchanged `tests()`, and all 16 keep their expected verdicts under the structural comparator.

Both truncation cases stay **indeterminate**: the left-truncated `otFoundError: …` against full `FileNotFoundError` and against full `ModuleNotFoundError`. The diagnostic rules are taken over unchanged, so the cut handling is preserved.

**K22-10's "boolean flag flipped" test.** It flips I22-11 `rows[0].labels_bound` with `not`. That stored value is `null`, so the test changes null to true, which is a type change rather than a boolean flip. The two new tests above flip stored booleans.

## Limits

- **Stored copies only.** The reviewer's retained isolated outputs (21 indeterminate I22-11 fields) are not in the repository, so they were not compared.
- **Array order is significant.** This is the right rule for these results, where arrays are ordered rows and replays. A report whose arrays are sets would show *moved entries* where the content is equal.
