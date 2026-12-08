"""F59: tenth union freeze -- eight groups, with F52's memo and F58's hoisted replay.

Dispatch: route() below -- F42.variant_route (F43's dispatch with the
both-sides rule) under F58.hoisted() (F47 + F48 scan reuse, F52's per-group
memo, F58's hoisted replay prefix) with F16.SPLIT_CAP = 256. Ten-second CPU
budget unchanged. The load average is recorded at start and end.
Inputs: F54's 1,089 (hashes asserted against F54's manifest) plus F55's 40
g = 8 inputs (seed 20261216; hashes asserted against F55's rows).
Fallback: F55's recorded status per identical hash.

Run from the repository root:
  python3 -m experiments.claude_f59_union --freeze   (once)
  python3 -m experiments.claude_f59_union
Written by Opus (Claude Opus 5.5) for todo.md task F59.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import os

import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f54_union as F54
import experiments.claude_f55_eight_in_dispatcher as F55
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_u1_union as U
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f59-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F54.ROUTE_FILES + ['experiments/claude_f59_union.py', 'experiments/claude_f52_group_memo.py',
                                 'experiments/claude_f58_replay_prefix.py']


def route(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = 256
    try:
        with F58.hoisted():
            return F42.variant_route(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def inputs():
    return F54.inputs() + F55.eight_group_inputs()


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f54 = json.loads(F54.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs[:len(f54)]] == [(r['name'], r['sha256']) for r in f54]
    f55 = {r['name']: r for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
           if r['panel'] == 'eight_groups'}
    assert [(x['name'], x['sha256']) for x in xs[len(f54):]] == [(n, r['sha256']) for n, r in f55.items()]
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F43 dispatch (F42 both-sides rule) under F58.hoisted (F47 + F48 + F52 + F58), split cap 256',
                                        fallback='F55 recorded status per hash',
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
    for line in (F55.OUT / 'run.jsonl').read_text().splitlines():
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
                   f55_new=prev['new'], f55_step=prev['new_step'], f55_cpu=prev['new_cpu'])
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
            s['gained_vs_f55'] += r['f55_new'] is False and r['new']
            s['lost_vs_f55'] += r['f55_new'] is True and not r['new']
            s['step_changed_vs_f55'] += r['f55_new'] is True and r['new'] and r['f55_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_max_decided'] = max((r['new_cpu'] for r in g if r['new']), default=None)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f55=r['f55_new'], f59=r['new'], f55_step=r['f55_step'], f59_step=r['new_step'])
               for r in rows if r['f55_new'] is not None and (r['f55_new'] != r['new'] or
                                                             (r['new'] and r['f55_step'] != r['new_step']))]
    load = dict(start=load_start, end=os.getloadavg())
    print(json.dumps(dict(summary=summary, load_average=load, changed_vs_f55=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
