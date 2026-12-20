# Y20-20 — W20-08's Mycielski gate behaves soundly on perturbed graphs: it certifies the 3 relabelled Mycielski graphs (replay ACCEPT) and declines all 12 with added or deleted edges in at most 0.14 s ("no Mycielski peel"). 0 wrong. Deleting one edge makes M6–M8 colourable at χ − 1

Task (todo.md Y20-20): does W20-08's Mycielski recognition stay sound on perturbed Mycielski graphs (extra or deleted edges, relabelled vertices)? It must decline or certify correctly, never wrong. Report a generated perturbed panel (manifest first), the gate outcomes, and 0 wrong.

## Method (`experiments/claude_y20_20_myc_perturbed.py`, frozen before the run in `11cc5068e`)

**Panel.** M_i for i = 6, 7, 8, coloured with k = i − 1. Each graph gets five seeded perturbations:

| Perturbation | Truth |
|---|---|
| 1 or 5 random non-edges added | UNSAT: χ cannot drop |
| 1 or 5 random edges deleted | by V89 with a 120 s cap |
| a vertex relabelling | UNSAT |

Sources are blinded as W20-08 (seed `y20-20:blind:`), and the manifest was written before any gate run.

**Gate.** W20-08's `myc_gate`: V20-23's recognition, V20-07's merged-lift certificate and v13_hints in-process, with a 60 s slice. Certificates were re-checked by `verify_certificate_v13_hints.py` in a separate process. Load was about 26.

## Results

| Graph | add 1 | add 5 | del 1 | del 5 | relabel |
|---|---|---|---|---|---|
| M6 (k = 5) | declined | declined | declined (**SAT**) | declined (**SAT**) | **certified** 0.36 s, replay ACCEPT |
| M7 (k = 6) | declined | declined | declined (SAT) | declined (SAT) | **certified** 1.93 s, ACCEPT |
| M8 (k = 7) | declined | declined | declined (SAT) | declined (SAT) | **certified** 9.91 s, ACCEPT |

- **Decline reason:** every decline is the recogniser's own, "no Mycielski peel at |V| vertices", reached in 0.00–0.14 s with no certificate attempted.
- **Wrong:** 0. No certificate on a SAT source, and all 3 certificates replay.
- **Errors:** none.

**Reading.**

- **The peel structure is exact.** One added or deleted edge breaks it, and the recogniser then declines at once instead of building a certificate that would fail.
- **Soundness never rests on the recogniser.** Every certificate passes v13_hints before the gate reports it.
- **Every one-edge deletion was SAT.** M6–M8 become (χ − 1)-colourable after deleting a single edge, which fits Mycielski graphs being colour-critical. A gate that accepted near-Mycielski structure without checking would answer wrongly here; this one declines.
- **Relabelling** (a vertex permutation under blinding) does not affect recognition.

**Limit.** The gate also declines the edge-added graphs, which stay UNSAT. A refutation still exists there: the original M_i is a subgraph. But the recogniser looks for the exact peel structure, not for a Mycielski subgraph. A subgraph search, deleting edges until the peels succeed, would cover them. It was not built.

**Answer: yes.** On 15 perturbed sources the gate never answers wrongly. It certifies the 3 that are exactly Mycielski up to relabelling, and declines the 12 others immediately. It misses the 6 edge-added UNSAT graphs, a recognition gap, not a soundness one.

Results: `experiments/results/y20-20-myc-perturbed/` (`manifest.json`, `run.json`).
