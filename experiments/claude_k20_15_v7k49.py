"""K20-15: the hall portfolio with wdeg first (v7k49). PROTOCOL FROZEN HERE BEFORE ANY RUN. Z20-03: on 02399, X241
(solve_wdeg) finds the model in 45 nodes with v7k45's own seed while X230 needs 510 (> its 400 budget), so v7k45 decides
02399 only after X230's 400 nodes.
v7k49 = Y20-03's v7k45 (node-capped, separately seeded) with the two searches swapped: X241.solve_wdeg first with
random.Random('x241:' + h) and 550 clock reads, then X230.solve with random.Random('x236:' + h) and 400 -- seeds, budgets
and everything else unchanged.
Panel: X226's 24 W6 hall-gate sources (X236's list); v7k49 three calls per source and v7k45 three calls, alternating;
replay v11. Reported: per source decisions in the three calls of each arm, routes, CPU; gains / losses; 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_k20_15_v7k49 run W6DIR WORK
  python3 -m experiments.claude_k20_15_v7k49 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task K20-15 (from Y20-03's module).
"""
import hashlib
import json
import os
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/k20-15-v7k49')
ARMS = {'v7k49': 'experiments.claude_k20_15_v7k49', 'v7k45': 'experiments.claude_y20_03_hall_nodecap'}
B230, B241 = 400, 550


class Counter_clock:
    def __init__(self):
        self.t = 0

    def process_time(self):
        self.t += 1
        return self.t


def worker_b(cnf_path, truth, outdir, name):
    import experiments.claude_x212_tight_gate as X212
    import experiments.claude_x230_hall_csp as X230
    import experiments.claude_x236_hall_csp_route as X236
    import experiments.claude_x241_csp_wdeg as X241
    h = hashlib.sha256(Path(cnf_path).read_bytes()).hexdigest()
    base_solve, base_wdeg = X230.solve, X241.solve_wdeg

    def portfolio(edge, noise, n, rng, deadline):
        real230, real241 = X230.time, X241.time
        try:
            c2 = Counter_clock()
            X241.time = c2
            D, st = base_wdeg(edge, noise, n, random.Random(f'x241:{h}'), B241)
            if D is not None:
                return D, st
            c = Counter_clock()
            X230.time = c
            return base_solve(edge, noise, n, random.Random(f'x236:{h}'), B230)
        finally:
            X230.time, X241.time = real230, real241
    X230.solve = portfolio
    X236.CSP = 6.5
    X212.SLOT = 2.5
    import experiments.claude_x243_v7k20 as X243
    X243.worker(cnf_path, truth, outdir, name)


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x247_v7k21 as X247
    X247.worker_b = worker_b
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(w6, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    prof = [json.loads(l) for l in open('experiments/results/x226-shared-gates/profile.jsonl')]
    items = [r for r in prof if r['hall']['fired']]
    truth = {r['id']: r['truth'] for r in json.loads((Path(w6) / 'sources.json').read_text())}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, it in enumerate(items):
        sid = it['id'][3:] if str(it['id']).startswith('w6:') else it['id']
        p = Path(w6) / 'src' / f'{sid}.cnf'
        for j in range(3):
            row = dict(id=sid, name=it.get('name'), truth=truth.get(sid), run=j)
            for a in (('v7k49', 'v7k45') if (k + j) % 2 == 0 else ('v7k45', 'v7k49')):
                tag = f'{sid}_{j}__{a}'
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
    per = {}
    for r in rows:
        d = per.setdefault(r['id'], {a: [] for a in ARMS})
        for a in ARMS:
            d[a].append(ok(r[a]))
    s = dict(sources=len(per), agreement={a: sum(1 for d in per.values() if len(set(d[a])) == 1) for a in ARMS},
             decided_3of3={a: sum(1 for d in per.values() if all(d[a])) for a in ARMS},
             decided_any={a: sum(1 for d in per.values() if any(d[a])) for a in ARMS},
             wrong=[(r['id'], a) for r in rows for a in ARMS if ok(r[a]) and r['truth'] is not None and r[a].get('answer') != r['truth']],
             load_end=os.getloadavg(), per_source=per, rows=rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k not in ('rows', 'per_source')}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
