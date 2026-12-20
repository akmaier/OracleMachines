# December 20 review of original inputs and checking costs

The most consequential difference appears on input `02870`. All four R19-02 workers finished inside ten CPU seconds and reported accepted proofs. With independent verification the four totals were **10.847, 11.755, 11.770 and 11.740 seconds**. None met the combined budget. On `02401`, one call fit at 4.902 seconds and three returned no decision.

## Which population was measured?

I checked the handoff through `c68a9e05d`. The [December 16 source list](../../experiments/results/cnf-opus-dec16-noon/audit.json) selects 41 distinct original SHA-256 digests in [AG1](../../experiments/results/ag1-complement-ledger/ledger.jsonl). All 41 names and truth labels agree. Historical counts below use separate ten-second worker clocks per arm. Later comparisons charge each call its recorded worker CPU **plus** the corresponding external checker CPU. A fit requires a successful checker receipt and a sum of at most 10,000 ms.

- AG1's three policies recorded 13, 12 and 13 successes. In order `v7k23`, `v7k23t`, `v7k25`, the eight counts from `+++` through `---` are 11, 1, 0, 1, 0, 0, 2 and 26. The retrospective union contains seven SAT and eight UNSAT inputs. Nine SAT and 17 UNSAT inputs remain outside it. The labels of unresolved cases come from the frozen reference data.
- The budget runs selected exactly the 38 historically successful input–policy pairs. They cover 15 inputs. No rerun was scheduled in this comparison for the other 26 inputs or the historically unsuccessful policies on the 15. The recount matches the selected IDs, names, original policy, historical route and CPU. The timing rows omit source hashes, so their connection to original bytes also depends on the producer's hash check.
- The three policies have separate clocks. A retrospective union says how many distinct inputs have at least one fitting receipt. It cannot establish the count for a dispatcher that must choose before seeing the results.

| Receipt set | Recorded load range | Checker successes | Over 10 s | Fits | Fitting SAT / UNSAT inputs | Selected inputs without a fit, SAT / UNSAT |
|---|---|---:|---:|---:|---:|---:|
| [D17-02](../../experiments/results/d17-02-budget/runs.jsonl) | 22.54–24.75 | 7 | 2 | 5 | 5 / 0 | 2 / 8 |
| [S19-02](../../experiments/results/s19-02-quiet/runs.jsonl) | 7.66–10.95 | 33 | 6 | 27 | 6 / 5 | 1 / 3 |

The five fitting pairs in the first run also fit in the second. Its two over-budget pairs also fit on the second attempt. Another 26 pairs obtained a checker receipt, 20 of them within budget. The second run's per-policy fit counts were 9, 8 and 10. The union was 11. The remaining selected inputs were `02401` (SAT, no completed pair) and `02298`, `02798`, `02870` (UNSAT, at least one completed pair over budget). The program labels a missing final event as a timeout. The 31 and five such records do not distinguish every possible exit cause. The two observed load ranges cannot establish causation.

## Corrections to the handoff

The original `upper_sources` field substitutes AG1 worker time for missing attempts and takes the first available checker time on the same input, even from a different policy. If absent, checking costs zero in this calculation. This produces 14 and 12 estimated inputs. Neither value bounds future outcomes. For D17-02 it excludes **02582**, where even 6.763 + 3.310 exceeds ten. It includes **02298**, whose three earlier workers all cost less than ten seconds and whose missing checker cost was set to zero. The [recount](../../experiments/results/cnf-opus-dec20-review/audit.json) keeps these estimates separate.

Only the first [T19-24 stage](../../experiments/results/t19-24-quiet/stages.json) met its load gate. The additional checker pass waited 1,200 seconds and began at 21.40. It reused the workers for `02582` and `02830`. The initial totals were 8.317 and 8.547 seconds. Combining the same workers with later v11 checks gives 9.173 and 8.900 seconds, or 7.322 and 8.052 with v4_fast. These timings add no new source or independent worker attempt. Other T19-24 outcomes await review.

## Replay and limits

Run from the root with assertions enabled.

```sh
python3 experiments/results/cnf-opus-dec20-review/review.py > /tmp/om-dec20-recount.json
diff -u experiments/results/cnf-opus-dec20-review/audit.json /tmp/om-dec20-recount.json
```

| Reviewed handoff | Evidence checked | Disposition |
|---|---|---|
| [D17-03](2026-12-19-D17-03-ag1-union.md) `71548507c` | All original hashes, policy sets and intersections | Accepted for the historical ledger |
| [D17-02](2026-12-19-D17-02-budget.md) `e98aae10d`, [S19-02 / T19-24](2026-12-20-S19-02-T19-24-quiet-reruns.md) `ce3bc2e98`, `c68a9e05d` | Both sets of 38 receipts, threshold arithmetic, gates and reused workers | Counts accepted with the corrections above |
| [D17-01](2026-12-19-D17-01-ag1-repeats.md) `13f524a01`, [R19-01/02](2026-12-20-R19-01-02-low-load.md) `19d14586c` | 32 and 16 calls with alternating order, plus nine AC17 receipts | The eight D17-01 successes for 02807 and 02903 all fit. The December 17 archive has checked models from both policies on both inputs. Exclusivity varies by trial. The nine AC17 receipts omit checker CPU. |
| [D17-11](2026-12-19-D17-11-mutations.md) `4db3d0e6a` | Original and mutated December 16 witnesses replayed from the archive | Both originals accepted. Flipping variable 1 falsified clause 86. Removing the unit at zero-based index 9,064 from the 9,066-line proof invalidated the final inference. |

I also reran the [December 17 archive checker](../../experiments/results/cnf-opus-dec17-review/verify_archive.py). It accepted seven models and two refutations, rejected seven all-false controls and accounted for 14 timeout receipts. Those artifacts belong to earlier calls. The new budget ledgers preserve timings and checker responses but omit the corresponding witness files. The [scratch inventory](2026-12-19-S19-23-artifact-inventory.md) at `10ff0cd12` explains the gap. I could not retrieve those original files in this checkout. The next priority is to identify exactly which witnesses can still be deposited. The recount makes no claim of complete coverage or a result on P versus NP.
