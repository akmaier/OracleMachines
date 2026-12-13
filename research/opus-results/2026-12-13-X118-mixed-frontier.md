# X118: every mixed k = 3 instance certifies given time; renamed ones fail the clock in per-class CDCL, whose proofs are 2.5–6× longer than on source order

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X118 (growing-family bound / failing step, after X107 / X113 / X115).

## Setup (`experiments/claude_x118_mixed_frontier.py`)

* **What is measured.** v7e's shape route, the route that certifies the mixes at k = 2, run stage by stage in one cold process per input. The budget is RLIMIT_CPU = 300 s, with each class's CDCL capped at 120 s. The stages:
  1. **holes:** `X60.holes_of`;
  2. **split:** Y2's `artificial_split`;
  3. **order:** X103's first-largest search, only when the split fires;
  4. **classes:** `canon_signed` classes;
  5. **cdcl:** per class, V89 CDCL on the representative's local clauses plus the verifier's tree counter, then X54's trim (as X73's `tree` arm);
  6. **verify:** `verify_certificate_v4`.
* **Inputs:** G1 sinz/adder, G2 order/commander/totalizer and G3 bubble/sinz/commander at k = 3, n = 8, 12, 16, 24. Each comes as its base bytes and as X75's transform at seed 118118. Controls: G1 at k = 2, n = 16, 32.
* **Load.** About 20, 3 jobs.
* **Run:**
  * **command:** `python3 -m experiments.claude_x118_mixed_frontier WORKDIR`;
  * **base:** `be699e02`.
* **Results file:** `run.jsonl` sha256 `b8930b0e…c089`.

## Result: 28 / 28 certificates verified; none rejected or incomplete

| input | base: total CPU | renamed: total CPU | renamed: order | renamed: CDCL + trim | renamed: verify | proof lines, base → renamed |
|---|---|---|---|---|---|---|
| G1 k = 3, n = 8 | 0.24 s | 1.2 s | 0.11 s | 0.72 s | 0.34 s | 453 → 1,291 |
| G1 k = 3, n = 12 | 0.59 s | 4.6 s | 0.32 s | 2.7 s | 1.5 s | 771 → 2,864 |
| G1 k = 3, n = 16 | 0.98 s | 8.2 s | 0.66 s | 4.7 s | 2.6 s | 1,077 → 3,954 |
| G1 k = 3, n = 24 | 2.0 s | **64.5 s** | 1.9 s | **37.6 s** | **24.5 s** | 1,701 → 10,651 |
| G2 k = 3, n = 16 | 1.4 s | 6.4 s | 0.61 s | 3.8 s | 1.9 s | 1,604 → 4,148 |
| G2 k = 3, n = 24 | 2.7 s | **34.0 s** | 1.6 s | **19.7 s** | **12.3 s** | 2,446 → 10,943 |
| G3 k = 3, n = 16 | 1.8 s | 6.7 s | 0.50 s | 4.1 s | 2.0 s | 1,994 → 3,974 |
| G3 k = 3, n = 24 | 3.3 s | **17.8 s** | 1.5 s | **10.6 s** | **5.4 s** | 2,875 → 7,121 |
| G1 k = 2, n = 32 (control) | 1.2 s | 4.4 s | 1.7 s | 1.5 s | 0.82 s | 820 → 1,472 |

The other rows (G2 / G3 at n = 8, 12; G1 k = 2, n = 16) are all below 5 s; see `run.jsonl`.

* **The first stage to pass 10 s cumulative is CDCL** on all three renamed n = 24 inputs. No input passes 10 s in holes, split, order or classes.
* **On base bytes,** the whole route takes 0.2–3.3 s up to n = 24 at k = 3. On renamed bytes it takes 4.6–8.2 s at n = 12–16 and 18–65 s at n = 24.
* **Ordering is not the bottleneck:** at most 1.9 s. The class counts are the same with and without the transform: 2 for G1, 3 for G2 / G3.
* **What grows is the representative's CDCL proof.** After the transform plus canonical ordering, the per-class proofs are 2.5–6.3× longer than on source order at n = 24 (G1 6.3×, G2 4.5×, G3 2.5×). Their CDCL, trim and verification costs all grow with the proof.
  * The largest class at G1 n = 24 (the adder hole, 1,595 local clauses): 9.8 s CDCL, 24.7 s trim, 8,340 lines, against 865 lines on source order.
  * The canonical order fixes the hole's form but not its variable numbering, which stays the transform's random one. V89's decision order breaks ties by variable index, which is a plausible cause. It was not isolated here.
* **The policy fails earlier than this profile suggests.** At n = 16 the renamed route alone takes 6.4–8.2 s, yet v7d / v7e time out there in X113 / X115.
  * The likely cause is the earlier policy slices, the tree slice and construct (5 s each), which run before the shape route.
  * This was not measured by stage inside the policy.

## Consequence

* **The mixed k = 3 frontier is not structural.** Every instance certifies by the shape route, and source-order cost grows gently (n = 8 → 24: 0.24 → 2.0 s for G1).
* **Two levers, each a measurable next step:**
  1. **Renumber each class representative canonically before CDCL.** Map its variables by their colour in the refined partition, solve, and map the proof back. This should restore source-order-like proof lengths if the index-tiebreak explanation is right.
  2. **Route mixed instances to the shape route first.** Instances with several classes, none of them a tree encoding, would then not spend the tree slice and construct first.

## Files

* Code: `experiments/claude_x118_mixed_frontier.py`
* Results: `experiments/results/x118-mixed-frontier/run.jsonl`
