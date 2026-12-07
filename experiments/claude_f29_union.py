"""F29: seventh union freeze -- F23's dispatcher, unchanged, plus F25's g = 6 panel.

Dispatch: claude_f23_union.new_route, unchanged (production split cap 64,
ten-second CPU budget).
Inputs: F23's 909 (hashes asserted against F23's manifest) plus F25's 60 g = 6
inputs (F18 generator, seed 20261213, same order; hashes asserted against
F25's rows).
Fallback: F23 recorded status per identical hash; fresh for the 60 new inputs.
Expected from F25: 59/60 g = 6 decided, g6_45 (128 joint covers) declined over
the cap.

Run from the repository root:
  python3 -m experiments.claude_f29_union --freeze   (once)
  python3 -m experiments.claude_f29_union
Written by Opus (Claude Opus 5.5) for todo.md task F29.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_f22_union as F22
import experiments.claude_f23_union as F23
import experiments.claude_u1_union as U
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_r4_coupled_guards import add_table
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f29-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F23.ROUTE_FILES + ['experiments/claude_f29_union.py']


def inputs():
    xs = F22.inputs()
    rng = random.Random(20261213)
    names = ['a0', 'a1', 'N', 'P']
    raw0, ports = base(6)
    for n in range(60):
        k = rng.randint(5, 12)
        tset = []
        for _ in range(k):
            i, j = sorted(rng.sample(range(6), 2))
            tset.append((i, rng.choice(names), j, rng.choice(names)))
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        xs.append(dict(panel='six_groups', name=f'g6_{n}', raw=raw,
                       sha256=source_hash(R.physical_normalize(raw, Counter()))))
    return xs


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f23 = json.loads(F23.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs[:len(f23)]] == [(r['name'], r['sha256']) for r in f23]
    f25 = json.loads(Path('experiments/results/claude-f25-six-groups/run.json').read_text())['rows']
    assert [(x['name'], x['sha256']) for x in xs[len(f23):]] == [(r['name'], r['sha256']) for r in f25]
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F23 dispatch, unchanged',
                                        fallback='F23 recorded status per hash; fresh for new inputs',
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
    for line in (F23.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else oracle(R.physical_normalize(raw, Counter()))
        new = trial(raw, truth, F23.new_route, cutoff=True)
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
                   over_cap=new['work']['split_over_cap'] > 0, f23_new=prev['new'] if prev else None)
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
            s['gained_vs_f23'] += r['f23_new'] is False and r['new']
            s['lost_vs_f23'] += r['f23_new'] is True and not r['new']
            s['new_budget_stops'] += r['new_status'] == 'budget'
            s['split_over_cap'] += r['over_cap']
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f23=r['f23_new'], f29=r['new']) for r in rows
               if r['f23_new'] is not None and r['f23_new'] != r['new']]
    print(json.dumps(dict(summary=summary, changed_vs_f23=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
