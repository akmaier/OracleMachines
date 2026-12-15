"""X257: CDCL first on threshold random 3-CNF (v7k22c), against v7k22.

X252: of the 73 random3 sources the panels' candidates left uncertified, 72 are UNSAT; bare V89 CDCL refutes 69 in <= 10 s
(median 2.4 s) and CDCL plus the in-process RUP check fits 10 s for 49. In v7k22's random-gate plan (X1, as X233 set it:
probSAT 0.3 s -> w8 1.5 s -> v67 with the clock left -> CDCL) CDCL is reached only inside v67 or at the end.
Trimming the proof before the check does not help (measured here on 6 sources: X54.trim removes 7-8 % of the lines and
costs more CPU than the check saves), so the arm only moves CDCL forward.
v7k22c = v7k22 with X1.worker wrapped: on plans with a probSAT step (X125's random gate fired) and inputs whose clauses
all have length 3 with clauses / variables >= 4.1, the plan becomes probSAT 0.3 s -> X1's 'cdcl' route (V89, RUP
certificate checked by verify_certificate) with the clock left -> nothing else. Every other source runs v7k22's code.
Measured: X252's 73 sources, the random3 sources of the panels X225-X250, and W6's 859 random-gate sources (X220's
list), one paired run each, two more for changed verdicts, v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x257_cdcl_first run W6DIR WORK x225-heldout6=DIR ...
  python3 -m experiments.claude_x257_cdcl_first one CNF TRUTH OUTDIR NAME   (v7k22c worker)
Written by Opus (Claude Opus 5.5) for todo.md task X257.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/x257-cdcl-first')
ARMS = {'v7k22c': 'experiments.claude_x257_cdcl_first', 'v7k22': 'experiments.claude_x248_gate_slice'}
RATIO = 4.1


def threshold_3cnf(path):
    import verify_model as VM
    cnf = VM.read_dimacs(Path(path).read_bytes())
    nv = len({abs(l) for c in cnf for l in c})
    return bool(cnf) and all(len(c) == 3 for c in cnf) and len(cnf) >= RATIO * nv


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    if threshold_3cnf(cnf_path):
        import experiments.claude_x1_one_clock as X1
        base = X1.worker

        def wrapped(policy, *a, **kw):
            plan = X1.PLANS.get(policy)
            if plan and any(r == 'probsat' for r, _ in plan):
                X1.PLANS[policy] = [('probsat', 0.3), ('cdcl', None)]
            return base(policy, *a, **kw)
        X1.worker = wrapped
    import experiments.claude_x248_gate_slice as X248
    X248.worker(cnf_path, truth, outdir, name)


def run(w6, work, *pairs):
    import experiments.claude_x125_policy_v7i as V7J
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
    srcs = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    for r in map(json.loads, open('experiments/results/x220-probsat-first/run.jsonl')):
        if r.get('set') == 'w6':
            sid = r['id'][3:]
            items.append(dict(set='w6', id=sid, truth=srcs[sid].get('truth'), path=str(Path(w6) / 'src' / f'{sid}.cnf')))

    def one_pair(it, k, tag):
        row = dict(set=it['set'], id=it['id'], truth=it['truth'], run=tag)
        for a in (('v7k22c', 'v7k22') if k % 2 == 0 else ('v7k22', 'v7k22c')):
            nm = f"{it['set']}_{it['id']}{tag}__{a}"
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            r.pop('attempts', None)
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: one_pair(t[1], t[0], ''), enumerate(items)))
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k22c') != ok(r, 'v7k22')]
    byid = {(it['set'], it['id']): it for it in items}
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: one_pair(*t), [(byid[(r['set'], r['id'])], k, f'_r{k}') for r in changed for k in range(2)]))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    stable = {}
    for r in changed:
        w = 'v7k22c' if ok(r, 'v7k22c') else 'v7k22'
        l_ = 'v7k22' if w == 'v7k22c' else 'v7k22c'
        reps = [x for x in rep if (x['set'], x['id']) == (r['set'], r['id'])]
        stable[f"{r['set']}:{r['id']}"] = dict(first=w, stable=all(ok(x, w) and not ok(x, l_) for x in reps))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    sets = sorted({it['set'] for it in items})
    s = dict(items=len(items), certified={st: {a: sum(ok(r, a) for r in rows if r['set'] == st) for a in ARMS} for st in sets},
             stable_gains=sorted(k for k, v in stable.items() if v['stable'] and v['first'] == 'v7k22c'),
             stable_losses=sorted(k for k, v in stable.items() if v['stable'] and v['first'] == 'v7k22'),
             unstable=sorted(k for k, v in stable.items() if not v['stable']),
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r, a))) for a in ARMS},
             wrong=sum(ok(r, a) and isinstance(r['truth'], bool) and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows + rep for a in ARMS),
             replay_failures=[(r['set'], r['id'], r['run'], a) for r in rows + rep for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             over_9_5={a: sum(1 for r in rows if ok(r, a) and r[a]['cpu'] > 9.5) for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3], *sys.argv[4:])
    else:
        worker(*sys.argv[2:6])
