"""AR6: AQ6's simulation as a frozen union variant.
PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k24 = v7k23 (experiments.claude_x257_cdcl_first) with X1.worker wrapped: on plans that contain a 'w8' and a 'v67' step
and no 'probsat' step (the plan reached when every structural gate declines), a ('cdcl', 4.0) step -- X1's 'cdcl' route:
V89 with its RUP certificate, in a 4 s slice -- is put in front of the plan; the rest of the plan runs unchanged in what
is left of the clock. Every other source runs v7k23's code.
Sources: AQ6's 134 sources with a recorded union result (AN8's items without AD4 / AK2, plus AO4, AO11, AP4, AN11),
regenerated with their frozen builds and blindings (AM9.load) and written to WORK/src/<name>.cnf.
Arms: v7k23 and v7k24, one call each per source (AE6.call, one 10 s clock), order alternating by source index; certified
results replayed with verifier v11. Changed decisions run twice more per arm (stability).
Reported: decisions per arm and family, stable gains / losses, wrong answers, replay failures.
Prediction (AQ6): at least AQ6's 11 gains, no loss.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ar6_v7k24 run WORK
  python3 -m experiments.claude_ar6_v7k24 one CNF TRUTH OUTDIR NAME   (v7k24 worker)
Written by Opus (Claude Opus 5.5) for todo.md task AR6.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
import importlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/ar6-v7k24')
ARMS = {'v7k24': 'experiments.claude_ar6_v7k24', 'v7k23': 'experiments.claude_x257_cdcl_first'}
SLICE = 4.0
EXTRA = [('AO4', 'experiments.claude_ao4_sudoku', 'ao4', 'ao4-sudoku'),
         ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas'),
         ('AP4', 'experiments.claude_ap4_nonogram', 'ap4', 'ap4-nonogram'),
         ('AN11', 'experiments.claude_an11_magic', 'an11', 'an11-magic')]


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x1_one_clock as X1
    base = X1.worker

    def wrapped(policy, *a, **kw):
        plan = X1.PLANS.get(policy)
        routes = [r for r, _ in plan] if plan else []
        if 'w8' in routes and 'v67' in routes and 'probsat' not in routes and plan[0] != ('cdcl', SLICE):
            X1.PLANS[policy] = [('cdcl', SLICE)] + list(plan)
        return base(policy, *a, **kw)
    X1.worker = wrapped
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def sources(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    items = [it for it in AN8.items() if it['family'] not in ('AD4', 'AK2')]
    for fam, mod, tag, res in EXTRA:
        for meta, _ in importlib.import_module(mod).instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for it in items:
        cnf, name, truth = AM9.load(it)
        p = d / f'{name}.cnf'
        if not p.exists():
            p.write_bytes(AC17.dimacs(cnf))
        out.append(dict(family=it['family'], name=name, truth=truth, path=str(p)))
    return out


def run(work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    items = sources(work)
    load0 = os.getloadavg()

    def one_pair(k_it, tag=''):
        k, it = k_it
        row = dict(family=it['family'], name=it['name'], truth=it['truth'], run=tag)
        for a in (('v7k24', 'v7k23') if k % 2 == 0 else ('v7k23', 'v7k24')):
            nm = f"{it['name']}{tag}__{a}"
            r = AE6.call(ARMS[a], Path(it['path']), certs, nm)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one_pair, enumerate(items)))
    ok = lambda r, a: r[a]['result'] == 'certified' and str(r[a].get('replay', '')).endswith('ok')
    changed = [(k, it) for k, (it, r) in enumerate(zip(items, rows)) if ok(r, 'v7k24') != ok(r, 'v7k23')]
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: one_pair(*t), [((k + j + 1, it), f'_r{j}') for k, it in changed for j in range(2)]))
    stable = {}
    for k, it in changed:
        r = rows[k]
        w = 'v7k24' if ok(r, 'v7k24') else 'v7k23'
        l_ = 'v7k23' if w == 'v7k24' else 'v7k24'
        reps = [x for x in rep if x['name'] == it['name']]
        stable[it['name']] = dict(family=it['family'], first=w, stable=all(ok(x, w) and not ok(x, l_) for x in reps))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    fams = defaultdict(Counter)
    for r in rows:
        fams[r['family']]['sources'] += 1
        for a in ARMS:
            fams[r['family']][a] += ok(r, a)
    s = dict(load=[load0, os.getloadavg()], sources=len(rows), slice=SLICE,
             decided={a: sum(ok(r, a) for r in rows) for a in ARMS}, by_family={f: dict(c) for f, c in sorted(fams.items())},
             stable_gains=sorted(f"{v['family']}:{k}" for k, v in stable.items() if v['stable'] and v['first'] == 'v7k24'),
             stable_losses=sorted(f"{v['family']}:{k}" for k, v in stable.items() if v['stable'] and v['first'] == 'v7k23'),
             unstable=sorted(f"{v['family']}:{k}" for k, v in stable.items() if not v['stable']),
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r, a))) for a in ARMS},
             wrong=sum(ok(r, a) and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows + rep for a in ARMS),
             replay_failures=[(r['name'], r['run'], a) for r in rows + rep for a in ARMS if r[a]['result'] == 'certified' and not str(r[a].get('replay', '')).endswith('ok')])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
