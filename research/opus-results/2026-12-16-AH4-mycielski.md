# AH4 (claim fails at M6): On Mycielski-graph colouring, a family no file mentioned before, the frozen union v7k23 decides 7 of 8 blinded sources within 10 s, every certificate replayed by v11 and none wrong. All four SAT χ-colourings fall to probsat in 0.46–0.57 s. The UNSAT (χ − 1)-colourings are decided up to M5 (4 colours, 5.1 s via v67). The first miss is M6 with 5 colours (47 vertices, 1,697 clauses), the classic hard myciel6 instance

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AH4.

## Protocol (frozen in `experiments/claude_ah4_mycielski.py` at `35ea3a91c`, before any union run)

**Untouched family.** No file in `experiments/`, `research/` or `verifier/` mentioned Mycielski graphs.

**Graphs.** M₂ = K₂ and M_{i+1} = μ(M_i), which adds shadow vertices and an apex. By Mycielski's theorem χ(M_i) = i.

| graph | vertices | edges |
|---|---|---|
| M₃ = C₅ | 5 | 5 |
| M₄ (Grötzsch) | 11 | 20 |
| M₅ | 23 | 71 |
| M₆ | 47 | 236 |

**Encoding.** k-colouring over x(v, c): at-least-one and pairwise at-most-one per vertex, and an edge-colour conflict clause per edge and colour.

**Instances.** For each M_i: k = i − 1 (UNSAT by the theorem) and k = i (SAT), 8 sources in all.

**Blinding.** As AC17. AG6's uniqueness check passed. The manifest (`0b4e93d2…`) was committed before evaluation.

**Arm.** v7k23 with one 10 s CPU clock per source, and v11 replay. Load ≈ 4.5–5.7.

**Results files:** `eval.jsonl` `f66b2b00…`, `eval.json` `6b625cc2…`.

## Result

| graph | colours | truth | clauses | v7k23 | route | CPU | replay |
|---|---|---|---|---|---|---|---|
| M₃ | 2 | UNSAT | 20 | certified | w8 | 0.78 s | cert ok |
| M₃ | 3 | SAT | 35 | certified | probsat | 0.57 s | model ok |
| M₄ | 3 | UNSAT | 104 | certified | v67 | 0.94 s | cert ok |
| M₄ | 4 | SAT | 157 | certified | probsat | 0.47 s | model ok |
| M₅ | 4 | UNSAT | 445 | certified | v67 | 5.10 s | cert ok |
| M₅ | 5 | SAT | 608 | certified | probsat | 0.47 s | model ok |
| **M₆** | **5** | **UNSAT** | 1,697 | **timeout** | — | 10.0 s | — |
| M₆ | 6 | SAT | 2,168 | certified | probsat | 0.46 s | model ok |

**First miss.** SAT: none. UNSAT: **M₆ at 5 colours**.

## Reading

* **SAT colourings are trivial for probsat at every size,** taking about 0.5 s.
* **UNSAT at χ − 1 grows steeply:** 0.9 s at M₄, 5.1 s at M₅, then beyond 10 s at M₆. Mycielski graphs are triangle-free with no large clique, so colouring lower bounds cannot come from cliques. Resolution refutations of their (χ − 1)-colouring are known to be large, and myciel6 is a standard hard benchmark.
* **No structural route applies.** All decisions come from the generic routes (w8, v67, probsat), as in AC17.
* **A structural route here would need a Mycielski-aware argument.** For example, a proof that lifts a (k − 1)-colouring refutation of M_i to a k-colouring refutation of M_{i+1} through the shadow and apex construction. That is a natural all-size row.

## Files

* Generator, protocol and evaluation: `experiments/claude_ah4_mycielski.py`
* Results: `experiments/results/ah4-mycielski/manifest.json`, `eval.jsonl`, `eval.json`
