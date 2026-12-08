"""V19: eighteenth union freeze -- F114 with V11's invariant separator and capped V16 recursion.

Route: V16's composite (recursive balanced cuts on sources with more than
128 variables, then F114's frozen route in the rest of the budget) under
V11's canonical separator choice, with the recursion's cut size capped at
CAP vertices. The cap is chosen by --select on V16's panel BEFORE freezing:
caps 2 and 4 (4 is V16's measured run), gains and losses against F114.
Ten-second CPU budget (trial()), 0 wrong asserted by trial().
Inputs: F114's 1,489 (hashes asserted), V13's 248 (hashes asserted), and
V16's 36 chain inputs (seed 20261212). Fallback: F114 / V13 / V16 rows.

Run from the repository root:
  python3 -m experiments.claude_v19_union --select   (writes select.json)
  python3 -m experiments.claude_v19_union --freeze   (once; commit)
  python3 -m experiments.claude_v19_union
Written by Opus (Claude Opus 5.5) for todo.md task V19.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

import experiments.claude_f114_union as F114
import experiments.claude_u1_union as U
import experiments.claude_v11_canonical_separator as V11
import experiments.claude_v13_tuned_panel as V13
import experiments.claude_v16_recursive_separators as V16
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import oracle
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v19-union')
MANIFEST = OUT / 'manifest.json'
CAP = 2
ROUTE_FILES = ['experiments/claude_v19_union.py', 'experiments/claude_v11_canonical_separator.py',
               'experiments/claude_v16_recursive_separators.py']


def route(raw, work):
    saved = V16.MAX_CUT
    V16.MAX_CUT = CAP
    try:
        with V11.canonical():
            return V16.composite(raw, work)
    finally:
        V16.MAX_CUT = saved


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def select():
    global CAP
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in (V16.OUT / 'run.jsonl').read_text().splitlines()]
    xs = {x['name']: x for x in V16.inputs()}
    s = Counter()
    for r in rows:
        x = xs[r['name']]
        CAP = 2
        t = trial([tuple(c) for c in x['raw']], r['truth'], route, cutoff=True)
        new = t['answer'] is not None
        s['inputs'] += 1
        s['cap2_decided'] += new
        s['cap4_decided'] += r['new']
        s['f114_decided'] += r['f114']['decided']
        s['cap2_gained_vs_f114'] += new and not r['f114']['decided']
        s['cap2_lost_vs_f114'] += r['f114']['decided'] and not new
        s['cap4_lost_vs_f114'] += r['f114']['decided'] and not r['new']
    (OUT / 'select.json').write_text(json.dumps(dict(s), indent=1))
    print(json.dumps(dict(s), indent=1))


def inputs():
    xs = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], raw=x['raw']) for x in F114.inputs()]
    v13, _ = V13.inputs()
    xs += [dict(panel=f'v13_{x["family"]}', name=x['name'], sha256=x['sha256'], raw=x['raw']) for x in v13]
    from experiments.measure_cnf_one_bit_bounds import source_hash
    xs += [dict(panel=x['family'], name=x['name'],
                sha256=source_hash(R.physical_normalize([tuple(c) for c in x['raw']], Counter())), raw=x['raw'])
           for x in V16.inputs() if x['family'].startswith('chain')]
    return xs


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f114 = json.loads(F114.MANIFEST.read_text())
    assert [(x['name'], x['sha256']) for x in xs[:1489]] == [(r['name'], r['sha256']) for r in f114['inputs']]
    v13 = json.loads(V13.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs[1489:1489 + len(v13)]] == [(r['name'], r['sha256']) for r in v13]
    files = dict(f114['route_files'])
    files.update({p: U.file_hash(p) for p in ROUTE_FILES})
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10, cap=CAP,
        select=json.loads((OUT / 'select.json').read_text()),
        dispatch='V16 recursion (cuts <= CAP, sources > 128 vars) then F114, under V11 canonical separators',
        route_files=files,
        inputs=[dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]),
        indent=1))
    print(f'froze {len(xs)} inputs, cap {CAP}')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    assert man['cap'] == CAP
    xs = inputs()
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == \
        [(r['panel'], r['name'], r['sha256']) for r in man['inputs']]
    prev = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev[r['name']] = dict(truth=r['truth'], decided=r['new'], step=r['new_step'], fallback=r['fallback'])
    for r in json.loads((V13.OUT / 'run.json').read_text())['rows']:
        prev[r['name']] = dict(truth=r['truth'], decided=r['decided'], step=r['step'], fallback=False)
    for r in map(json.loads, (V16.OUT / 'run.jsonl').read_text().splitlines()):
        if r['family'].startswith('chain'):
            prev[r['name']] = dict(truth=r['truth'], decided=r['f114']['decided'], step=r['f114']['step'],
                                   fallback=False)
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            p = prev[x['name']]
            t = trial([tuple(c) for c in x['raw']], p['truth'], route, cutoff=True)
            row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=p['truth'],
                       new=t['answer'] is not None, status=t['status'], step=step_of(t),
                       cpu=round(t['cpu_seconds'], 3), prev=p['decided'], prev_step=p['step'], fallback=p['fallback'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        grp = 'f114' if not r['panel'].startswith(('v13_', 'chain')) else ('v13' if r['panel'].startswith('v13_')
                                                                           else 'chains')
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{grp}|inputs'] += 1
        s[f'{grp}|{v}|decided'] += r['new']
        s[f'{grp}|gained'] += r['new'] and not r['prev']
        s[f'{grp}|lost'] += r['prev'] and not r['new']
        s[f'{grp}|step_changed'] += r['new'] and r['prev'] and r['step'] != r['prev_step']
        s[f'step|{r["step"]}'] += r['new']
        s['budget'] += r['status'] == 'budget'
    s['max_cpu_decided'] = max(r['cpu'] for r in rows if r['new'])
    out = dict(summary=dict(sorted(s.items())), load_average=dict(start=load_start, end=os.getloadavg()),
               changed=[r for r in rows if r['new'] != r['prev'] or (r['new'] and r['step'] != r['prev_step'])])
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out['summary'], indent=1))


if __name__ == '__main__':
    if '--select' in sys.argv:
        select()
    elif '--freeze' in sys.argv:
        freeze()
    else:
        run()
