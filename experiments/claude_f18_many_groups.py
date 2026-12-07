"""F18: three to five repaired groups -- where do the joint-state search and the split bind?

Bases: disjoint unions of g groups (g = 3, 4, 5): group 0 is an R4 coupled
group (k = 1, orientation forced), groups 1..g-1 are A3 single-edge groups
(both orientations free). Cross tables [x_i, y_j, y_j] between groups i < j,
x, y in {a0, a1, N, P} (as in F7). Per g: 60 random sets of g - 1 to 2g cross
tables (seed 20261210), canonical.
Route: F16's group step (joint state -> forced repair -> router; else the
clash-certified split with the router's terminal, capped at 64 joint covers)
inside one ten-second trial. Truth: Z3.
Recorded: verdict, CPU, joint states tried, split kernels solved, cap hits,
budget stops; per g and verdict.

Run from the repository root: python3 -m experiments.claude_f18_many_groups
Written by Opus (Claude Opus 5.5) for todo.md task F18.
"""
from collections import Counter
import json
import random

import experiments.cnf_two_center_router as R
from experiments.claude_a3_optimal_repair import graph_family
from experiments.claude_f7_two_groups import endpoints, shift
from experiments.claude_f16_union import groups_step
from experiments.claude_r4_coupled_guards import add_table, coupled
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial


def base(g):
    raw, ports, off = [], [], 0
    for i in range(g):
        part = coupled([], 1) if i == 0 else graph_family([], 4, [(0, 1)])
        ep = endpoints(part, 4)
        raw += shift(part, off)
        ports.append({k: (v + off if v > 0 else v - off) for k, v in ep.items()})
        off += max(abs(l) for c in part for l in c)
    return raw, ports


def main():
    rng = random.Random(20261210)
    names = ['a0', 'a1', 'N', 'P']
    stats, rows = Counter(), []
    for g in (3, 4, 5):
        raw0, ports = base(g)
        for _ in range(60):
            k = rng.randint(g - 1, 2 * g)
            tset = []
            for _ in range(k):
                i, j = sorted(rng.sample(range(g), 2))
                tset.append((i, rng.choice(names), j, rng.choice(names)))
            raw = list(raw0)
            for i, x, j, y in tset:
                raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
            cnf = R.physical_normalize(raw, Counter())
            truth = oracle(cnf)
            res = trial(raw, truth, groups_step, cutoff=True)
            w = res['work']
            row = dict(g=g, tables=tset, sha256=source_hash(cnf), truth=truth, status=res['status'],
                       answer=res['answer'], cpu=round(res['cpu_seconds'], 3),
                       joint_state=w['step_detail_joint_state'], kernels=w['split_kernels_solved'],
                       over_cap=w['split_over_cap'], no_clash=w['split_no_clash'])
            rows.append(row)
            print(json.dumps(row), flush=True)
            v = 'SAT' if truth else 'UNSAT'
            stats[f'g{g}|{v}|inputs'] += 1
            stats[f'g{g}|{v}|{res["status"]}'] += 1
            stats[f'g{g}|over_cap'] += row['over_cap'] > 0
            stats[f'g{g}|max_kernels'] = max(stats[f'g{g}|max_kernels'], row['kernels'])
            stats[f'g{g}|max_cpu_decided'] = max(stats[f'g{g}|max_cpu_decided'],
                                                 row['cpu'] if res['status'] == 'decided' else 0)
    print(json.dumps(dict(stats=dict(sorted(stats.items())), rows=rows), indent=1))


if __name__ == '__main__':
    main()
