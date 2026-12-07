"""F43: eighth union freeze -- F23's dispatcher with F42's both-sides template rule.

Dispatch: claude_f42_pinned_anchor.variant_route (F23's dispatcher; the group
step runs F16's group step under preferred_both_sides instead of F21's
tie-break). Every other step unchanged (production split cap 64, ten-second
CPU budget).
Inputs: F29's 969 (hashes asserted against F29's manifest) plus F32's 80 g = 6
inputs (60 clean + 20 hit, seed 20261214, same order).
Fallback: F29 recorded status per identical hash; fresh for the 80 new inputs.

Run from the repository root:
  python3 -m experiments.claude_f43_union --freeze   (once)
  python3 -m experiments.claude_f43_union
Written by Opus (Claude Opus 5.5) for todo.md task F43.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import experiments.claude_f29_union as F29
import experiments.claude_f32_rule_predictor as F32
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_u1_union as U
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_r4_coupled_guards import add_table
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f43-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F29.ROUTE_FILES + ['experiments/claude_f43_union.py', 'experiments/claude_f42_pinned_anchor.py']


def inputs():
    xs = F29.inputs()
    raw0, ports = base(6)
    for kind, n, tset in F32.panel():
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        xs.append(dict(panel=f'six_groups_{kind}', name=f'{kind}_{n}', raw=raw,
                       sha256=source_hash(R.physical_normalize(raw, Counter()))))
    return xs


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = inputs()
    f29 = json.loads(F29.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs[:len(f29)]] == [(r['name'], r['sha256']) for r in f29]
    f32 = json.loads(Path('experiments/results/claude-f32-rule-predictor/run.json').read_text())['rows']
    assert [(x['name'], x['sha256']) for x in xs[len(f29):]] == [(r['name'], r['sha256']) for r in f32]
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F23 dispatch; group step under F42 preferred_both_sides',
                                        fallback='F29 recorded status per hash; fresh for new inputs',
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
    for line in (F29.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else oracle(R.physical_normalize(raw, Counter()))
        new = trial(raw, truth, F42.variant_route, cutoff=True)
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
                   f29_new=prev['new'] if prev else None, f29_step=prev['new_step'] if prev else None)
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
            s['gained_vs_f29'] += r['f29_new'] is False and r['new']
            s['lost_vs_f29'] += r['f29_new'] is True and not r['new']
            s['step_changed_vs_f29'] += r['f29_new'] is True and r['new'] and r['f29_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f29=r['f29_new'], f43=r['new'], f29_step=r['f29_step'], f43_step=r['new_step'])
               for r in rows if r['f29_new'] is not None and (r['f29_new'] != r['new'] or
                                                             (r['new'] and r['f29_step'] != r['new_step']))]
    print(json.dumps(dict(summary=summary, changed_vs_f29=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
