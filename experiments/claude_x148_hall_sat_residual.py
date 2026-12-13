"""X148: the shaped-Hall SAT residual (SAT near-miss): can more time find their models, and with which solver?

Inputs:
  residual  the 7 SAT sources of AA17's fresh split certified by neither v7k nor v7j (and not by X143's v7k'):
            sat_200_1_0, sat_200_1_1, sat_200_2_1, sat_400_1_0, sat_400_1_1, sat_400_2_0, sat_400_2_1
  fresh     20 new draws of the same (a, rate) cells, (200, 1), (200, 2), (400, 1), (400, 2) x 5 seeds, with V54's SAT
            generator (planted perfect matching + model-consistent noise; seed 'x148:<a>:<rate>:<i>')
Solvers, each in its own cold process with a 120 s CPU slice:
  probsat   X109's probSAT (frozen c_b, eps; seed 'x148:<id>'), reporting flips to the model
  cdcl      V89's CDCL
Every model is checked against every clause. Reported per input: solved or not, CPU and flips / conflicts to the model;
per cell: the fraction solved within 2, 10, 30, 120 s (the slice length that would certify half).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x148_hall_sat_residual AA17DIR WORK
  python3 -m experiments.claude_x148_hall_sat_residual one SOLVER CNF ID   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X148.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x148-hall-sat-residual')
RESIDUAL = ['sat_200_1_0', 'sat_200_1_1', 'sat_200_2_1', 'sat_400_1_0', 'sat_400_1_1', 'sat_400_2_0', 'sat_400_2_1']
CELLS = [(200, 1), (200, 2), (400, 1), (400, 2)]
SLICE = 120


def one(solver, path, sid):
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x109_local_search as X109
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t = time.process_time()
    if solver == 'probsat':
        res = V93.run_slice(lambda: X109.probsat(cnf, random.Random(f'x148:{sid}')), SLICE)
        model, work = (res if res else (None, None))
    else:
        st = Counter()
        res = V93.run_slice(lambda: V89.cdcl(cnf, st), SLICE)
        model = res[1] if res and res[0] == 'SAT' else None
        work = st.get('conflicts')
        if res and res[0] == 'UNSAT':
            print(json.dumps(dict(id=sid, solver=solver, result='UNSAT?!', cpu=round(time.process_time() - t, 2))))
            return
    cpu = time.process_time() - t
    ok = model is not None and all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    print(json.dumps(dict(id=sid, solver=solver, result='model' if ok else ('bad_model' if model else 'none'), cpu=round(cpu, 2), work=work)))


def main(aa17dir, work):
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    items = [(sid, 'residual', Path(aa17dir) / 'src' / f'{sid}.cnf', int(sid.split('_')[1]), float(sid.split('_')[2])) for sid in RESIDUAL]
    for a, r in CELLS:
        for i in range(5):
            rng = random.Random(f'x148:{a}:{r}:{i}')
            raw, var, model = V54.sat_instance(rng, a)
            cnf = raw + V54.noise(rng, len(var), round(r * a), model)
            p = work / f'fresh_{a}_{r}_{i}.cnf'
            p.write_text(W6.dimacs([list(c) for c in cnf]))
            items.append((p.stem, 'fresh', p, a, float(r)))
    jobs = [(it, s) for it in items for s in ('probsat', 'cdcl')]

    def go(job):
        (sid, part, p, a, r), s = job
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x148_hall_sat_residual', 'one', s, str(p), sid], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        e = ev[-1] if ev else dict(id=sid, solver=s, result='error', cpu=None, work=None, stderr=pr.stderr[-200:])
        return dict(e, set=part, a=a, rate=r)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(go, jobs):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for part in ('residual', 'fresh'):
        for a, r in CELLS:
            for sv in ('probsat', 'cdcl'):
                g = [x for x in rows if x['set'] == part and x['a'] == a and x['rate'] == float(r) and x['solver'] == sv]
                if not g:
                    continue
                solved = sorted(x['cpu'] for x in g if x['result'] == 'model')
                s[f'{part} a={a} rate={r} {sv}'] = dict(n=len(g), solved=len(solved), cpu=solved,
                                                        within={str(T): sum(c <= T for c in solved) for T in (2, 10, 30, 120)})
    s['bad_models'] = sum(x['result'] == 'bad_model' for x in rows)
    s['unsat_claims'] = sum(x['result'] == 'UNSAT?!' for x in rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
