# AL5 — complement audit: the linear rule decides all 120 XOR-chain sources and declines all 46 others in at most 2 ms

Task (todo.md AL5): AK2's linear rule, as a union route, fires only on XOR-chain sources.

- On AD4's 72 and AK2's 48 sources it should decide all of them.
- On AH4, AI4, AJ4, AK4 and AK12's 46 sources it should decline in under 0.1 s each, with no changed decision there.

**Verdict: confirmed.**

| Sources | Result |
|---|---|
| 120 XOR-chain sources (AD4 + AK2) | all decided correctly: 60 UNSAT with v14 certificates, 60 SAT with checked models; 0 wrong; at most 4.1 s |
| 46 other blinded sources (5 families) | the route never fires; every decline takes at most 2 ms |

A decline leaves the union's own decision untouched, so nothing changes there.

## Protocol

All code is in `experiments/claude_al5_linear_route_audit.py`, frozen at the AL5 in-progress commit.

- **Route:** AK2's frozen rule (`recognize` + `decide` + the v14 check or model evaluation) in one 10 s CPU slice (`AK2.arm('linear', ..)`).
- **XOR-chain sources:** AD4's 72 (s = 4–16, d = 2–6) and AK2's 48 (s = 20–32, d = 8–12), regenerated with their frozen builds, under signed permutations.
- **Other families:** 46 sources regenerated from their own modules and blinding seeds. Every sha256 equals its manifest entry.

  | Family | Problem | Sources |
  |---|---|---|
  | AH4 | Mycielski colouring | 8 |
  | AI4 | van der Waerden | 12 |
  | AJ4 | van der Waerden | 6 |
  | AK4 | queens colouring | 8 |
  | AK12 | graceful cycles | 12 |

Load average was about 20–21.

## Results

Results are in `experiments/results/al5-linear-route-audit/` (`run.json`, `run.jsonl`).

| sources | count | route outcome | CPU |
|---|---|---|---|
| AD4 UNSAT / SAT | 36 / 36 | 36 UNSAT + 36 SAT, all correct | ≤ 0.31 s (6.5 s in all) |
| AK2 UNSAT / SAT | 24 / 24 | 24 UNSAT + 24 SAT, all correct | up to 4.06 s |
| AH4, AI4, AJ4, AK4, AK12 | 46 | 46 declines (reason "units") | ≤ 0.002 s each |

AD4's sources include the 17 on which both V89 CDCL and the union time out (AK5). The route decides each of them.

**Why the declines are so cheap.** The rule's first step requires the source to start with a block of unit clauses fixing x₀, and none of the other families has unit clauses. A sharper audit would include non-chain sources that do have units; none of the five families here does.

## Conclusion

AL5 is **confirmed**. As a union member, the linear rule:

- decides all 120 XOR-chain sources (AD4 + AK2), including the 17 the union and CDCL miss;
- declines the 46 sources of five other families in at most 2 ms each.

So it would change no decision outside its family, and would add no measurable cost there.
