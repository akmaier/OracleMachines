# V20-22 — the union's own family construction already finds the pigeon / hole split of all 11 weighted-pigeonhole C6 misses, the 64-hole sinz / totalizer / bubble / commander / order / adder encodings included. Unclocked, it certifies 11 / 11 (3.2–137 s, all v4_fast ACCEPT). They are misses only because of the 10 s clock

Task (todo.md V20-22): can a relaxed at-most-one / at-most-k detector find the pigeon / hole split of U19-13's 64-hole sinz, totalizer and commander encodings, where U19-13 reported "no structure"? Report the detector, the split per source or the reason, and an AG9-style certificate where found.

## What U19-13's "no structure" meant

The decline reasons came from AG1's isolated recognisers: matching, totalizer, Hall. The union's own structure stages were not run unclocked there. In today's low-load rerun (S19-02), v7k23's `family_shape` and `construct` stages certified 4 of these sources within 10 s: 02582, 02798, 02830, 02870.

## Method (`experiments/claude_v20_22_family_unclocked.py`, frozen before the run in `2be9c000d`)

For each of U19-13's 12 misses (W6 original bytes), in its own process:

1. **Detector.** `X60.holes_of` (pigeons = the family clauses, holes = the recovered at-most-k groups with their local auxiliary encodings).
2. **Construction.** `X208.construct_f(cnf, 'tree', allow_cdcl=True)`, the family classifier with a per-class CDCL fallback, which v7k23's family_shape / construct stages use. It runs under a 300 s CPU slice instead of the union's clock.
3. **Check.** The `capacity_hall` certificate (oracle-cert-4) is checked by `verify_certificate_v4_fast.py` in a separate process.

Load was about 24.

## Results

| Source | Name | Pigeons / holes / k | Construction | v4_fast |
|---|---|---|---|---|
| 02498 | wphp_3_8 | 25 / 8 / 3 | 9.8 s | ACCEPT (6.3 s) |
| 02502 | wphp_4_5 | 21 / 5 / 4 | 39.6 s | ACCEPT (27.6 s) |
| 02582 | wphp_sinz_5_64 | 321 / 64 / 5 | 3.9 s | ACCEPT (1.6 s) |
| 02630 | wphp_totalizer_5_64 | 321 / 64 / 5 | 18.7 s | ACCEPT (2.7 s) |
| 02798 | wphp_bubble_3_64 | 193 / 64 / 3 | 11.4 s | ACCEPT (4.0 s) |
| 02806 | wphp_bubble_4_64 | 257 / 64 / 4 | 83.3 s | ACCEPT (33.3 s) |
| 02830 | wphp_commander_3_64 | 193 / 64 / 3 | 8.2 s | ACCEPT (2.8 s) |
| 02838 | wphp_commander_4_64 | 257 / 64 / 4 | 22.6 s | ACCEPT (7.9 s) |
| 02870 | wphp_order_4_64 | 257 / 64 / 4 | 3.2 s | ACCEPT (2.2 s) |
| 02894 | wphp_adder_3_64 | 193 / 64 / 3 | 44.1 s | ACCEPT (2.3 s) |
| 02902 | wphp_adder_4_64 | 257 / 64 / 4 | 137.0 s | ACCEPT (3.1 s) |
| 02774 | a240_k3_n0_1_0 (not wphp) | 43 / 3 / 14 | — | declined: IndexError inside construct_f (AG9 certifies it offline) |

**Reading.** `X60.holes_of` recovers the split immediately (k·64 + 1 pigeons, 64 holes) on every 64-hole encoding, whatever the auxiliary network: sinz, totalizer, bubble, commander, order, adder. The work is the per-class proof that each hole's local encoding enforces "at most k", by a family proof or CDCL.

- **Within the union's reach:** sinz, order, commander-3 and bubble-3 need 3–11 s, which explains S19-02's low-load certifications.
- **Out of the clock's reach:** totalizer (18.7 s), commander-4 (22.6 s), the adders (44–137 s), bubble-4 (83 s) and the small wphp_4_5 (39.6 s; its v4 check alone takes 27.6 s).

**Answer: no new detector is needed.** The existing hole detector finds the split of all 64-hole encodings, and the existing construction certifies all 11 wphp misses with checked capacity certificates. They are C6 misses because of time, not recognition.

Two levers follow:

- **Caching the per-class family proofs.** All 64 holes of a source fall into a single class (`classes: 1`), so each source needs one class proof, reused 64 times.
- **A longer offline budget,** as AG9 had.

a240 needs a separate fix: an IndexError in construct_f on a 3-hole structure.

Results: `experiments/results/v20-22-family-unclocked/run.json`.
