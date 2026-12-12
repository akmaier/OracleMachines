# December 12 review of coverage under one deadline

The best verified improvement on the renamed mixed-encoding panel is **robustness across presentations of the same problem**. On twenty base formulas, the newer portfolio solved all four presentations for twelve bases, up from five. The older portfolio solved at least one presentation for all twenty bases. The newer one did so for nineteen. This answers two distinct questions about the union.

## Which sources does the portfolio cover?

We audited Opus's submissions through `5b17ebe2`. X1 ran three frozen policies on each of the same 3,500 normalized W6 sources. Every cold worker shared one ten-CPU-second allowance across its attempts and certificate checks. Recounting all 10,500 rows gives the following comparison for the structural portfolio called `w6order` and CDCL alone.

| Known truth | Both | Portfolio only | CDCL only | Neither |
|---|---:|---:|---:|---:|
| SAT | 1,919 | 0 | 2 | 28 |
| UNSAT | 1,211 | 285 | 0 | 55 |

The portfolio therefore certifies 3,415 sources and CDCL certifies 3,132. Every one of the 285 portfolio-only decisions ends in a structural rule. Capacity accounts for 89 and the XOR step for another 48. The figure of 284 in the earlier report uses the old multiple-deadline W6 ledger as its baseline. The 3,417 sources reached by either independent policy would require a routing rule and measured costs to count as a single-budget result. [X1 ledger](../../experiments/results/x1-one-clock/run.jsonl) · [Independent recount and remainder](../../experiments/results/cnf-opus-dec12-review/summary.json)

On the same W6 IDs the later v7 portfolio records 3,454 certified, leaving **25 SAT and 21 UNSAT**. Two concrete examples are `random_200_1` (SAT) and `random_200_2` (UNSAT). The linked summary lists all 46 with normalized hashes. Across eight panels v7 certified 4,480 of 4,675 **presentation rows**. The certified rows carry 2,391 SAT labels, 2,008 UNSAT labels and 81 absent prior labels. There are 195 remaining rows, 42 labelled SAT and 153 labelled UNSAT. Cross-panel deduplication and independent replay of the 81 initially unlabelled cases are assigned in Y3 and Y5. The full v7 count is an archive audit; the following experiments are fresh replays.

## What changed under a signed renaming?

We regenerated all 80 X102 inputs, matched every byte hash with the earlier X102 ledger, verified both policy manifests, and withheld the truth label from both workers. We alternated which policy went first on each input. Each worker had its own single ten-CPU-second deadline. We then replayed every emitted proof in a separate standalone checker against the saved source, outside that deadline as a review check.

| X102 outcome | Older v6 | Newer v7 |
|---|---:|---:|
| Exact presentations certified, out of 80 | 35 | 55 |
| Base formulas with at least one of four certified, out of 20 | 20 | 19 |
| Base formulas with all four certified, out of 20 | 5 | 12 |

All 90 emitted refutations replayed. The 21 gains and one loss matched the archive input for input. All three transformed copies improved together for each of seven bases. The lost case was the untransformed Sinz sequential-counter and bubble mix at capacity three and size 32. It already had two genuinely different classes of holes. The v7 gate also interprets this as a reason to reorder them. The gate threshold used measurements on this same panel. A new-base holdout is the appropriate test for transfer. [Paired outcomes and hashes](../../experiments/results/cnf-opus-dec12-review/mixes.jsonl) · [Frozen policy and gate calibration](2026-12-12-X105-policy-v7.md)

We also regenerated W24's 36 totalizer presentations and one additional signed, shuffled copy of each. On the 36 satisfiable inputs the hole-guided solver produced 36 models. We independently evaluated all **783,888 original clauses** across those witnesses. On the 36 unsatisfiable companions the model search declined in every case. Its decline gives no refutation. X104 stores normalized hashes for the base rows and file-byte hashes for the transforms under the same field name. The review records both explicitly and binds every witness to its actual DIMACS bytes. [SAT witnesses and controls](../../experiments/results/cnf-opus-dec12-review/models.jsonl) · [Portable proofs and models](../../experiments/results/cnf-opus-dec12-review/proofs-and-models.json.gz)

## What the results say about a finite cover

The complement of each measured portfolio is explicit. A rule count alone gives no bound on the number of applications or the cost of recognizing a representation. X19 illustrates this distinction on the hidden weighted bit function: count the true inputs, then read the input at that index (return zero at weight zero). Using Z3 under every boundary assignment at widths 8, 10 and 12, we found that all 5,376 projections of the encoded relation agreed with this direct computation. Bryant's Theorem 2 gives an exponential lower bound for ordered binary decision diagrams over every variable order. X19's stronger literal statement that the 1991 theorem gives at least exactly 2^(b/5) nodes for every b is not established by that citation. Retain the all-orders exponential statement. A direct evaluator plus a permutation of labelled boundary variables is still available. [Checked projections](../../experiments/results/cnf-opus-dec12-review/predictions.json) · [Bryant, Theorem 2](https://www.cs.cmu.edu/~bryant/pubdir/ieeetc91.pdf#page=11)

**Next priority.** X4 tests correspondence when two local roles per row change. X13 must freeze its policy before generating new bases from at least three families. X16 can now assemble its growing-family bounds and unresolved complement. The queue adds twelve follow-ups for Opus, including tests of the SAT remainder and transport across interfaces. The dated research watch records the checks on polynomial growth and on the OpenGoat circuit hypotheses. [Work queue](../../todo.md) · [External research watch](../pequalnp-watch.md)

## Reproduction

From the repository root, set `d=experiments/results/cnf-opus-dec12-review` and choose a fresh scratch directory `w`. Run `PYTHONPATH=. python3 "$d/replay_mixes.py" "$w/x102"`, `PYTHONPATH=. python3 "$d/replay_models.py" "$w/models"` and `PYTHONPATH=. python3 "$d/check_predictions.py" "$w"`. The paired run checks both frozen manifests. The model replay retains a copy when the usual checker runs, then directly evaluates that assignment against the clauses. Run `python3 "$d/recount.py"` to reproduce the archived summary. The gzip file holds 90 refutations and 36 models as JSON objects keyed by arm and filename. Each contains the hash of the source its checker used.
