"""X233: v67's share of the clock on random-gate sources under v7k19.

X225: v7k15 lost random3__165_12 (v7j's v67 certified it at 6.2 s) because v67 ran out of its fixed 4.5 s slice after
probSAT-first and the gates; random 3-CNF near the threshold is the largest residual on every panel since (X228-X240:
6-16 sources per panel). On random-gate sources X1's plan is probSAT 0.3 s (X220) -> w8 1.5 s -> v67 4.5 s -> probSAT
2 s -> CDCL (rest).
Arms (X1.worker wrapped, only plans that contain a 'probsat' step, i.e. X125's random gate fired; everything else v7k19):
  v7k19     unchanged
  v67rest   v67's slice = 9.6 s - CPU used - the other fixed steps (probSAT 0.3 + w8 1.5 + probSAT 2.0), at least 4.5 s
  v67all    the late 2 s probSAT step dropped and v67's slice = 9.6 s - CPU used - 1.8 s, at least 4.5 s (CDCL gets what
            v67 leaves)
Inputs: the random3 sources of X225 / X228 / X237 / X239 / X240 (250; bytes hash-checked) and W6's random-gate sources
(X220's list, 859). 10 s CPU, one run per arm (order rotated), the X207 replay with verifier v11; changed verdicts vs
v7k19 replayed twice more.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x233_v67_share run W6DIR WORK x225-heldout6=DIR ...
  python3 -m experiments.claude_x233_v67_share one CNF TRUTH OUTDIR NAME            (v67rest worker)
  python3 -m experiments.claude_x233_v67_share all CNF TRUTH OUTDIR NAME            (v67all worker)
Written by Opus (Claude Opus 5.5) for todo.md task X233.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x233-v67-share')
ARMS = {'v67rest': ('experiments.claude_x233_v67_share', 'one'), 'v67all': ('experiments.claude_x233_v67_share', 'all'),
        'v7k19': ('experiments.claude_x240_v7k19', 'one')}
CLOCK = 9.6


def install(drop_late):
    import experiments.claude_x1_one_clock as X1
    base = X1.worker

    def wrapped(policy, *a, **kw):
        plan = X1.PLANS.get(policy)
        if plan and any(r == 'probsat' for r, _ in plan):
            steps = list(plan)
            if drop_late:
                seen = 0
                kept = []
                for r, s in steps:
                    if r == 'probsat' and s is not None and s >= 1.0:
                        continue
                    kept.append((r, s))
                steps = kept
            others = sum(s for r, s in steps if r != 'v67' and r != 'cdcl' and s is not None)
            others += 0.3 if not any(r == 'probsat' and s is not None and s < 1.0 for r, s in steps) else 0.0
            share = max(4.5, CLOCK - time.process_time() - others)
            X1.PLANS[policy] = [(r, share if r == 'v67' else s) for r, s in steps]
        return base(policy, *a, **kw)
    X1.worker = wrapped


def worker(cnf_path, truth, outdir, name, drop_late=False):
    install(drop_late)
    import experiments.claude_x240_v7k19 as X240
    X240.worker(cnf_path, truth, outdir, name)


def call(arm, cnf, d, name):
    import subprocess
    mod, mode = ARMS[arm]
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, mode, str(cnf), 'None', str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    v67 = [e for e in ev if e.get('attempt') == 'v67']
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'), v67_cpu=v67[-1].get('route_cpu') if v67 else None)
    return dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', route=None, cpu=10.0, v67_cpu=v67[-1].get('route_cpu') if v67 else None)


def run(w6, work, *pairs):
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    items = []
    for res, d in (x.split('=') for x in pairs):
        for r in map(json.loads, open(f'experiments/results/{res}/run.jsonl')):
            if r['family'] == 'random3':
                p = Path(d) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                items.append(dict(set=res.split('-')[0], id=r['id'], truth=r['truth'], path=str(p)))
    x220 = [json.loads(l) for l in open('experiments/results/x220-probsat-first/run.jsonl')]
    srcs = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    for r in x220:
        sid = r['id'][3:] if r['id'].startswith('w6_') else r['id']
        if r.get('set') == 'w6' and sid in srcs and not any(it['set'] == 'w6' and it['id'] == sid for it in items[-1:]):
            items.append(dict(set='w6', id=sid, truth=srcs[sid].get('truth'), path=str(Path(w6) / 'src' / f'{sid}.cnf')))
    names = list(ARMS)

    def one_row(t):
        k, it, tag = t
        row = dict(set=it['set'], id=it['id'], truth=it['truth'], run=tag)
        for a in names[k % 3:] + names[:k % 3]:
            nm = f"{it['set']}_{it['id']}{tag}__{a}"
            r = call(a, Path(it['path']), certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one_row, [(k, it, '') for k, it in enumerate(items)]))
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if any(ok(r, a) != ok(r, 'v7k19') for a in ('v67rest', 'v67all'))]
    byid = {(it['set'], it['id']): it for it in items}
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(one_row, [(k, byid[(r['set'], r['id'])], f'_r{k}') for r in changed for k in range(2)]))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    sets = sorted({it['set'] for it in items})

    def stable(a):
        g, l_ = [], []
        for r in changed:
            reps = [x for x in rep if (x['set'], x['id']) == (r['set'], r['id'])]
            if ok(r, a) and not ok(r, 'v7k19') and all(ok(x, a) and not ok(x, 'v7k19') for x in reps):
                g.append(f"{r['set']}:{r['id']}")
            if ok(r, 'v7k19') and not ok(r, a) and all(ok(x, 'v7k19') and not ok(x, a) for x in reps):
                l_.append(f"{r['set']}:{r['id']}")
        return dict(gains=g, losses=l_)
    s = dict(items=len(items), certified={st: {a: sum(ok(r, a) for r in rows if r['set'] == st) for a in names} for st in sets},
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r, a))) for a in names},
             stable={a: stable(a) for a in ('v67rest', 'v67all')},
             wrong=sum(ok(r, a) and isinstance(r['truth'], bool) and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows + rep for a in names),
             replay_failures=[(r['set'], r['id'], r['run'], a) for r in rows + rep for a in names if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             over_9_5={a: sum(1 for r in rows if ok(r, a) and r[a]['cpu'] > 9.5) for a in names})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3], *sys.argv[4:])
    elif sys.argv[1] == 'all':
        worker(*sys.argv[2:6], drop_late=True)
    else:
        worker(*sys.argv[2:6])
