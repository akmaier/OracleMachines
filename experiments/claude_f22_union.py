"""F22: fifth union freeze -- F16's dispatcher with F21's template tie-break inside the group step.

Frozen dispatch: identical to F16 (claude_f16_union.new_route), except that the
group step (step 3) runs under claude_f21_template_ties.tie_break (ties among
equally frequent template pairs are broken by the smallest witness label; the
replay re-verifies the chosen template). Earlier steps are unchanged, so no
earlier decision can change.
Inputs: F16's 729 (hashes asserted against F16's manifest) plus F18's 180
multi-group inputs (g = 3, 4, 5; same generator, seed and order).
Fallback: F16 recorded status per identical hash; fresh for the 180 new inputs.

Run from the repository root:
  python3 -m experiments.claude_f22_union --freeze   (once)
  python3 -m experiments.claude_f22_union
Written by Opus (Claude Opus 5.5) for todo.md task F22.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_f16_union as F16
import experiments.claude_u1_union as U
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_f21_template_ties import tie_break
from experiments.claude_r4_coupled_guards import add_table
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f22-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F16.ROUTE_FILES + ['experiments/claude_f22_union.py', 'experiments/claude_f21_template_ties.py',
                                 'experiments/claude_f18_many_groups.py']


def inputs():
    xs = F16.inputs()
    rng = random.Random(20261210)
    names = ['a0', 'a1', 'N', 'P']
    for g in (3, 4, 5):
        raw0, ports = base(g)
        for n in range(60):
            k = rng.randint(g - 1, 2 * g)
            tset = []
            for _ in range(k):
                i, j = sorted(rng.sample(range(g), 2))
                tset.append((i, rng.choice(names), j, rng.choice(names)))
            raw = list(raw0)
            for i, x, j, y in tset:
                raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
            raw = [tuple(c) for c in raw]
            xs.append(dict(panel='many_groups', name=f'g{g}_{n}', raw=raw,
                           sha256=source_hash(R.physical_normalize(raw, Counter()))))
    return xs


ORIGINAL_GROUPS_STEP = F16.groups_step


def groups_step(raw, work):
    with tie_break():
        return ORIGINAL_GROUPS_STEP(raw, work)


def new_route(raw, work):
    original = F16.groups_step
    F16.groups_step = groups_step
    try:
        return F16.new_route(raw, work)
    finally:
        F16.groups_step = original


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in inputs()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F16 dispatch; group step under the F21 template tie-break',
                                        fallback='F16 recorded status per hash; fresh for new inputs',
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
    for line in Path('experiments/results/claude-f16-union/run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else oracle(R.physical_normalize(raw, Counter()))
        new = trial(raw, truth, new_route, cutoff=True)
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
                   ties_broken=new['work']['template_ties_broken'], f16_new=prev['new'] if prev else None)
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
            s['gained_vs_f16'] += r['f16_new'] is False and r['new']
            s['lost_vs_f16'] += r['f16_new'] is True and not r['new']
            s['new_budget_stops'] += r['new_status'] == 'budget'
            s['ties_broken_inputs'] += r['ties_broken'] > 0
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f16=r['f16_new'], f22=r['new'], step=r['new_step']) for r in rows
               if r['f16_new'] is not None and r['f16_new'] != r['new']]
    print(json.dumps(dict(summary=summary, changed_vs_f16=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
