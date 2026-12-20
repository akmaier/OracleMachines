"""V20-19: do the December 19 / 20 front gates combine additively? PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k38 = U19-07's v7k34 gate chain (Costas 2 s, nonogram 3 s, Latin 3 s; T19-04 / T19-05) + V20-01's Golomb gate
(4 s, the slice the row names; V20-01 found little headroom at load ~25) + U19-23's Graeco gate (6 s), each through
T19-04's gate() (SAT only, model checked in-process), then v7k27 (AT6) as in v7k34.
Part A: AT9's 4 SAT sources and AS11's two Golomb sources (m = 11, L = 72; m = 12, L = 85; blinded as T19-07), three
calls per arm, v7k38 vs v7k23, v11 replay (U19-23's / V20-01's protocols).
Part B: AS5's 286-source panel with T19-03's runner (as U19-06 / U19-23), v7k38 vs v7k23, changed rows repeated.
Compared, from the frozen results, with each single variant's gains: v7k30 (U19-06), v7k34 (U19-07), v7k36 (V20-01),
v7k35 (U19-23). Prediction: gains = union of the single gains; the extra gate slices cost no stable loss.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_v20_19_v7k38 run AT9_WORK AS5_WORK B_WORK
  python3 -m experiments.claude_v20_19_v7k38 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task V20-19.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/v20-19-v7k38')
ARMS = {'v7k38': 'experiments.claude_v20_19_v7k38', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_t19_04_v7k30 as T04
    for g, mod, sl in (('costas', 'experiments.claude_aq9_costas_route', 2.0), ('nonogram', 'experiments.claude_ar8_nonogram_route', 3.0),
                       ('latin', 'experiments.claude_as2_latin_route', 3.0), ('golomb', 'experiments.claude_v20_01_v7k36', 4.0),
                       ('graeco', 'experiments.claude_u19_23_v7k35', 6.0)):
        if T04.gate(g, mod, sl, cnf_path, outdir, name):
            return
    import experiments.claude_at6_v7k27 as AT6
    AT6.worker(cnf_path, truth, outdir, name)


def run(at9_work, as5_work, b_work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    b = Path(b_work)
    (b / 'src').mkdir(parents=True, exist_ok=True)
    certs = b / 'certs'
    certs.mkdir(exist_ok=True)
    srcs = [(dict(set='at9', n=m['n'], k=m['k'], truth=m['truth'], name=m['name']), Path(at9_work) / 'src' / f"{m['name']}.cnf")
            for m in json.loads(Path('experiments/results/at9-graeco-large/manifest.json').read_text())]
    for m, L, seed in ((11, 72, 'as11:blind:'), (12, 85, 'as11:blind12:')):
        cnf = AL4.golomb(m, L)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        p = b / 'src' / f'golomb_{m}_{L}.cnf'
        p.write_bytes(AC17.dimacs(AC17.blind(cnf, f'{seed}{ch}')))
        srcs.append((dict(set='as11', m=m, L=L, truth=True, name=p.stem), p))
    rows = []
    for meta, p in srcs:
        for j in range(3):
            row = dict(meta, run=j)
            for a in (('v7k38', 'v7k23') if j % 2 == 0 else ('v7k23', 'v7k38')):
                tag = f"{meta['name']}_{j}__{a}"
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'part_a.json').write_text(json.dumps(rows, indent=1))
    s = Path('experiments/claude_t19_03_v7k28_panel.py').read_text()
    s = s.replace("OUT = Path('experiments/results/t19-03-v7k28-panel')", "OUT = Path('experiments/results/v20-19-v7k38/as5')")
    s = s.replace("ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}",
                  "ARMS = {'v7k38': 'experiments.claude_v20_19_v7k38', 'v7k23': 'experiments.claude_x257_cdcl_first'}")
    s = s.replace("'v7k28'", "'v7k38'")
    g = {'__name__': 't03_for_v2019'}
    exec(compile(s, 't03_for_v2019', 'exec'), g)
    assert g['ARMS']['v7k38'] == 'experiments.claude_v20_19_v7k38', g['ARMS']
    Path('experiments/results/v20-19-v7k38/as5').mkdir(parents=True, exist_ok=True)
    g['run'](as5_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
