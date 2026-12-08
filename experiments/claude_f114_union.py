"""F114: seventeenth union freeze -- UP pre-check in the split, cap 3,072.

Dispatch: route() below -- F106's dispatch with the group step replaced by
F110.up_step (F98's deduplicated assembled step plus the unit-propagation
pre-check; F72 memo, F58 hoisted, F42 rule) and the cap at 3,072 after
reduction (F112). Ten-second CPU budget unchanged. Load average recorded.
Inputs: F106's 1,489 (hashes asserted against F106's manifest).
Fallback: F106's recorded status per identical hash.

Run from the repository root:
  python3 -m experiments.claude_f114_union --freeze   (once)
  python3 -m experiments.claude_f114_union
Written by Opus (Claude Opus 5.5) for todo.md task F114.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import os


import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f106_union as F106
import experiments.claude_f110_up_split as F110
import experiments.claude_u1_union as U
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f114-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F106.ROUTE_FILES + ['experiments/claude_f114_union.py', 'experiments/claude_f110_up_split.py']
route = F110.route_at(3072)


def inputs():
    return F106.inputs()


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f106 = json.loads(F106.MANIFEST.read_text())['inputs']
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == [(r['panel'], r['name'], r['sha256']) for r in f106]
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F106 dispatch with F110.up_step (deduplicated assembly + UP pre-check, F72 memo, F58 hoisted, F42 rule), cap 3072 after reduction',
                                        fallback='F106 recorded status per hash',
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
    for line in (F106.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth']
        new = trial(raw, truth, route, cutoff=True)
        step = next((k[5:] for k in new['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        fallback = prev['fallback']
        row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=truth,
                   new=new['answer'] is not None, new_status=new['status'], new_step=step,
                   new_cpu=round(new['cpu_seconds'], 3), fallback=fallback,
                   f106_new=prev['new'], f106_step=prev['new_step'], f106_cpu=prev['new_cpu'])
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
            s['gained_vs_f106'] += r['f106_new'] is False and r['new']
            s['lost_vs_f106'] += r['f106_new'] is True and not r['new']
            s['step_changed_vs_f106'] += r['f106_new'] is True and r['new'] and r['f106_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_max_decided'] = max((r['new_cpu'] for r in g if r['new']), default=None)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f106=r['f106_new'], f114=r['new'], f106_step=r['f106_step'], f114_step=r['new_step'])
               for r in rows if r['f106_new'] is not None and (r['f106_new'] != r['new'] or
                                                             (r['new'] and r['f106_step'] != r['new_step']))]
    load = dict(start=load_start, end=os.getloadavg())
    print(json.dumps(dict(summary=summary, load_average=load, changed_vs_f106=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
