"""F84: thirteenth union freeze -- reduced cap with class-representative collapse, plus family 2.

Dispatch: route() below -- F75's dispatch with the group step replaced by
F83.reduced_step (F66 pruning, F70 search, class-representative collapse, the
cap of 512 applied after reduction), F72's kernel memo, F58.hoisted().
Ten-second CPU budget unchanged. Load average recorded at start and end.
Inputs: F75's 1,169 (hashes asserted against F75's manifest) plus F80's 120
family-2 inputs (g = 6, 7, 8; truth asserted against F80's rows).
Fallback: F75's recorded status per identical hash; fresh runs for the 120.

Run from the repository root:
  python3 -m experiments.claude_f84_union --freeze   (once)
  python3 -m experiments.claude_f84_union
Written by Opus (Claude Opus 5.5) for todo.md task F84.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import os


import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f75_union as F75
import experiments.claude_f80_second_family as F80
import experiments.claude_f83_reduced_cap as F83
from experiments.cnf_block_forest_join import bridge_portfolio
import experiments.claude_u1_union as U
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f84-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F75.ROUTE_FILES + ['experiments/claude_f84_union.py', 'experiments/claude_f83_reduced_cap.py']
route = F72.with_memo(F70.route_with(F83.reduced_step, 512))


def inputs():
    xs = F75.inputs()
    for x in F80.inputs():
        xs.append(dict(panel=f"family2_g{x['g']}", name=x['name'], raw=x['raw'], sha256=x['sha256']))
    return xs


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f75 = json.loads(F75.MANIFEST.read_text())['inputs']
    assert [(x['panel'], x['name'], x['sha256']) for x in xs[:len(f75)]] == \
        [(r['panel'], r['name'], r['sha256']) for r in f75]
    f80 = {r['name']: r for r in json.loads((F80.OUT / 'run.json').read_text())['rows']}
    assert all(f80[x['name']]['sha256'] == x['sha256'] for x in xs[len(f75):]) and len(xs) == len(f75) + 120
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F75 dispatch with F83.reduced_step (F66 pruning + F70 search + class collapse, cap 512 after reduction, F42 rule) + F72 memo under F58.hoisted',
                                        fallback='F75 recorded status per hash; fresh for the 120 family-2 inputs',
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
    for line in (F75.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    truth2 = {r['name']: r['truth'] for r in json.loads((F80.OUT / 'run.json').read_text())['rows']}
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else truth2[x['name']]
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
                   f75_new=prev['new'] if prev else None, f75_step=prev['new_step'] if prev else None,
                   f75_cpu=prev['new_cpu'] if prev else None)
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
            s['gained_vs_f75'] += r['f75_new'] is False and r['new']
            s['lost_vs_f75'] += r['f75_new'] is True and not r['new']
            s['step_changed_vs_f75'] += r['f75_new'] is True and r['new'] and r['f75_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_max_decided'] = max((r['new_cpu'] for r in g if r['new']), default=None)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f75=r['f75_new'], f84=r['new'], f75_step=r['f75_step'], f84_step=r['new_step'])
               for r in rows if r['f75_new'] is not None and (r['f75_new'] != r['new'] or
                                                             (r['new'] and r['f75_step'] != r['new_step']))]
    load = dict(start=load_start, end=os.getloadavg())
    print(json.dumps(dict(summary=summary, load_average=load, changed_vs_f75=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
