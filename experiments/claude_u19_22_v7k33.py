"""U19-22: T19-07's Golomb route as a union front gate. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k33 = v7k23 (experiments.claude_x257_cdcl_first) with a front gate: T19-07's route (AND-gate decoding + table of
optimal rulers) in a 2 s CPU slice through T19-04's gate() (model written, verified in-process by verify_model,
reported certified, route 'golomb'); otherwise v7k23 runs unchanged. (This module exposes route() / LAST_MODEL as the
gate expects; T19-07's route returns the model as its third value.)
Part A: AR6's protocol on AQ6's 134 sources (AR6's WORK/src), v7k33 vs v7k23.
Part B: AS11's m = 11, L = 72 and m = 12, L = 85 sources (blinded as T19-07: seeds 'as11:blind:' / 'as11:blind12:' +
canonical hash), one call per arm, repeated twice more if the arms differ, v11 replay.
Prediction: AL4 m = 8 (94ce8637) gained; AS11's two sources decided by the gate; no loss; 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_u19_22_v7k33 run A_WORK B_WORK
  python3 -m experiments.claude_u19_22_v7k33 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task U19-22.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

LAST_MODEL = None
OUT = Path('experiments/results/u19-22-v7k33')
ARMS = {'v7k33': 'experiments.claude_u19_22_v7k33', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def route(cnf):
    import experiments.claude_t19_07_golomb_route as T07
    global LAST_MODEL
    r = T07.route(cnf)
    LAST_MODEL = r[2] if r[0] == 'SAT' else None
    return r[0], r[1]


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_t19_04_v7k30 as T04
    if T04.gate('golomb', 'experiments.claude_u19_22_v7k33', 2.0, cnf_path, outdir, name):
        return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(a_work, b_work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_x207_replay_v8 as R
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k33'").replace("experiments/results/ar6-v7k24", "experiments/results/u19-22-v7k33/aq6")
    src = src.replace("ARMS = {'v7k33': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k33': 'experiments.claude_u19_22_v7k33'")
    g = {'__name__': 'ar6_for_u1922'}
    exec(compile(src, 'ar6_for_u1922', 'exec'), g)
    assert g['ARMS']['v7k33'] == 'experiments.claude_u19_22_v7k33', g['ARMS']
    Path('experiments/results/u19-22-v7k33/aq6').mkdir(parents=True, exist_ok=True)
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
            for a in (('v7k33', 'v7k23') if j % 2 == 0 else ('v7k23', 'v7k33')):
                tag = f'golomb_{m}_{L}_{j}__{a}'
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
            if j == 0 and ok(row['v7k33']) == ok(row['v7k23']):
                break
    (OUT / 'as11.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
