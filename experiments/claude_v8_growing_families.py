"""V8: where F114's finite collection of routers stops covering a growing family.

Quantified over: F114's frozen route (claude_f114_union.route: c3 -> r6
parity -> f3 mixed -> R1 separator / group step (order by R1's largest
component) -> cycle-repair router, F110 split at cap 3,072) under trial()'s
10 CPU-second ITIMER_PROF budget. Each input ends in one of
  decided   -- verdict checked against Z3 truth (and the model on the source);
  declined  -- every step returned None before the budget: non-recognition;
  budget    -- the budget fired inside a step: a timeout, not a proof of
               non-recognition.
Truth: Z3 on the original clauses, except Tseitin and PHP, which are UNSAT by
construction (Z3 does not finish Tseitin at 100 vertices).
Families (size parameter in brackets; width is the structural parameter):
  * php[n]        -- pigeonhole PHP(n+1, n), n = 2..9: width grows with size;
  * tseitin[v]    -- Tseitin parity on a random 3-regular graph with odd
                     total charge, v = 6..40 vertices, then 60..300 from a
                     second seed stream (UNSAT);
  * chain_len[k]  -- V3's separator chain, blocks of 10 private variables,
                     separator width 2, ratio 4.4, k = 2..64 blocks: width
                     fixed, size grows;
  * chain_wide[s] -- 4 blocks, separator width s = 2..10: width grows,
                     size grows slowly;
  * random[n]     -- uniform 3-CNF at ratio 4.26, n = 20..140, 3 seeds.
For each family the first size whose input is not decided is reported, with
its kind (declined / budget).

Run from the repository root: python3 -m experiments.claude_v8_growing_families
Written by Opus (Claude Opus 5.5) for todo.md task V8.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random

import experiments.claude_f114_union as F114
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import clause, php
from experiments.measure_cnf_one_bit_bounds import oracle
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v8-growing-families')
SEED = 20261209


def tseitin(rng, v):
    """Random 3-regular multigraph-free graph by pairing; odd charge on vertex 0 only."""
    while True:
        stubs = [x for x in range(v) for _ in range(3)]
        rng.shuffle(stubs)
        edges = [tuple(sorted(stubs[i:i + 2])) for i in range(0, len(stubs), 2)]
        if all(a != b for a, b in edges) and len(set(edges)) == len(edges):
            break
    raw = []
    for x in range(v):
        inc = [i + 1 for i, e in enumerate(edges) if x in e]
        parity = 1 if x == 0 else 0
        for signs in range(1 << len(inc)):
            neg = [(signs >> j) & 1 for j in range(len(inc))]
            # forbid assignments with the wrong parity: clause falsified exactly by that assignment
            if sum(neg) % 2 != parity:
                raw.append(tuple(-e if b else e for e, b in zip(inc, neg)))
    return raw


def chain(rng, k, s, r=4.4, m=10):
    nxt = iter(range(1, 10 ** 6))
    shared = [[next(nxt) for _ in range(s)] for _ in range(k - 1)]
    raw = []
    for i in range(k):
        vs = [next(nxt) for _ in range(m)] + (shared[i - 1] if i else []) + (shared[i] if i < k - 1 else [])
        raw += [clause(rng, vs) for _ in range(round(r * len(vs)))]
    return raw


def inputs():
    rng = random.Random(SEED)
    out = []
    out += [('php', n, 0, php(n + 1, n)) for n in range(2, 10)]
    out += [('tseitin', v, 0, tseitin(rng, v)) for v in (6, 8, 10, 12, 16, 20, 24, 30, 40)]
    out += [('chain_len', k, s, chain(rng, k, 2)) for k in (2, 4, 8, 16, 32, 64) for s in range(3)]
    out += [('chain_wide', w, s, chain(rng, 4, w)) for w in (2, 3, 4, 6, 8, 10) for s in range(3)]
    out += [('random', n, s, [clause(rng, list(range(1, n + 1))) for _ in range(round(4.26 * n))])
            for n in (20, 40, 60, 80, 100, 140) for s in range(3)]
    rng2 = random.Random(SEED + 1)             # extension; separate stream keeps the inputs above unchanged
    out += [('tseitin', v, 0, tseitin(rng2, v)) for v in (60, 80, 100, 140, 200, 300)]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, size, seed, raw in inputs():
            raw = [tuple(c) for c in raw]
            cnf = R.physical_normalize(raw, Counter())
            # Tseitin with odd total charge and PHP(n+1, n) are UNSAT by construction (summing all parity
            # constraints gives 0 = 1; n+1 pigeons in n holes); Z3 is exponential on large Tseitin.
            truth = False if fam in ('tseitin', 'php') else oracle(cnf)
            t = trial(raw, truth, F114.route, cutoff=True)
            step = next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
            row = dict(family=fam, size=size, seed=seed, variables=len({abs(l) for c in raw for l in c}),
                       clauses=len(raw), truth=truth, status=t['status'], step=step, cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    summary = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam]
        g.sort(key=lambda r: (r['size'], r['seed']))
        first = next((r for r in g if r['status'] != 'decided'), None)
        summary[fam] = dict(inputs=len(g), statuses=dict(Counter(r['status'] for r in g)),
                            steps=dict(Counter(r['step'] for r in g if r['status'] == 'decided')),
                            first_not_decided=None if first is None else
                            {k: first[k] for k in ('size', 'seed', 'variables', 'clauses', 'truth', 'status', 'cpu')},
                            decided_after_first_failure=sum(r['status'] == 'decided' for r in g
                                                            if first and r['size'] > first['size']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
