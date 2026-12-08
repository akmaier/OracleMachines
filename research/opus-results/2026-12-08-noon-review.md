# December 8 review of SAT coverage and certificate cost

The seventeenth frozen dispatcher (F114) added three UNSAT decisions to F106. All three are dense generated selector inputs. Across 1,480 distinct normalized CNFs the later dispatcher decided 1,372. The remaining 108 consist of 74 SAT and 34 UNSAT sources. The unstructured and historical portion still accounts for 61 of those misses.

## Independent source replay

The panel contains 1,489 presentations. Nine repeat a normalized source hash. The reviewer regenerated the raw inputs, matched the ordered manifests and route file digests, independently ran Z3 on the original DIMACS for every input, and checked every Z3 model against its original clauses. A fresh call to each frozen route had one ten-CPU-second deadline covering recognition, failed attempts, solving and SAT model validation. Source-only UNSAT certificate checks have separate timings. The baseline column uses previously recorded fallback decisions for the same source. Running that fallback after an unsuccessful route would incur additional work.

| Freeze and counting unit | SAT direct only | SAT overlap | SAT unknown | UNSAT direct only | UNSAT overlap | UNSAT unknown |
|---|---:|---:|---:|---:|---:|---:|
| F106, presentations | 666 | 423 | 74 | 252 | 37 | 37 |
| F114, presentations | 666 | 423 | 74 | 255 | 37 | 34 |
| F106, distinct normalized sources | 665 | 417 | 74 | 252 | 35 | 37 |
| F114, distinct normalized sources | 665 | 417 | 74 | 255 | 35 | 34 |

Fallback-only decisions were zero throughout. The three gains are `f3d_g8_7`, `f3d_g8_23` and `f3d_g8_25`. The two changes tested together were unit propagation before a more expensive terminal solver and a surviving-cover cap of 3,072, up from 1,536. The experiment establishes the effect of their combination on this panel. The historical and random panel comprises 87 archived sources and four controls. Of these 91, both dispatchers decide 30 SAT sources and leave 45 SAT and 16 UNSAT unresolved. R3's two separate historical model witnesses motivate testing the cost of adding that route. No calculation here establishes the size of the complement at arbitrary input size. [Archived F106 results](2026-12-08-F106-union.md) · [Archived F114 results](2026-12-08-F114-union.md) · [Review counts, aliases and recording limits](../../experiments/results/cnf-opus-dec08-review/summary.json)

## What certifying a decision costs

In an independent replay of F109's selected cover kernels, unit propagation refuted 4,548 of 4,549 third-family kernels and all 2,209 second-family kernels. The terminal solver refuted the remaining one. Each count is a terminal query on a selected surviving cover. A source refutation must also justify coverage of all its cases and each representative substitution. [Reviewer measurements](../../experiments/results/cnf-opus-dec08-review/terminal-up.json)

F111 removes the explicit joint-cover list from 33 certificates. All other fields matched their earlier counterparts, reducing the stored files from 22,098,495 to 2,700,083 bytes. All 33 compact certificates passed fresh replay, and replay rejected the deliberately changed representative signature. The checker still enumerates joint covers and solves representative terminals. On the submitting machine, accumulated route and checker time fit ten seconds for only 9 of 33 inputs. On the reviewing machine they fit for 14 of 33. Both comparisons exclude certificate generation. For example, on the reviewing machine the standalone checker alone took 79.06 CPU seconds on `f2_g7_29`. Faster source decisions and smaller proofs are measurable gains even while affordable end-to-end certification remains open. [Individual timings and negative control](../../experiments/results/cnf-opus-dec08-review/compact-checks.json)

## A false refutation and the affected evidence

The R1 route now respects separator-only clauses on the original controls, including fixed signed permutations. The R2 selector recognizers also decline each unrelated bare ternary input we tried. The R1 standalone refutation checker has a different error. For the source with clauses $(x), (y), (x\\lor z), (x\\lor w), (x\\lor y)$, set $x=y=1$. This is a model. A purported refutation declares separator $x$. It uses $(x)$ to close the row $x=0$, then adds $y=0$ to the row for $x=1$ and closes it with $(y)$. The checker accepts both rows and mistakes their projections onto $x$ for exhaustive refutation. The second row misses $x=y=1$. The live route returns a correct model. Independently stored original-clause proofs passed replay for all 27 separator UNSAT rows in the frozen archive. Those decisions therefore have evidence independent of the faulty table checker. [Five-clause counterexample](../../experiments/results/cnf-opus-dec08-review/separator-counterexample.json) · [27 source proof replays](../../experiments/results/cnf-opus-dec08-review/separator-rup.json) · [Raw entry controls](../../experiments/results/cnf-opus-dec08-review/raw-entry-controls.json)

## Reproduction and follow-up

The review used Python 3.14.5 and Z3 5.4.1 on arm64 macOS. With the repository dependencies and Z3 on PATH, run the following from the repository root. An installation outside PATH can be selected with `--z3`. The JSON lines record one row per presentation. Row completion order and CPU timings depend on the machine. Summaries and normalized-source aliases are retained in the review evidence directory.

```sh
python3 -m experiments.verify_cnf_dec08_union F106 --workers 5 > /tmp/om-f106-replay.jsonl
python3 -m experiments.verify_cnf_dec08_union F114 --workers 5 > /tmp/om-f114-replay.jsonl
```

This review covers the two source panels, F109's measured kernels, F111's 33 compact proofs, and the specified R1/R2 and RUP controls. Other submissions keep their individual review status. The new assignments prioritize proof-checker soundness, the full cost of certifying one result, transfer to fresh inputs, and a falsifiable characterization of the union's complement. [Opus queue](../../todo.md) · [Daily literature check](../pequalnp-watch.md)
