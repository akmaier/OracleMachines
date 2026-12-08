"""F106: sixteenth union freeze -- cap 1,536 and family 3.

Dispatch: route() below -- F99's dispatch (F98's deduplicated assembled step,
F72 memo, F58 hoisted) with the cap raised from 1,024 to 1,536 after
reduction (F105). Ten-second CPU budget unchanged. Load average recorded.
Inputs: F99's 1,329 (hashes asserted against F99's manifest) plus F101's 80
and F102's 80 family-3 inputs (panels family3_g6/g8 and family3_dense_g6/g8;
truth asserted against their rows).
Fallback: F99's recorded status per identical hash; fresh runs for the 160.

Run from the repository root:
  python3 -m experiments.claude_f106_union --freeze   (once)
  python3 -m experiments.claude_f106_union
Written by Opus (Claude Opus 5.5) for todo.md task F106.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import os


import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f98_dedup_split as F98
import experiments.claude_f99_union as F99
import experiments.claude_f101_third_family as F101
import experiments.claude_f102_dense_third_family as F102
from experiments.cnf_block_forest_join import bridge_portfolio
import experiments.claude_u1_union as U
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f106-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F99.ROUTE_FILES + ['experiments/claude_f106_union.py']
route = F98.route_at(1536)


def inputs():
    xs = F99.inputs()
    for mod, tag in ((F101, 'family3'), (F102, 'family3_dense')):
        for x in mod.inputs():
            xs.append(dict(panel=f"{tag}_g{x['g']}", name=x['name'], raw=x['raw'], sha256=x['sha256']))
    return xs


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f99 = json.loads(F99.MANIFEST.read_text())['inputs']
    assert [(x['panel'], x['name'], x['sha256']) for x in xs[:len(f99)]] == \
        [(r['panel'], r['name'], r['sha256']) for r in f99]
    fam = {r['name']: r for mod in (F101, F102) for r in json.loads((mod.OUT / 'run.json').read_text())['rows']}
    assert len(xs) == len(f99) + 160 and all(fam[x['name']]['sha256'] == x['sha256'] for x in xs[len(f99):])
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F99 dispatch (F98.dedup_step, F72 memo, F58 hoisted, F42 rule) with cap 1536 after reduction',
                                        fallback='F99 recorded status per hash; fresh for the 160 family-3 inputs',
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
    for line in (F99.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    truth3 = {r['name']: r['truth'] for mod in (F101, F102) for r in json.loads((mod.OUT / 'run.json').read_text())['rows']}
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else truth3[x['name']]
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
                   f99_new=prev['new'] if prev else None, f99_step=prev['new_step'] if prev else None,
                   f99_cpu=prev['new_cpu'] if prev else None)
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
            s['gained_vs_f99'] += r['f99_new'] is False and r['new']
            s['lost_vs_f99'] += r['f99_new'] is True and not r['new']
            s['step_changed_vs_f99'] += r['f99_new'] is True and r['new'] and r['f99_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_max_decided'] = max((r['new_cpu'] for r in g if r['new']), default=None)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f99=r['f99_new'], f106=r['new'], f99_step=r['f99_step'], f106_step=r['new_step'])
               for r in rows if r['f99_new'] is not None and (r['f99_new'] != r['new'] or
                                                             (r['new'] and r['f99_step'] != r['new_step']))]
    load = dict(start=load_start, end=os.getloadavg())
    print(json.dumps(dict(summary=summary, load_average=load, changed_vs_f99=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
