"""F54: ninth union freeze -- F43's dispatch with F47 + F48 reuse and split cap 128.

Dispatch: claude_f50_seven_in_dispatcher.route (F42.variant_route with F47's
discovery-scan and F48's replay-scan reuse active and F16.SPLIT_CAP = 128).
Ten-second CPU budget unchanged.
Inputs: F43's 1,049 (hashes asserted against F43's manifest) plus F46's 40
g = 7 inputs (seed 20261215, same order; hashes asserted against F50's rows).
Fallback: F50's recorded status per identical hash (F43's for the 1,049,
fresh F50 runs for the 40).

Run from the repository root:
  python3 -m experiments.claude_f54_union --freeze   (once)
  python3 -m experiments.claude_f54_union
Written by Opus (Claude Opus 5.5) for todo.md task F54.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import experiments.claude_f43_union as F43
import experiments.claude_f50_seven_in_dispatcher as F50
import experiments.claude_u1_union as U
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f54-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F43.ROUTE_FILES + ['experiments/claude_f54_union.py', 'experiments/claude_f50_seven_in_dispatcher.py',
                                 'experiments/claude_f47_discovery_reuse.py', 'experiments/claude_f48_replay_reuse.py']


def inputs():
    return F43.inputs() + F50.seven_group_inputs()


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f43 = json.loads(F43.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs[:len(f43)]] == [(r['name'], r['sha256']) for r in f43]
    f50 = {r['name']: r for r in map(json.loads, (F50.OUT / 'run.jsonl').read_text().splitlines())
           if r['panel'] == 'seven_groups'}
    assert [(x['name'], x['sha256']) for x in xs[len(f43):]] == [(n, r['sha256']) for n, r in f50.items()]
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F43 dispatch (F42 both-sides rule) with F47 + F48 reuse and split cap 128',
                                        fallback='F50 recorded status per hash',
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
    for line in (F50.OUT / 'run.jsonl').read_text().splitlines():
        r = json.loads(line)
        prev_rows[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth']
        new = trial(raw, truth, F50.route, cutoff=True)
        step = next((k[5:] for k in new['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        fallback = prev['fallback']
        row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=truth,
                   new=new['answer'] is not None, new_status=new['status'], new_step=step,
                   new_cpu=round(new['cpu_seconds'], 3), fallback=fallback,
                   f50_new=prev['new'], f50_step=prev['new_step'], f43_new=prev['f43_new'])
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
            s['gained_vs_f50'] += r['f50_new'] is False and r['new']
            s['lost_vs_f50'] += r['f50_new'] is True and not r['new']
            s['step_changed_vs_f50'] += r['f50_new'] is True and r['new'] and r['f50_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
            s['gained_vs_f43'] += r['f43_new'] is not True and r['new']
            s['lost_vs_f43'] += r['f43_new'] is True and not r['new']
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f50=r['f50_new'], f54=r['new'], f50_step=r['f50_step'], f54_step=r['new_step'])
               for r in rows if r['f50_new'] is not None and (r['f50_new'] != r['new'] or
                                                             (r['new'] and r['f50_step'] != r['new_step']))]
    print(json.dumps(dict(summary=summary, changed_vs_f50=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
