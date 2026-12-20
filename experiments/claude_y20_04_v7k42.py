"""Y20-04 / Y20-14, step 2: v7k42 -- the December front gates with one CNF parse and an order by decline cost.
PROTOCOL FROZEN HERE BEFORE ANY RUN (after step 1's table, experiments/results/y20-04-gate-costs/run.json: every gate's
median decline is ~0.47 s, almost all of it re-parsing the CNF; nonogram has the heavy tail, p90 1.9 s, max 3.8 s; graeco
max 6.1 s on 4 sources).
v7k42 = v7k38's gates plus W20-08's Mycielski gate, with:
  one parse      verify_model.read_dimacs memoised in the worker process (keyed by the bytes' sha256; the gates and the
                 Mycielski gate call it on the same raw bytes), returning fresh lists each time;
  order          costas (2 s), latin (3 s), golomb (4 s), mycielski (8 s), nonogram (3 s), graeco (6 s) -- cheapest
                 declines first; nonogram before graeco because graeco's four slow declines (5.7-6.1 s) are exactly AP4's
                 nonogram sources, while nonogram declines AT9's graeco sources in 1.4-2.6 s (measured before the freeze);
then v7k27 (AT6) as in v7k34 / v7k38. Gates unchanged otherwise (T19-04's gate(), SAT only; W20-08's myc_gate).
Part A: AT9's 4 + AS11's 2 sources x 3 calls, and W20-08's 15-source Mycielski panel x 1 call (repeated if changed),
v7k42 vs v7k23. Part B: AS5's 286 with T19-03's runner. Replay by verify_certificate_v13_hints.py (delegates).
Compared with v7k38 (V20-19: AS5 187, AT9 graeco 5.0-10.5 s) and v7k40 (W20-08 / Y20-23).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_y20_04_v7k42 run AT9_WORK AS5_WORK W2008_WORK B_WORK
  python3 -m experiments.claude_y20_04_v7k42 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md tasks Y20-04 and Y20-14.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/y20-04-v7k42')
ARMS = {'v7k42': 'experiments.claude_y20_04_v7k42', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    orig, memo = VM.read_dimacs, {}

    def cached(raw):
        k = hashlib.sha256(raw).hexdigest()
        if k not in memo:
            memo[k] = [tuple(c) for c in orig(raw)]
        return [list(c) for c in memo[k]]
    VM.read_dimacs = cached
    import experiments.claude_t19_04_v7k30 as T04
    import experiments.claude_w20_08_v7k40 as W08
    for g, mod, sl in (('costas', 'experiments.claude_aq9_costas_route', 2.0), ('latin', 'experiments.claude_as2_latin_route', 3.0),
                       ('golomb', 'experiments.claude_v20_01_v7k36', 4.0)):
        if T04.gate(g, mod, sl, cnf_path, outdir, name):
            return
    if W08.myc_gate(cnf_path, outdir, name):
        return
    for g, mod, sl in (('nonogram', 'experiments.claude_ar8_nonogram_route', 3.0), ('graeco', 'experiments.claude_u19_23_v7k35', 6.0)):
        if T04.gate(g, mod, sl, cnf_path, outdir, name):
            return
    VM.read_dimacs = orig
    import experiments.claude_at6_v7k27 as AT6
    AT6.worker(cnf_path, truth, outdir, name)


def run(at9_work, as5_work, w2008_work, b_work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    b = Path(b_work)
    (b / 'src').mkdir(parents=True, exist_ok=True)
    certs = b / 'certs'
    certs.mkdir(exist_ok=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    srcs = [(dict(set='at9', truth=m['truth'], name=m['name']), Path(at9_work) / 'src' / f"{m['name']}.cnf", 3)
            for m in json.loads(Path('experiments/results/at9-graeco-large/manifest.json').read_text())]
    for m, L, seed in ((11, 72, 'as11:blind:'), (12, 85, 'as11:blind12:')):
        cnf = AL4.golomb(m, L)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        p = b / 'src' / f'golomb_{m}_{L}.cnf'
        p.write_bytes(AC17.dimacs(AC17.blind(cnf, f'{seed}{ch}')))
        srcs.append((dict(set='as11', truth=True, name=p.stem), p, 3))
    srcs += [(dict(set='w2008', truth=False, name=m['name'], i=m['i'], k=m['k']), Path(w2008_work) / 'src' / f"{m['name']}.cnf", 1)
             for m in json.loads(Path('experiments/results/w20-08-v7k40/manifest.json').read_text())]
    rows = []
    for kk, (meta, p, reps) in enumerate(srcs):
        for j in range(3):
            row = dict(meta, run=j)
            for a in (('v7k42', 'v7k23') if (kk + j) % 2 == 0 else ('v7k23', 'v7k42')):
                tag = f"{meta['name']}_{j}__{a}"
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v13_hints.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
            if j + 1 >= reps and ok(row['v7k42']) == ok(row['v7k23']):
                break
    (OUT / 'part_a.json').write_text(json.dumps(rows, indent=1))
    s = Path('experiments/claude_t19_03_v7k28_panel.py').read_text()
    s = s.replace("OUT = Path('experiments/results/t19-03-v7k28-panel')", "OUT = Path('experiments/results/y20-04-v7k42/as5')")
    s = s.replace("ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}",
                  "ARMS = {'v7k42': 'experiments.claude_y20_04_v7k42', 'v7k23': 'experiments.claude_x257_cdcl_first'}")
    s = s.replace("'v7k28'", "'v7k42'").replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v13_hints.py")
    g = {'__name__': 't03_for_y2004'}
    exec(compile(s, 't03_for_y2004', 'exec'), g)
    assert g['ARMS']['v7k42'] == 'experiments.claude_y20_04_v7k42', g['ARMS']
    Path('experiments/results/y20-04-v7k42/as5').mkdir(parents=True, exist_ok=True)
    g['run'](as5_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(*sys.argv[2:6])
    else:
        worker(*sys.argv[2:6])
