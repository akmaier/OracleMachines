# AN2 — graceful K6: no checked refutation within 60 s; plain CDCL needs over 300 s, while the vertex-sorted residual falls in 0.2 s (unjustified)

Task (todo.md AN2, a checked UNSAT refutation): AM10's K6 has odd degrees, so the parity argument does not apply. It
should be refuted with a checked certificate within 60 s, by CDCL with a RUP proof or by a Golomb-ruler argument (no
perfect 6-mark ruler) as v13 definitions.

**Verdict: refuted as stated.** Neither route produced a checked certificate within 60 s.

| Probe | Result | Certificate? |
|---|---|---|
| Plain V89 CDCL on AM10's K6 source (7,746 clauses) | **no refutation within 300 s** | no |
| V89 with the vertices' labels forced into increasing order | **UNSAT in 0.2 s** | no: that predicate is unjustified |

**Why sorting is allowed, and why it was not certified.** K6 is vertex-transitive, so every graceful labelling has a sorted relabelling, and the sorted residual is nearly trivial. The symmetry itself is what makes K6 hard for plain CDCL.

A checked certificate would need that sort justified in extension variables:

1. define the sorted labels z(i, a), "the i-th smallest used label is a", through counters over r(a) = OR_v x(v, a);
2. define the sorted pairs' difference indicators;
3. re-derive the graceful constraints over them, linking each sorted pair's difference to the original edge labels.

That construction is polynomial but substantial, and was not built in this round. Equivalently, it is the "no perfect 6-mark Golomb ruler" argument with the vertex symmetry quotiented out.

## Measurements (`experiments/claude_an2_k6_graceful.py`)

| arm | result | CPU |
|---|---|---|
| plain V89 (cap 300 s) | timeout | 300.7 s (module rerun: timeout at 300.4 s) |
| V89 + "labels increasing" (680 predicate clauses; cap 120 s) | UNSAT | 0.2 s (module rerun: 0.32 s) |

These are the pilot measurements at load about 24. The module reproduced them in `experiments/results/an2-k6-graceful/run.json`.

## Conclusion

AN2 is **refuted** as stated. Graceful K6 has no checked refutation within 60 s by plain CDCL (over 300 s).

The vertex-symmetry-broken residual is trivial (0.2 s). So the missing piece is the extended-resolution justification of sorting the vertex labels: a feasible but unbuilt certificate. The natural follow-up row is to build that sorted-relabelling certificate for K_n.
