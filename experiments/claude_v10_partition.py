"""V10: the dispatch partition of F114 and an exhaustive census of its complement at small bounds.

Partition (dispatch order; each cell = decided by that step after every
earlier step declined, within the 10 CPU-second trial() budget):
  c3, r6_parity, f3_mixed, r1_separator / f16_split / f7_states (order set
  by R1's largest component), cycle_repair_router; complement = declined
  (no step recognises) or budget (a step was still running at 10 s).
Membership test for every cell: run claude_f114_union.route through trial()
and read the step counter it records; the cells are disjoint by
construction because the route returns at the first decision.

Census: every set of k distinct non-tautological clauses of width 1-3 over
n variables (k >= 1; every variable need not occur): n = 1..4 with k <= 4
and n = 5 with k <= 3. Truth by truth table. Beyond the census, a seeded sample of 100
uniform random 3-CNF per (n, ratio), n = 5..20, ratio 3.5 / 4.26 / 5.0, looks
for the smallest complement member (truth by truth table). The
census answers "does the union decide every CNF within these bounds?"
exhaustively; outside the bounds the evidence is V3/V8's samples.

Run from the repository root: python3 -m experiments.claude_v10_partition
Written by Opus (Claude Opus 5.5) for todo.md task V10.
"""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import time

import experiments.claude_f114_union as F114
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v10-partition')
BOUNDS = ((1, 4), (2, 4), (3, 4), (4, 4), (5, 3))
SAMPLE = [(n, ratio) for n in range(5, 21) for ratio in (3.5, 4.26, 5.0)]   # 100 random 3-CNF each


def clauses(n):
    out = []
    for w in (1, 2, 3):
        for vs in combinations(range(1, n + 1), w):
            for s in product((1, -1), repeat=w):
                out.append(tuple(a * b for a, b in zip(s, vs)))
    return out


def sat(F, n):
    return any(all(any(a[abs(l) - 1] == (l > 0) for l in c) for c in F) for a in product((False, True), repeat=n))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cells, complement, per_bound = Counter(), [], {}
    t0 = time.process_time()
    for n, kmax in BOUNDS:
        cl = clauses(n)
        b = Counter()
        for k in range(1, kmax + 1):
            for F in combinations(cl, k):
                truth = sat(F, n)
                t = trial(list(F), truth, F114.route, cutoff=True)
                step = next((s[5:] for s in t['work'] if s.startswith('step_') and not s.startswith('step_detail')),
                            None)
                cell = step if t['answer'] is not None else f'complement:{t["status"]}'
                b[cell] += 1
                b[f'{"SAT" if truth else "UNSAT"}|{"decided" if t["answer"] is not None else "not"}'] += 1
                if t['answer'] is None:
                    complement.append(dict(n=n, clauses=[list(c) for c in F], truth=truth, status=t['status'],
                                           cpu=round(t['cpu_seconds'], 4)))
        per_bound[f'n{n}_k<={kmax}'] = dict(b)
        cells.update(b)
        print(json.dumps({f'n{n}_k<={kmax}': dict(b)}), flush=True)
    import random
    rng = random.Random(20261208)
    for n, ratio in SAMPLE:
        b = Counter()
        for _ in range(100):
            F = [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3))
                 for _ in range(round(ratio * n))]
            truth = sat(F, n)
            t = trial(F, truth, F114.route, cutoff=True)
            b['decided' if t['answer'] is not None else t['status']] += 1
            if t['answer'] is None:
                complement.append(dict(n=n, clauses=[list(c) for c in F], truth=truth, status=t['status'],
                                       cpu=round(t['cpu_seconds'], 4), sample=f'random_{ratio}'))
        per_bound[f'sample_n{n}_r{ratio}'] = dict(b)
        print(json.dumps({f'sample_n{n}_r{ratio}': dict(b)}), flush=True)
    complement.sort(key=lambda r: (sum(map(len, r['clauses'])), r['n'], r['clauses']))
    out = dict(bounds=BOUNDS, per_bound=per_bound, cells=dict(cells), complement_count=len(complement),
               cheapest_complement=complement[:10], cpu=round(time.process_time() - t0, 1))
    (OUT / 'run.json').write_text(json.dumps(dict(out, complement=complement), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
