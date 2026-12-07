# D3 — Routing overhead on the paired-renaming bank, on the actual meter

Written by Opus (Claude Opus 5.5), 2026-12-07. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`.
* **Command (~25 min, dominated by bank acquisition and 4 × 72 probes):**
  `python3 -m experiments.claude_d3_dispatch_overhead`
* **Code:** [`experiments/claude_d3_dispatch_overhead.py`](../../experiments/claude_d3_dispatch_overhead.py).

## Setup

* **Queries:** the 72 paired-renaming queries, i.e. 36 archived shuffled
  two-per-row targets plus 36 reshuffled controls, regenerated with
  `measure_cnf_paired_renaming.targets`. That function verifies the archived
  source digests.
* **Limits:** the original 2,000,000 operations and 200,000 live words per
  query.
* **Metering:** the bank probe (`cnf_paired_renaming.probe`) creates its own
  `packed.Meter`. For this experiment only, that class is replaced by a
  subclass that charges each policy's dispatch cost **on the same meter**,
  right after the bank history, through `visit` and `reserve`. Every charge
  is therefore subject to the original limits.
* **Policies:**

  | policy | extra charge before the probe |
  |---|---|
  | **bank-first** | none |
  | **repair-first** | the selector recognizer first: physical normalization plus the layer scan, 2 operations per literal and 1 word per literal for the normalized copy |
  | **dispatch (front / back)** | read clause lengths only, scanning from one end until the first clause wider than 8; 1 operation per clause inspected, 1 word. A wide clause found routes to the bank, otherwise to the selector router. |

## Results on all 72 queries

| policy | verified within both limits | stops | notes |
|---|---:|---|---|
| bank-first | **72 / 72** | none | **identical to the archive on every query**: verdict, work and peak, 72 / 72; max work 1,997,621, max peak 194,677 |
| repair-first | **0 / 72** | **storage on 72 / 72** | the normalized copy alone needs ≥ 373,522 live words with the bank history; inputs hold 308,790–313,748 literals |
| dispatch, front scan | **72 / 72** | none | at most 3,314 clauses inspected; smallest remaining work margin **575** operations |
| dispatch, back scan | **72 / 72** | none | at most 4,151 clauses inspected; smallest margin **218** operations |

**The tightest queries.** These pair the archived spare work, i.e.
2,000,000 minus the archived work, with the clause checks each scan needs
before it finds a wide clause:

| spare work | front scan checks | back scan checks |
|---:|---:|---:|
| 2,379 | 1,804 | 1,655 |
| 2,588 | 176 | 2,370 |
| 3,211 | 1,804 | 1,655 |
| 3,259 | 176 | 2,370 |

**Complete bill for failed recognition (repair-first).** The selector
recognizer must read the whole input before declining (Thu result). Charged
honestly, that is about 0.62 M operations and about 0.31 M words, and it
breaks the storage limit on every query before the probe starts.

## Selector side: the cost of each policy on selector inputs

| input | clauses | bank probe decline (bank-first) | front-scan dispatch |
|---|---:|---|---|
| Monday SAT control | 5,126 | **87 operations** (peak 64,789 words: the bank history) | 5,126 checks, no wide clause → selector router |
| Monday UNSAT control | 7,930 | 87 operations | 7,930 checks |
| paired defects r = 8, SAT | 17,056 | 87 operations | 17,056 checks |
| paired defects r = 8, UNSAT | 26,082 | 87 operations | 26,082 checks |

## Conclusions

* **The smallest dispatch test that stays inside both original limits is
  bank-first itself.** It adds **zero** operations to the 72 bank queries,
  reproducing the archive byte for byte in verdict, work and peak. It costs
  only **87 operations** to decline a selector input. The probe's own first
  step already acts as the dispatcher.
* **A clause-length scan also fits, but narrowly.** The best end, the front,
  leaves at least 575 spare operations; the back leaves only 218. Because the
  clause order is shuffled, these margins depend on the presentation, and
  they are not a robust guarantee.
* **Running the selector recognizer first is ruled out** under the original
  limits: 72 / 72 storage failures.
* **Recommended dispatch order for U1:** bank probe, then selector router,
  then the other portfolios.

## Limits

* The selector-side costs are measured on the probe's meter for comparability.
  The selector router itself has no operation meter, only CPU time.
* The scan margins hold only for these 72 presentations.
