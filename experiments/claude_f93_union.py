"""F93: fourteenth union freeze -- assembled kernels in the split, cap 1,024, with g = 10.

Dispatch: route() below -- F84's dispatch with the group step replaced by
F92.assembled_step (F83's reduced step with kernels assembled from one probe
pass; cap 1,024 after reduction), F72's kernel memo, F58.hoisted(). Ten-second
CPU budget unchanged. Load average recorded at start and end.
Inputs: F84's 1,289 (hashes asserted against F84's manifest) plus F76's 40
g = 10 inputs (seed 20261219; truth from F76's rows, which label them g9_<n>;
here they are named g10_<n> on panel ten_groups).
Fallback: F84's recorded status per identical hash; fresh runs for the 40.

Run from the repository root:
  python3 -m experiments.claude_f93_union --freeze   (once)
  python3 -m experiments.claude_f93_union
Written by Opus (Claude Opus 5.5) for todo.md task F93.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import os


import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import random

import experiments.claude_f76_ten_groups as F76
import experiments.claude_f84_union as F84
import experiments.claude_f92_assembled_split as F92
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables as cross_tables
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.cnf_block_forest_join import bridge_portfolio
import experiments.claude_u1_union as U
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f93-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F84.ROUTE_FILES + ['experiments/claude_f93_union.py', 'experiments/claude_f92_assembled_split.py']
route = F72.with_memo(F70.route_with(F92.assembled_step, 1024))


def ten_group_inputs():
    rng = random.Random(F76.SEED)
    raw0, ports = base(F76.G)
    xs = []
    for n in range(F76.N):
        tset = cross_tables(rng, F76.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        xs.append(dict(panel='ten_groups', name=f'g10_{n}', raw=raw,
                       sha256=source_hash(R.physical_normalize(raw, Counter()))))
    return xs


def inputs():
    return F84.inputs() + ten_group_inputs()


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f84 = json.loads(F84.MANIFEST.read_text())['inputs']
    assert [(x['panel'], x['name'], x['sha256']) for x in xs[:len(f84)]] == \
        [(r['panel'], r['name'], r['sha256']) for r in f84]
    assert len(xs) == len(f84) + F76.N
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F84 dispatch with F92.assembled_step (F83 step with assembled kernels, cap 1024 after reduction, F42 rule) + F72 memo under F58.hoisted',
                                        fallback='F84 recorded status per hash; fresh for the 40 g = 10 inputs',
                                        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
                                        inputs=rows), indent=1))
    print(f'froze {len(rows)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = inputs()
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == \
        [(r['panel'], r['name'], r['sha256']) for r in man['inputs']]
    prev_rows = {}
    load_start = os.getloadavg()
    for line in (F84.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    truth10 = {f"g10_{r['name'].split('_')[1]}": r['truth'] for r in json.loads((F76.OUT / 'run.json').read_text())['rows']}
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else truth10[x['name']]
        new = trial(raw, truth, route, cutoff=True)
        step = next((k[5:] for k in new['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        if prev:
            fallback = prev['fallback']
        else:
            a = trial(raw, truth, U.previous_router, cutoff=True)
            b = trial(raw, truth, bridge_portfolio, cutoff=True)
            fallback = a['answer'] is not None or b['answer'] is not None
        row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=truth,
                   new=new['answer'] is not None, new_status=new['status'], new_step=step,
                   new_cpu=round(new['cpu_seconds'], 3), fallback=fallback,
                   f84_new=prev['new'] if prev else None, f84_step=prev['new_step'] if prev else None,
                   f84_cpu=prev['new_cpu'] if prev else None)
        rows.append(row)
        print(json.dumps(row), flush=True)
    summary = {}
    for panel in sorted({r['panel'] for r in rows}) + ['ALL']:
        g = [r for r in rows if panel in ('ALL', r['panel'])]
        s = Counter()
        for r in g:
            v = 'SAT' if r['truth'] else 'UNSAT'
            s[f'{v}|inputs'] += 1
            s[f'{v}|direct_only'] += r['new'] and not r['fallback']
            s[f'{v}|fallback_only'] += r['fallback'] and not r['new']
            s[f'{v}|overlap'] += r['new'] and r['fallback']
            s[f'{v}|unknown'] += not (r['new'] or r['fallback'])
            s[f'step|{r["new_step"]}'] += 1 if r['new'] else 0
            s['gained_vs_f84'] += r['f84_new'] is False and r['new']
            s['lost_vs_f84'] += r['f84_new'] is True and not r['new']
            s['step_changed_vs_f84'] += r['f84_new'] is True and r['new'] and r['f84_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_max_decided'] = max((r['new_cpu'] for r in g if r['new']), default=None)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f84=r['f84_new'], f93=r['new'], f84_step=r['f84_step'], f93_step=r['new_step'])
               for r in rows if r['f84_new'] is not None and (r['f84_new'] != r['new'] or
                                                             (r['new'] and r['f84_step'] != r['new_step']))]
    load = dict(start=load_start, end=os.getloadavg())
    print(json.dumps(dict(summary=summary, load_average=load, changed_vs_f84=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
