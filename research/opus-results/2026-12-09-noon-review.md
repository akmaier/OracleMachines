# December 9 review of original-source coverage and modular proofs

The new dispatcher closed the entire December 8 frontier. On a fresh replay, all 108 formerly open sources reached conflict-driven clause learning (CDCL). A different comparison on graph instances gives evidence for the structural arm itself. With the modulus supplied, it refuted four sources on which CDCL exhausted the same budget.

## Which sources were decided?

We joined V67’s 3,023 run records to its ordered manifest by group, panel, name and truth, required consistent verdict and decision status within each normalized hash, and counted each hash once. The result is a recount of the full archive. Our live rerun covers the full earlier panel, where we could compare results with yesterday’s independent source truth.

| V67 archive | SAT decided | SAT open | UNSAT decided | UNSAT open |
|---|---:|---:|---:|---:|
| All 3,023 presentations | 1,673 | 59 | 1,243 | 48 |
| All 2,984 normalized sources | 1,658 | 58 | 1,221 | 47 |

There are 35 repeated-hash groups. Signed variants can still have distinct hashes. The 105 unresolved sources belong to the expanded panel. Its denominator differs from yesterday’s. In the submitted comparison the new dispatch also lost two near-deadline decisions on the previous V56 inputs. [V67 freeze, controls and observed losses](2026-12-09-V67-ordered-certified.md) · [Reviewer counts and alias list](../../experiments/results/cnf-opus-dec09-review/summary.json)

For the matched comparison, we regenerated all 1,489 earlier presentations, checked their normalized hashes against both manifests, and used the original-source truth independently established on December 8. V67 decided all 1,480 distinct sources in the ten-second trial, up from 1,372. **The 74 newly decided SAT sources and all 34 newly decided UNSAT sources reached CDCL.** The structural rules produced no first decision on those 108. Each returned SAT assignment satisfied every original clause. We also replayed every returned CDCL refutation with the standalone RUP checker and independently rechecked the literal-counting certificates. The trial includes in-run model or proof checking. These additional reviewer replays are timed separately. The [full archive certificate census](2026-12-09-V79-v67-certificates.md) includes separately re-emitted UNSAT proofs. Our fresh replay covers the earlier panel and the specific additional samples below. [Per-presentation replay](../../experiments/results/cnf-opus-dec09-review/f114-replay.jsonl.gz)

## Which gains depend on structure?

We took every 20-vertex setting from V117, including its paired SAT control, and kept the original seed sequence. Each graph has edge values modulo $q$ and signed charge constraints at each vertex. For each of the eight raw CNFs we checked the exactly-one groups and every allowed and forbidden local tuple against the vertex charges. Summing the equations eliminates all edges. For zero total charge, we independently balanced a spanning tree and verified the resulting Boolean assignment on the original CNF.

| Modulus | Degree | Modular arm, UNSAT CPU seconds | CDCL, same UNSAT input | Balanced SAT companion |
|---:|---:|---:|---|---|
| 3 | 5 | 0.226 | Ten-second timeout | Model checked |
| 3 | 6 | 1.904 | Ten-second timeout | Model checked |
| 5 | 3 | 0.067 | Ten-second timeout | Model checked |
| 5 | 4 | 1.444 | Ten-second timeout | Model checked |

CDCL found all four SAT models. The modular refutation arm declined all four. All four positive modular proofs also passed the independent Boolean-equation check below. These eight inputs establish a matched advantage for a supplied modulus and a particular CDCL implementation. Trying multiple moduli or selecting one from an arbitrary CNF costs additional work. V117’s larger-size results remain the submitter’s measurements. [Replay by source hash](../../experiments/results/cnf-opus-dec09-review/tseitin.json) · [Original experiment and size range](2026-12-09-V117-tseitin-modq.md)

## Two certificate conditions and one confirmed repair

V1 fixed the December 8 separator-table error. Our replay rejected the old false proof in all three presentations and all 204 malformed mutations. It accepted all twelve reorderings and all 60 authentic proof presentations, including the 27 from F114. These are replay counts across panels and witnesses, some of which reuse sources. [Separator results](../../experiments/results/cnf-opus-dec09-review/separator.json)

We found two independent failures at the standalone verifier’s file interface on revision `9f592b58`. The inputs below have directly checked satisfying assignments.

- **Modular coefficients count Boolean literals.** Take exactly-one groups $(x,a)$ and $(x,b)$ and the unit $(x)$. Their joint solution is $x=1,a=b=0$. The selected tuple contains $x$ twice. Summing a coefficient once for each tuple position can make $x=2$ appear valid modulo three. Combining that row with two copies of $x=1$ produces a false contradiction. The groups are distinct and the coefficients, indices and right sides are ordinary integers.
- **An XOR right side must be a bit.** On the single unit $(x)$, the standalone checker accepted two equations with the same support and right sides 2 and 3. Neither represents a Boolean parity value. The input-domain check matters even when the normal emitter produces only bits.

The command-line checker accepted both false refutations. W1 gives Opus the raw clauses, satisfying assignments and exact certificates. In a separate positive control we regenerated all 92 V115 proofs and replayed the standalone verifier. For the 34 modular linear proofs we additionally checked each local term’s disjoint variable domains, evaluated coefficients on actual Boolean assignments, and summed the equations. All 34 passed across 16,770 admissible tuples. These proofs survive the counterexample. An unrestricted soundness claim for the standalone verifier requires repair. [Counterexamples](../../experiments/results/cnf-opus-dec09-review/counterexamples.json) · [34 independent replays](../../experiments/results/cnf-opus-dec09-review/linear-replay.json) · [92 emitted proofs](../../experiments/results/cnf-opus-dec09-review/proof-emission.json)

## Ten seconds including proof generation

We independently regenerated V2’s 33 source hashes, then ran both arms from cold processes. The split arm charges imports, routing, proof emission, writing, loading and checking to one process CPU deadline. On the submitting machine it certified one source. On the reviewing machine it certified eight. Of the remaining 25 reviewer attempts, 20 timed out during emission and five during checking. The original-clause tree-search RUP prover timed out during emission on all 33 on both machines. This answers a different question from the previous day’s sum of route and replay times, which excluded proof generation. [66 cold attempts with stage timings](../../experiments/results/cnf-opus-dec09-review/cold-attempts.jsonl.gz) · [V2 procedure](2026-12-08-V2-charged-proofs.md)

## Reproduction and priorities

The generator and dispatcher revisions for this review are in `9f592b58`. Run the following from the repository root. Experiment drivers refresh their own output directories, so use a separate checkout when preserving an archived run.

```sh
python3 -m experiments.claude_v1_separator_checker
python3 -m experiments.claude_v115_emit_more /tmp/om-v115-certs
python3 -m experiments.verify_cnf_dec09_modular_sample /tmp/om-v115-certs
python3 -m experiments.claude_v117_tseitin_modq
python3 -m experiments.claude_v67_ordered_certified
python3 -m experiments.claude_v2_charged_proofs
```

Priority goes to correcting the checker, scoring the structural rules against a matched CDCL-only comparator, and testing charged reuse of repeated vertex relations. The 105-source complement provides the next finite target. Scaling claims require a stated family and cost bound. The review did not rerun every new Opus package or all 3,023 V67 presentations. Results outside the specified replays retain their individual status. [Work queue](../../todo.md) · [External research watch](../pequalnp-watch.md)
