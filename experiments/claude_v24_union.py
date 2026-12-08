"""V24: nineteenth union freeze -- orientation proofs first, gated recursion, then F114.

Route (one 10 CPU-second trial() budget):
  1. clash groups (F17, under F42's rule), computed once;
  2. groups found -> V21's orientation step (V15 proof built with V18's
     engine, checked by V18's watched-literal checker): UNSAT with a proof,
     or decline;
  3. NO groups, > 128 variables, a balanced cut of at most 2 vertices ->
     V16's recursion (V19 showed that recursion in front of multi-group
     sources, which also have 2-vertex cuts, exhausts the budget: 229 losses);
  4. F114's frozen route, under V11's invariant separator choice.
The gating in step 3 was designed from V19's measured failure on these same
inputs; V13's 248 and V16's chains are the parts not used for any design
choice after V16.
Inputs: F114's 1,489, V13's 248, V16's 36 chains (as V19). Comparator: F114
/ V13 / V16-F114 rows (as V19) and V21's composite.

Run from the repository root:
  python3 -m experiments.claude_v24_union --freeze   (once; commit)
  python3 -m experiments.claude_v24_union
Written by Opus (Claude Opus 5.5) for todo.md task V24.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

import experiments.claude_f114_union as F114
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_u1_union as U
import experiments.claude_v11_canonical_separator as V11
import experiments.claude_v16_recursive_separators as V16
import experiments.claude_v18_fast_rup as V18
import experiments.claude_v19_union as V19
import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v24-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_v24_union.py', 'experiments/claude_v11_canonical_separator.py',
               'experiments/claude_v16_recursive_separators.py', 'experiments/claude_v18_fast_rup.py',
               'experiments/claude_v15_pr_export.py']


def route(raw, work):
    cnf = R.physical_normalize(raw, Counter())
    groups = None
    t0 = time.process_time()
    try:
        with F42.both_sides():
            groups = F67.C17_groups_and_covers(cnf)['groups']
            covs = F67.structure(cnf)[2] if groups else None
    except Exception:
        groups = None
    work['v24_groups_cpu'] += time.process_time() - t0
    if groups:
        plus = [sorted({p for pr in g for p in pr['plus']}) for g in groups]
        minus = [sorted({m for pr in g for m in pr['minus']}) for g in groups]
        proof, _ = V18.build_fast(cnf, plus, minus, covs)
        if proof is not None and V18.check([tuple(c) for c in cnf], proof)[0]:
            work['step_v24_orientation'] += 1
            work['v24_lines'] += len(proof)
            return False, None
    else:
        saved = V16.MAX_CUT
        V16.MAX_CUT = 2
        try:
            with V11.canonical():
                a, m = V16.recursive_route(raw, work)
        finally:
            V16.MAX_CUT = saved
        if a is not None:
            return a, m
        work.pop('step_v16_recursive', None)
    with V11.canonical():
        return F114.route(raw, work)


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = V19.inputs()
    v19 = json.loads(V19.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs] == [(r['name'], r['sha256']) for r in v19]
    files = dict(json.loads(F114.MANIFEST.read_text())['route_files'])
    files.update({p: U.file_hash(p) for p in ROUTE_FILES})
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
        dispatch='groups -> V21 orientation proof; no groups & > 128 vars & cut <= 2 -> V16 recursion; '
                 'then F114 under V11 canonical separators',
        route_files=files,
        inputs=[dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]),
        indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = V19.inputs()
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == \
        [(r['panel'], r['name'], r['sha256']) for r in man['inputs']]
    prev = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev[r['name']] = dict(truth=r['truth'], decided=r['new'], step=r['new_step'])
    for r in json.loads((V19.V13.OUT / 'run.json').read_text())['rows']:
        prev[r['name']] = dict(truth=r['truth'], decided=r['decided'], step=r['step'])
    for r in map(json.loads, (V16.OUT / 'run.jsonl').read_text().splitlines()):
        if r['family'].startswith('chain'):
            prev[r['name']] = dict(truth=r['truth'], decided=r['f114']['decided'], step=r['f114']['step'])
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            p = prev[x['name']]
            t = trial([tuple(c) for c in x['raw']], p['truth'], route, cutoff=True)
            row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=p['truth'],
                       new=t['answer'] is not None, status=t['status'], step=step_of(t),
                       cpu=round(t['cpu_seconds'], 3), prev=p['decided'], prev_step=p['step'],
                       lines=t['work']['v24_lines'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        grp = 'v13' if r['panel'].startswith('v13_') else ('chains' if r['panel'].startswith('chain') else 'f114')
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{grp}|inputs'] += 1
        s[f'{grp}|{v}|decided'] += r['new']
        s[f'{grp}|{v}|inputs'] += 1
        s[f'{grp}|gained'] += r['new'] and not r['prev']
        s[f'{grp}|lost'] += r['prev'] and not r['new']
        s[f'step|{r["step"]}'] += r['new']
        s['budget'] += r['status'] == 'budget'
    s['max_cpu_decided'] = max(r['cpu'] for r in rows if r['new'])
    out = dict(summary=dict(sorted(s.items())), load_average=dict(start=load_start, end=os.getloadavg()),
               changed=[r for r in rows if r['new'] != r['prev']])
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out['summary'], indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
