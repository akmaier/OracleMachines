"""W51: negative control for sequential candidate budgeting.

W39 / W45's premise: the first candidate modulus (most common occurrence
count) is usually right. Construction: a real UNSAT Count_5 (V109's
generator, Sinz at-most-one, n = 51) plus a SATISFIABLE decoy Count_3 on
fresh variables (n' elements, 2n' random 3-blocks containing a planted
partition, 3 | n'), so that 3 is the most common occurrence count and its
elimination over the decoy's groups is long but fails. n' = 0 (control),
150, 300, 600; original and renamed. Arms: W39's blind step (closure
pre-pass) under 'equal' and 'sequential', alone, inside a 4 s slice (the
route's) in a 10 CPU s trial(). Reported: decided, CPU, candidate order.

Run from the repository root: python3 -m experiments.claude_w51_sequential_control
Written by Opus (Claude Opus 5.5) for todo.md task W51.
"""
import json
from pathlib import Path
import random

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v101_count3 as V101
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.claude_w39_candidate_budget as W39

OUT = Path('experiments/results/w51-sequential-control')


def decoy(rng, n, offset):
    perm = rng.sample(range(n), n)
    blocks = {tuple(sorted(perm[i:i + 3])) for i in range(0, n, 3)}
    while len(blocks) < 2 * n:
        blocks.add(tuple(sorted(rng.sample(range(n), 3))))
    raw = V101.count_cnf(n, sorted(blocks))
    return [tuple((abs(l) + offset) * (1 if l > 0 else -1) for l in c) for c in raw]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2051)
    real = [tuple(c) for c in V109.instance(rng, 51, 5, 'sinz', 0, False)]
    top = max(abs(l) for c in real for l in c)
    rows = []
    for nd in (0, 150, 300, 600):
        raw = real + (decoy(rng, nd, top) if nd else [])
        for p, cnf in (('original', raw), ('renamed', V88.rename(raw, f'w51:{nd}'))):
            gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + W16.closure_groups(cnf)))
            row = dict(decoy_n=nd, presentation=p, clauses=len(cnf),
                       candidates=W8b.modq_candidates([g for g in gs if len(g) >= 2]))
            for pol in ('equal', 'sequential'):
                step = W39.make_step(pol)

                def r(raw, work, step=step):
                    res = V93.run_slice(lambda: step(raw, work), 4.0)
                    return res if res is not None else (None, None)
                t = V89.safe_trial(cnf, False, r)
                row[pol] = t['answer'] is not None
                row[f'{pol}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{pol}_q'] = next((k for k in t['work'] if k.startswith('w39_q')), None)
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
