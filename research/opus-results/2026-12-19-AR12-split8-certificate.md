# AR12 — the 8-position Golomb m = 10 split as a certificate: 256 cases, 118,690 lines; checking is cheaper than for 6 positions (v3 751 s vs 1,098 s)

Task (todo.md AR12, an AQ11 follow-up): the 8-position Golomb m = 10 split as a v3 certificate. Compare its total lines
and v3 check CPU against AP2's 6-position certificate (1,092 s), to measure whether more cases make the check more
expensive.

**Verdict: answered. More cases make the check cheaper, not more expensive.**

| | 6 positions (64 cases) | 8 positions (256 cases) |
|---|---|---|
| proof lines | 118,067 | 118,690 |
| solve CPU | 336.3 s | 267.7 s |
| v3 check | ACCEPT, 1,098.3 s | **ACCEPT, 750.9 s** |
| v15 check (AR7) | ACCEPT, 608.1 s | ACCEPT, 465.4 s |

Both certificates come from the same run, `experiments/claude_ar7_split_v15.py`, under the same load (about 25–26). Results are in `experiments/results/ar7-split-v15/run.json`.

**Why.** The total number of lines is almost the same. The two extra split positions put more units on each case, so each line's propagation starts from a more assigned state. That shortens the work per line by more than the extra per-case normalisation costs, even in v3, which re-normalises the 33k-clause source 256 times.

## Conclusion

AR12 is **answered**. Under AQ11's 8-position split, the certificate is as long as under 6 positions (118.7k vs 118.1k lines), and it is cheaper to check: v3 is 32% faster, v15 23% faster. Together with AQ11's lower solve time, that makes the wider split better on both counts, which corrects AQ11's guess that v3's per-case cost would favour the narrower split.
