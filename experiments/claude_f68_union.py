"""F68: eleventh union freeze -- nine groups, with partial-choice pruning, backtracking
state search and the kernel-hash memo.

Dispatch: route() below -- F23's dispatcher with the group step replaced by
F70.state_step (F66's pruned group step with F70's state search, under F42's
both-sides rule), F72's kernel-hash memo, F58.hoisted() (F47 + F48 + F52 + F58)
and F16.SPLIT_CAP = 512. Ten-second CPU budget unchanged. Load average
recorded at start and end.
Inputs: F59's 1,129 (hashes asserted against F59's manifest) plus F62's 40
g = 9 inputs (seed 20261217; truth asserted against F62's rows).
Fallback: F59's recorded status per identical hash; fresh runs for the 40.

Run from the repository root:
  python3 -m experiments.claude_f68_union --freeze   (once)
  python3 -m experiments.claude_f68_union
Written by Opus (Claude Opus 5.5) for todo.md task F68.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import os

import random

import experiments.claude_f59_union as F59
import experiments.claude_f62_nine_groups as F62
import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables as cross_tables
from experiments.claude_r4_coupled_guards import add_table
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import source_hash
import experiments.claude_u1_union as U
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f68-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F59.ROUTE_FILES + ['experiments/claude_f68_union.py', 'experiments/claude_f66_partial_pruning.py',
                                 'experiments/claude_f70_state_search.py', 'experiments/claude_f72_kernel_memo.py']
route = F72.with_memo(F70.route_with(F70.state_step, 512))


def nine_group_inputs():
    rng = random.Random(F62.SEED)
    raw0, ports = base(F62.G)
    xs = []
    for n in range(F62.N):
        tset = cross_tables(rng, F62.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        xs.append(dict(panel='nine_groups', name=f'g9_{n}', raw=raw,
                       sha256=source_hash(R.physical_normalize(raw, Counter()))))
    return xs


def inputs():
    return F59.inputs() + nine_group_inputs()


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f59 = json.loads(F59.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs[:len(f59)]] == [(r['name'], r['sha256']) for r in f59]
    assert len(xs) == len(f59) + F62.N
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F23 dispatch; group step F70.state_step (F66 pruning + F70 search, F42 rule) + F72 memo under F58.hoisted, split cap 512',
                                        fallback='F59 recorded status per hash; fresh for the 40 g = 9',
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
    for line in (F59.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    truth9 = {r['name']: r['truth'] for r in json.loads((F62.OUT / 'run.json').read_text())['rows']}
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else truth9[x['name']]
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
                   f59_new=prev['new'] if prev else None, f59_step=prev['new_step'] if prev else None,
                   f59_cpu=prev['new_cpu'] if prev else None)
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
            s['gained_vs_f59'] += r['f59_new'] is False and r['new']
            s['lost_vs_f59'] += r['f59_new'] is True and not r['new']
            s['step_changed_vs_f59'] += r['f59_new'] is True and r['new'] and r['f59_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_max_decided'] = max((r['new_cpu'] for r in g if r['new']), default=None)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f59=r['f59_new'], f68=r['new'], f59_step=r['f59_step'], f68_step=r['new_step'])
               for r in rows if r['f59_new'] is not None and (r['f59_new'] != r['new'] or
                                                             (r['new'] and r['f59_step'] != r['new_step']))]
    load = dict(start=load_start, end=os.getloadavg())
    print(json.dumps(dict(summary=summary, load_average=load, changed_vs_f59=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
