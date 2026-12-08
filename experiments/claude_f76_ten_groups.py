"""F76: ten groups, measurement only.

40 g = 10 inputs from F18's base and F30's cross-table generator (seed
20261219); 2 minimal covers per group means 2^10 = 1,024 joint covers.
Arms (every verdict checked against the oracle by trial()):
  * group step: F73's collapse step (F66 pruning, F70 search, F73 collapse)
    with F72's kernel memo under F58.hoisted(), split cap 1024, 60 s limit;
  * production: F75's route with the cap raised from 512 to 1024, at the
    ten-second budget.
Also recorded: kernels built, covers pruned and collapsed. No freeze.

Run from the repository root: python3 -m experiments.claude_f76_ten_groups
Written by Opus (Claude Opus 5.5) for todo.md task F76.
"""
from collections import Counter
import json
from pathlib import Path
import random
import statistics

import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f73_collapse_groups as F73
import experiments.cnf_two_center_router as R
import experiments.measure_cnf_one_type_repair as T
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle

OUT = Path('experiments/results/claude-f76-ten-groups')
G, SEED, N, CAP = 10, 20261219, 40, 1024


def group_step(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = CAP
    try:
        with F72.kernel_memo(), F58.hoisted():
            return F73.collapse_step(raw, work)
    finally:
        F16.SPLIT_CAP = saved


production = F72.with_memo(F70.route_with(F73.collapse_step, CAP))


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
                   pruned=unb['work']['split_pruned'], collapsed=unb['work']['f73_collapsed_covers'],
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
