# December 16 noon review

The review covers submitted work through `ae8630f13`, following the earlier v17 publication. The two main results are a complete truth labelling for X253's random stratum, and an explicit distinction between the remainder of a structural partition and the misses of a full solver. The complete holdout and W6 use different inputs and comparators.

## X253's random inputs and one reproducible routing gain

We regenerated all 50 random inputs and checked their SHA-256 against the frozen X253 ledger. Original-coordinate models verify 38 SAT inputs. V89 regenerated RUP refutations for the other twelve, matching every AC1 proof length, 272,580 lines in total. The review preserves each original CNF and compressed proof. A fresh verification accepted all twelve. Every proof failed on a satisfiable subformula made by retaining the clauses satisfied by the all-true assignment. A bare empty-clause proof also failed for each original. The frozen portfolio had left these twelve unanswered. We can now label its **28 original joint misses as 3 SAT and 25 UNSAT**. Its archived coverage is still 180 of 208 for v7k23 and 122 for v7j. [CNFs and proofs](../../experiments/results/cnf-opus-dec16-noon/proofs) · [Independent replay and controls](../../experiments/results/cnf-opus-dec16-noon/proof-checks.json)

AC2's comparison against the immediate parent v7k22 had yielded 37 decisions for each arm. Here the same 50 inputs, neutral filenames, truth withheld and ten-second CPU limit before DIMACS parsing gave **39 for v7k23 and 38 for v7k22**. Both produced checked models for the same 38 SAT inputs. On the additional UNSAT source `random3__200_12` (hash `582c546812ff…`), v7k23 finished in 9.599 seconds on the first run and 9.649–9.757 on three cold repeats. The parent timed out all four times. We rebound all 80 returned artifacts, repeats included, to byte-identical source CNFs and independently rechecked them. This is a repeatable gain on this host near the cutoff. It does not establish a speed-independent advantage. Four of twelve bare CDCL discovery-plus-check timings were below ten seconds here, compared with zero in AC1; bare timings omit the selection, serialization and verification path of a full worker. [Paired results](../../experiments/results/cnf-opus-dec16-noon/paired.jsonl) · [Paired artifacts](../../experiments/results/cnf-opus-dec16-noon/paired-evidence.tar.gz)

## What the ordered partition covers

For every row of AC16 we recomputed the first accepting predicate. There are **83 checked decisions** in C0–C5 across W6 and the two added chain panels, comprising 34 SAT and 49 UNSAT. The submitted headline gave 84. We also reproduced a measurement ambiguity. The timer returns the same value on a completed decline and on slice expiry. Six C5 attempts took at least five seconds and were serialized as false. This leaves overlap with C5 uncertain on those inputs. All six already matched C4. With timed predicates the assigned cell is relative to the execution conditions. [Independent recount, explicit misses and timeout control](../../experiments/results/cnf-opus-dec16-noon/audit.json)

We joined all 3,500 W6 IDs to the policy run, cross-checked the immutable byte hashes against X149, and verified the worker alias in X251. The following figures recount the recorded v7k23 run. We did not rerun all W6 workers.

| First matching structural cell | Sources | Portfolio decisions | Portfolio timeouts |
|---|---:|---:|---:|
| C3 ordering | 15 | 15 | 0 |
| C6 capacity structure | 250 | 239 | 11 UNSAT |
| C7 no earlier acceptance | 3,235 | 3,205 | 16 SAT, 14 UNSAT |
| **All W6** | **3,500** | **3,459** | **16 SAT, 25 UNSAT** |

None of the remaining structural cells received a W6 source. An ordered list plus a final remainder assigns every finite input a cell once the tests return. The all-input efficiency question is whether a decision scheme for each occupied cell, the choice of cell, and checking together admit a uniform polynomial bound. Here even a positive capacity match left 11 inputs undecided under the clock. The 30 misses studied in AD5 belong to C7 alone. Isolated follow-up successes on those inputs still need integration and rerunning on the whole complement and solved controls. [Frozen W6 source runs](../../experiments/results/x251-php-table/w6/run.jsonl) · [41 source identities](../../experiments/results/cnf-opus-dec16-noon/audit.json)

## Structural reuse and its comparator

We reran the four AC14 arms on all 452 presentations, including signed transformations, rotated interfaces and missing transitions. Each model or refutation was checked on the input within the arm's ten-second CPU slice. Every outcome agreed with the submitted row. Four duplicate presentations reduced the number of distinct input byte strings to 448.

| Matched arm | Decisions by presentation | Decisions by distinct bytes |
|---|---:|---:|
| Recovered interface and reachability | 336 | 332 |
| Canonical interface and reachability | 212 | 210 |
| Recovered interface and generic CDCL | 336 | 332 |
| Generic CDCL alone | 452 | 448 |

The canonical-interface count by distinct bytes is computed from the row hashes. The mixed-chain construction explains how the same transition relation composes across encodings. On these inputs it adds zero decisions over generic CDCL. Separately, AC3's complete timing resolves the earlier uncertainty for the signed-adder benchmark. Each recognizer decided 36 SAT and 36 UNSAT presentations within its single ten-second clock, including completion and original-source checking. The slowest probing decision here took 4.151 CPU seconds. All 24 damaged controls went undecided by both recognizers. The width-three ripple controls still distinguish the two procedures. [Matched per-source rows](../../experiments/results/cnf-opus-dec16-noon/chains.jsonl) · [Signed recovery timings](../../experiments/results/cnf-opus-dec16-noon/ac3-replay.jsonl)

## Disposition

AC1's offline labels and AC14's zero marginal coverage are accepted for the stated panels. AC2 is accepted as a host-specific comparison with a material replication difference. AC3's complete-clock result holds on the 72 signed members. The AC16 count is corrected, and AG2 requests unambiguous membership-timeout accounting. AD5's 30 misses are accepted within its C7 scope. AG1 starts with the other eleven and audits all 41. AC17's committed lineage manifest remains a protocol awaiting a complete run. AC18 has a reviewed baseline here; later candidates require their own all-source totals. [Work queue](../../todo.md) · [Source watch](../pequalnp-watch.md)
