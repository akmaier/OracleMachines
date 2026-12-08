"""F62: nine groups, measurement only.

40 g = 9 inputs from F18's base and F30's cross-table generator (seed
20261217). Under F42's rule every group should have 2 minimal covers, so the
split needs 2^9 = 512 joint covers. F58 projected 7.3-8 s for the group step.
Arms (every verdict checked against the oracle by trial()):
  * group step: F42's group step under F58.hoisted() (F47 + F48 + F52 + F58)
    with split cap 512 and a 60 s CPU limit;
  * production: F59's route with the cap raised from 256 to 512, at the
    ten-second budget.
No freeze.

Run from the repository root: python3 -m experiments.claude_f62_nine_groups
Written by Opus (Claude Opus 5.5) for todo.md task F62.
"""
from collections import Counter
import json
from pathlib import Path
import random
import statistics

import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f58_replay_prefix as F58
import experiments.cnf_two_center_router as R
import experiments.measure_cnf_one_type_repair as T
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle

OUT = Path('experiments/results/claude-f62-nine-groups')
G, SEED, N, CAP = 9, 20261217, 40, 512


def group_step(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = CAP
    try:
        with F58.hoisted():
            return F42.groups_step(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def production(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = CAP
    try:
        with F58.hoisted():
            return F42.variant_route(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    raw0, ports = base(G)
    rows = []
    for n in range(N):
        tset = tables(rng, G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        cnf = R.physical_normalize(raw, Counter())
        truth = oracle(cnf)
        covers = F42.covers(cnf)
        saved = T.CPU_BUDGET
        T.CPU_BUDGET = 60
        try:
            unb = T.trial(raw, truth, group_step, cutoff=True)
        finally:
            T.CPU_BUDGET = saved
        prod = T.trial(raw, truth, production, cutoff=True)
        step = next((k[5:] for k in prod['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        row = dict(name=f'g9_{n}', truth=truth, covers=covers, group_step=unb['status'],
                   group_step_cpu=round(unb['cpu_seconds'], 3), kernels=unb['work']['split_kernels_solved'],
                   production=prod['status'], production_step=step if prod['answer'] is not None else None,
                   production_cpu=round(prod['cpu_seconds'], 3))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{v}|inputs'] += 1
        s[f'{v}|group_step_{r["group_step"]}'] += 1
        s[f'{v}|production_{r["production"]}'] += 1
        s['all_groups_two_covers'] += all(c == 2 for c in r['covers'])
    unsat = [r for r in rows if not r['truth'] and r['group_step'] == 'decided']
    stat = lambda k: dict(min=min(r[k] for r in unsat), median=statistics.median(r[k] for r in unsat),
                          max=max(r[k] for r in unsat)) if unsat else None
    summary = dict(counts=dict(sorted(s.items())), unsat_kernels=sorted({r['kernels'] for r in unsat}),
                   unsat_group_step_cpu=stat('group_step_cpu'), unsat_production_cpu=stat('production_cpu'),
                   per_kernel=round(sum(r['group_step_cpu'] for r in unsat) / sum(r['kernels'] for r in unsat), 4)
                   if unsat else None)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
