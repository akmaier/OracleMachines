"""F46: seven groups under F42's both-sides template rule.

40 g = 7 inputs from F18's base and cross-table generator (seed 20261215).
Under F42's rule every group has 2 minimal covers (F44), so the split needs
2^7 = 128 joint covers. Prediction (F25/F37: ~0.1 s per kernel): about 13 s
per UNSAT input, over the ten-second budget.
Arms:
  * unbounded: the group step (F16's, under F42's rule) with the split cap at
    128 and the CPU limit raised to 300 s;
  * production: F23's dispatcher with F42's rule in the group step (cap 64,
    10 s) -- UNSAT inputs are expected over the cap.
Recorded: per-group covers, kernels, CPU, verdicts (checked against Z3).

Run from the repository root: python3 -m experiments.claude_f46_seven_groups
Written by Opus (Claude Opus 5.5) for todo.md task F46.
"""
from collections import Counter
import json
from pathlib import Path
import random
import statistics

import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.cnf_two_center_router as R
import experiments.measure_cnf_one_type_repair as T
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle

OUT = Path('experiments/results/claude-f46-seven-groups')
G, SEED, N = 7, 20261215, 40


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
        saved = F16.SPLIT_CAP, T.CPU_BUDGET
        F16.SPLIT_CAP, T.CPU_BUDGET = 128, 300
        try:
            unb = T.trial(raw, truth, F42.groups_step, cutoff=True)
        finally:
            F16.SPLIT_CAP, T.CPU_BUDGET = saved
        prod = T.trial(raw, truth, F42.variant_route, cutoff=True)
        row = dict(name=f'g7_{n}', truth=truth, covers=covers, unbounded=unb['status'],
                   unbounded_cpu=round(unb['cpu_seconds'], 3), kernels=unb['work']['split_kernels_solved'],
                   production=prod['status'], production_cpu=round(prod['cpu_seconds'], 3),
                   production_over_cap=prod['work']['split_over_cap'] > 0)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{v}|inputs'] += 1
        s[f'{v}|unbounded_{r["unbounded"]}'] += 1
        s[f'{v}|production_{r["production"]}'] += 1
        s['all_groups_two_covers'] += all(c == 2 for c in r['covers'])
    unsat = [r for r in rows if not r['truth'] and r['unbounded'] == 'decided']
    summary = dict(counts=dict(sorted(s.items())),
                   unsat_kernels=sorted({r['kernels'] for r in unsat}),
                   unsat_cpu=dict(min=min(r['unbounded_cpu'] for r in unsat),
                                  median=statistics.median(r['unbounded_cpu'] for r in unsat),
                                  max=max(r['unbounded_cpu'] for r in unsat)) if unsat else None,
                   speedup_needed=round(max(r['unbounded_cpu'] for r in unsat) / 9.5, 2) if unsat else None)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
