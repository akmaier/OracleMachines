"""V20-15: U19-24's Skyscraper route (decoded Latin groups, Hall rule, root probing) as a union front gate.
PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k37 = v7k23 (experiments.claude_x257_cdcl_first) with a front gate: U19-24's route in a 6 s CPU slice through
T19-04's gate() (SAT only: model written, verified in-process by verify_model, reported certified, route 'skyscraper');
the route never claims UNSAT (it returns 'declined' on 'no solution'), so UNSAT members fall through to v7k23 unchanged.
Panel: U19-24's 24 Skyscraper sources (AQ4 n = 4-6, AS8 n = 7, 8, R19-08 n = 9; frozen blinded bytes in SCRATCH/aq4,
as8, r1908), v7k37 vs v7k23, one AE6.call each (10 s clock), order alternating per source, v11 replay; sources whose
decisions differ repeated twice more per arm. Load recorded per call.
Prediction: the gate decides U19-24's SAT members within 10 s except AS8 n = 8 k = 1 (75.6 s in U19-24) and R19-08
n = 9 k = 0 (13.4 s); UNSAT members as v7k23; 0 wrong. (The row's second part, value ordering by visibility bounds
for n = 8 k = 1, is not attempted here.)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_v20_15_v7k37 run SCRATCH WORK
  python3 -m experiments.claude_v20_15_v7k37 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task V20-15.
"""
import json
import os
from pathlib import Path
import sys

LAST_MODEL = None
OUT = Path('experiments/results/v20-15-v7k37')
ARMS = {'v7k37': 'experiments.claude_v20_15_v7k37', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def route(cnf):
    import experiments.claude_u19_24_skyscraper_hall as U24
    global LAST_MODEL
    r = U24.route(cnf)
    LAST_MODEL = r[2] if r[0] == 'SAT' else None
    return r[0], r[1]


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_t19_04_v7k30 as T04
    if T04.gate('skyscraper', 'experiments.claude_v20_15_v7k37', 6.0, cnf_path, outdir, name):
        return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(scratch, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    k = 0
    for res, d in (('aq4-skyscrapers', 'aq4'), ('as8-skyscrapers-large', 'as8'), ('r19-08-skyscrapers9', 'r1908')):
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            p = scratch / d / 'src' / f"{m['name']}.cnf"
            runs = []
            for j in range(3):
                row = dict(set=res, name=m['name'], n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], run=j)
                for a in (('v7k37', 'v7k23') if (k + j) % 2 == 0 else ('v7k23', 'v7k37')):
                    tag = f"{m['name']}_{j}__{a}"
                    load = round(os.getloadavg()[0], 2)
                    r = AE6.call(ARMS[a], p, certs, tag)
                    r.pop('pre_cpu', None)
                    if r['result'] == 'certified':
                        r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                    row[a] = dict(load=load, **r)
                runs.append(row)
                rows.append(row)
                print(json.dumps(row), flush=True)
                if j == 0 and ok(row['v7k37']) == ok(row['v7k23']):
                    break
            k += 1
    exact = lambda r, a: ok(r[a]) and r[a].get('answer') == r['truth']
    wrong = [(r['name'], a) for r in rows for a in ARMS if ok(r[a]) and r[a].get('answer') != r['truth']]
    first = [r for r in rows if r['run'] == 0]
    s = dict(sources=len(first), decided={a: sum(exact(r, a) for r in first) for a in ARMS},
             gate_fired=sum(r['v7k37'].get('route') == 'skyscraper' for r in rows), wrong=wrong, load_end=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
