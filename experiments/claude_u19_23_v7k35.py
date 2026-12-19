"""U19-23: T19-06's Graeco-Latin construction route as a union front gate. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k35 = v7k23 (experiments.claude_x257_cdcl_first) with a front gate: T19-06's route (decoding of the AS4 / AT9
encoding, base pair + row / column / symbol bijections fitted to the givens) in a 6 s CPU slice (T19-06 needed up to
5.0 s at n = 9) through T19-04's gate() (model written, verified in-process by verify_model, reported certified, route
'graeco'); otherwise v7k23 runs unchanged. (This module exposes route() / LAST_MODEL as the gate expects.)
Part A: AT9's 4 SAT sources (n = 8, 9; AT9's WORK/src), v7k35 vs v7k23, three calls per arm, v11 replay.
Part B: AS5's 286-source panel with S19-11 / T19-03's runner, v7k35 vs v7k23 (gains, losses, 0 wrong).
Prediction: AT9's 4 decided by the gate in every run; on AS5 the gate fires only on AS4 / AT9-style members, and its
decline cost (decoding on large inputs) loses no decision.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_u19_23_v7k35 run AT9_WORK AS5_WORK
  python3 -m experiments.claude_u19_23_v7k35 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task U19-23.
"""
import json
import os
from pathlib import Path
import sys

LAST_MODEL = None
OUT = Path('experiments/results/u19-23-v7k35')
ARMS = {'v7k35': 'experiments.claude_u19_23_v7k35', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def route(cnf):
    import experiments.claude_t19_06_graeco_construct as T06
    global LAST_MODEL
    r = T06.route(cnf)
    LAST_MODEL = r[2] if r[0] == 'SAT' else None
    return r[0], r[1]


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_t19_04_v7k30 as T04
    if T04.gate('graeco', 'experiments.claude_u19_23_v7k35', 6.0, cnf_path, outdir, name):
        return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(at9_work, as5_work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(as5_work) / 'certs_at9'
    certs.mkdir(parents=True, exist_ok=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for m in json.loads(Path('experiments/results/at9-graeco-large/manifest.json').read_text()):
        p = Path(at9_work) / 'src' / f"{m['name']}.cnf"
        for j in range(3):
            row = dict(n=m['n'], k=m['k'], truth=m['truth'], name=m['name'], run=j)
            for a in (('v7k35', 'v7k23') if j % 2 == 0 else ('v7k23', 'v7k35')):
                tag = f"{m['name']}_{j}__{a}"
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'at9.json').write_text(json.dumps(dict(decided={a: sum(ok(r[a]) for r in rows) for a in ARMS}, calls=len(rows), rows=rows), indent=1))
    s = Path('experiments/claude_t19_03_v7k28_panel.py').read_text()
    s = s.replace("OUT = Path('experiments/results/t19-03-v7k28-panel')", "OUT = Path('experiments/results/u19-23-v7k35/as5')")
    s = s.replace("ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}",
                  "ARMS = {'v7k35': 'experiments.claude_u19_23_v7k35', 'v7k23': 'experiments.claude_x257_cdcl_first'}")
    s = s.replace("'v7k28'", "'v7k35'").replace("== 'costas'", "== 'graeco'")
    g = {'__name__': 't03_for_u1923'}
    exec(compile(s, 't03_for_u1923', 'exec'), g)
    assert g['ARMS']['v7k35'] == 'experiments.claude_u19_23_v7k35', g['ARMS']
    Path('experiments/results/u19-23-v7k35/as5').mkdir(parents=True, exist_ok=True)
    g['run'](as5_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
