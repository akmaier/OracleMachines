"""F99: fifteenth union freeze -- deduplicated assembly in the split.

Dispatch: route() below -- F93's dispatch with the group step replaced by
F98.dedup_step (F92's assembled step with duplicate table clauses dropped
before normalization; cap 1,024 after reduction), F72's kernel memo,
F58.hoisted(). Ten-second CPU budget unchanged. Load average recorded.
Inputs: F93's 1,329 (hashes asserted against F93's manifest).
Fallback: F93's recorded status per identical hash.

Run from the repository root:
  python3 -m experiments.claude_f99_union --freeze   (once)
  python3 -m experiments.claude_f99_union
Written by Opus (Claude Opus 5.5) for todo.md task F99.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import os


import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f93_union as F93
import experiments.claude_f98_dedup_split as F98
import experiments.claude_u1_union as U
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f99-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F93.ROUTE_FILES + ['experiments/claude_f99_union.py', 'experiments/claude_f98_dedup_split.py']
route = F98.route_at(1024)


def inputs():
    return F93.inputs()


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f93 = json.loads(F93.MANIFEST.read_text())['inputs']
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == [(r['panel'], r['name'], r['sha256']) for r in f93]
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F93 dispatch with F98.dedup_step (assembled + deduplicated kernels, cap 1024 after reduction, F42 rule) + F72 memo under F58.hoisted',
                                        fallback='F93 recorded status per hash',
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
    for line in (F93.OUT / 'run.jsonl').read_text().splitlines():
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
                   f93_new=prev['new'] if prev else None, f93_step=prev['new_step'] if prev else None,
                   f93_cpu=prev['new_cpu'] if prev else None)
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
            s['gained_vs_f93'] += r['f93_new'] is False and r['new']
            s['lost_vs_f93'] += r['f93_new'] is True and not r['new']
            s['step_changed_vs_f93'] += r['f93_new'] is True and r['new'] and r['f93_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_max_decided'] = max((r['new_cpu'] for r in g if r['new']), default=None)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f93=r['f93_new'], f99=r['new'], f93_step=r['f93_step'], f99_step=r['new_step'])
               for r in rows if r['f93_new'] is not None and (r['f93_new'] != r['new'] or
                                                             (r['new'] and r['f93_step'] != r['new_step']))]
    load = dict(start=load_start, end=os.getloadavg())
    print(json.dumps(dict(summary=summary, load_average=load, changed_vs_f93=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
