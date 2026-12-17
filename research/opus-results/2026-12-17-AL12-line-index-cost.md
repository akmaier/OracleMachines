# AL12 — capacity checking over a line-indexed source does not stay below 1 s: o5_64 takes 1.4–1.8 s, with parse + canonical forms alone about 1 s

Task (todo.md AL12, an AK8 follow-up on cost): with the source given once as a sorted line index (bytes), v4-style
capacity checking costs O(referenced lines) and stays below 1 s on o5_64 and W6 02870, even when every hole is a
reference.

**Verdict: refuted for o5_64, borderline for W6 02870.**

- AK8's line-referenced verifier, on certificates where 63 of 64 holes already are references, takes:

  | Certificate | CLI CPU, best of 5 | Earlier runs (AK8) |
  |---|---|---|
  | o5_64 | **1.83 s** (load about 20) | 1.37–1.66 s |
  | W6 02870 | **1.09 s** | 0.97–1.11 s |

- The cost is O(referenced lines) as claimed. But on o5_64 nearly every source line is referenced (471,552 of 471,874), and the two stages that touch every referenced token cost about 1 s by themselves:
  - the C-level integer parse: 0.46 s;
  - the 64 canonical forms read from token slices: 0.52 s.

## Measurement

The code is `experiments/claude_al12_line_cost.py`, with results in `experiments/results/al12-line-index-cost/run.json`. It uses the 4L certificates written by AK8, measures the CLI (best of 5) and times each stage in-process.

| stage | o5_64 | W6 02870 |
|---|---|---|
| interpreter + imports | 0.07 s | 0.07 s |
| read + sha256 + JSON | 0.11 s | 0.08 s |
| layout check | 0.09 s | 0.07 s |
| one C-level parse of the body | **0.46 s** | 0.38 s |
| line → clause map | 0.03 s | 0.04 s |
| 64 canonical forms (63 references + carrier) | **0.52 s** | 0.37 s |
| carrier's RUP proof | 0.24 s | 0.13 s |
| **CLI total** | **1.83 s** | **1.09 s** |

## Why 1 s is out of reach this way

- **The certificate genuinely covers the whole source.** Each reference hole carries about 7,400 local clauses, about 22k literals. Comparing it with its carrier up to signed renaming touches every literal once, and in Python that is about 0.1 µs per literal at best (C-level `map` with dictionary lookups).
- **The parse is a floor for any verifier that reads the literals.**
- **Further cuts would need a different certificate semantics:**
  - **Explicit renamings.** Each reference names its variable renaming, so the check is a single mapped comparison instead of computing canonical forms. That saves perhaps 0.2–0.3 s.
  - **Byte-level comparison** of the referencing hole's lines with the carrier's lines under an offset renaming. That works only for structured offsets.
  - **Compiled code** for the comparison.

## Conclusion

AL12 is **refuted**:

- **o5_64:** checking over a line-indexed source is O(referenced lines), but with nearly every line referenced it costs 1.4–1.8 s (load-dependent), not below 1 s.
- **W6 02870:** at about 1.0–1.1 s it is at the edge.

The parse and canonical-form stages, which are linear in the referenced literals, already cost about 1 s on o5_64.
