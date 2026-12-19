"""V20-01: v7k36 = U19-22's v7k33 with the Golomb front gate's CPU slice raised from 2 s to 4 s (U19-22: AS11 m = 12 missed,
T19-07's route needs 3.64 s). PROTOCOL FROZEN HERE BEFORE ANY RUN; otherwise U19-22's protocol unchanged:
Part A: AR6's protocol on AQ6's 134 sources (AR6's WORK/src), v7k36 vs v7k23.
Part B: AS11's m = 11, L = 72 and m = 12, L = 85 sources (blinded as T19-07), one call per arm, repeated twice more if
the arms differ, v11 replay; load recorded per call.
Prediction: AS11 m = 12 decided by the gate; AL4 m = 8 still gained; no loss on AQ6; 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_v20_01_v7k36 run A_WORK B_WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-01.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

LAST_MODEL = None
OUT = Path('experiments/results/v20-01-v7k36')
ARMS = {'v7k36': 'experiments.claude_v20_01_v7k36', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def route(cnf):
    import experiments.claude_t19_07_golomb_route as T07
    global LAST_MODEL
    r = T07.route(cnf)
    LAST_MODEL = r[2] if r[0] == 'SAT' else None
    return r[0], r[1]


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_t19_04_v7k30 as T04
    if T04.gate('golomb', 'experiments.claude_v20_01_v7k36', 4.0, cnf_path, outdir, name):
        return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(a_work, b_work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_x207_replay_v8 as R
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k36'").replace("experiments/results/ar6-v7k24", "experiments/results/v20-01-v7k36/aq6")
    src = src.replace("ARMS = {'v7k36': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k36': 'experiments.claude_v20_01_v7k36'")
    g = {'__name__': 'ar6_for_v2001'}
    exec(compile(src, 'ar6_for_v2001', 'exec'), g)
    assert g['ARMS']['v7k36'] == 'experiments.claude_v20_01_v7k36', g['ARMS']
    Path('experiments/results/v20-01-v7k36/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](a_work)
    b = Path(b_work)
    (b / 'src').mkdir(parents=True, exist_ok=True)
    certs = b / 'certs'
    certs.mkdir(exist_ok=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for m, L, seed in ((11, 72, 'as11:blind:'), (12, 85, 'as11:blind12:')):
        cnf = AL4.golomb(m, L)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        p = b / 'src' / f'golomb_{m}_{L}.cnf'
        p.write_bytes(AC17.dimacs(AC17.blind(cnf, f'{seed}{ch}')))
        for j in range(3):
            row = dict(m=m, L=L, truth=True, run=j)
            for a in (('v7k36', 'v7k23') if j % 2 == 0 else ('v7k23', 'v7k36')):
                tag = f'golomb_{m}_{L}_{j}__{a}'
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
            if j == 0 and ok(row['v7k36']) == ok(row['v7k23']):
                break
    (OUT / 'as11.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
