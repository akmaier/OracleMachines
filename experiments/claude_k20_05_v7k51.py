"""K20-05: v7k51 = v7k47 (Z20-02: w8 first with a size-proportional slice, then cdcl 4 s) with the SAT-shape gate skipped
on exactly-one encodings (Z20-21: on exact4_n n >= 641 the gate fires and spends 8.2 s in SAT routes before w8, which
alone refutes them in 0.8-1.8 s). PROTOCOL FROZEN HERE BEFORE ANY RUN.
Change: Y2.sat_shape_v4 (the predicate X201's sat_shape_gate tests) and v7i's own copy (X125.sat_shape_v4, its 'sat_shape'
step) are wrapped to return False when V96.groups (exactly-one
groups with all pairwise exclusions present) cover at least 90 % of the source's variables; otherwise unchanged.
Measured before the freeze: exact4_n n = 641 coverage 1,923 / 1,923; 02399 (hall SAT) 0 / 1,198; 03171 random_sat_120
360 / 360 (so some SAT sources will also skip the gate; the no-loss check measures it).
Smoke before the freeze: exact4 n = 641 certified by w8 at 3.0 s (both predicates wrapped; with only Y2's wrapped, v7i's
'sat_shape' step still ran first and w8 finished at 9.5 s).
Panel: Y20-22's exact4_n plain sources n = 321, 641, 1,281 and complete_n n = 14, 16, 17 (three calls each) paired with
v7k47; AQ6's 134 (AR6 protocol) paired with v7k47 as the no-loss check. v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_k20_05_v7k51 run SCRATCH WORK AQ6_WORK
  python3 -m experiments.claude_k20_05_v7k51 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task K20-05.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/k20-05-v7k51')
ARMS = {'v7k51': 'experiments.claude_k20_05_v7k51', 'v7k47': 'experiments.claude_z20_02_v7k47'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_y2_policy_v7b as Y2
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_v96_parity_principle as V96
    memo = {}

    def eo_encoding(cnf):
        key = id(cnf)
        if key not in memo:
            cl = [tuple(c) for c in cnf]
            nv = len({abs(l) for c in cl for l in c})
            cov = len({abs(l) for g in V96.groups(cl) for l in g})
            memo[key] = bool(nv) and cov >= 0.9 * nv
        return memo[key]

    def wrap(base):
        return lambda cnf, *a, **kw: False if eo_encoding(cnf) else base(cnf, *a, **kw)
    Y2.sat_shape_v4 = wrap(Y2.sat_shape_v4)
    V7J.sat_shape_v4 = wrap(V7J.sat_shape_v4)
    import experiments.claude_z20_02_v7k47 as Z02
    Z02.worker(cnf_path, truth, outdir, name)


def run(scratch, work, aq6_work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    srcs = [(f"{m['family']}_{m['n']}", Path(scratch) / 'y2022' / 'src' / f"{m['name']}.cnf")
            for m in json.loads(Path('experiments/results/y20-22-eo-scaling/manifest.json').read_text())
            if (m['family'] == 'exact4' and m['n'] in (321, 641, 1281)) or (m['family'] == 'complete' and m['n'] in (14, 16, 17))]
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, (nm, p) in enumerate(srcs):
        for j in range(3):
            row = dict(name=nm, truth=False, run=j)
            for a in (('v7k51', 'v7k47') if (k + j) % 2 == 0 else ('v7k47', 'v7k51')):
                tag = f'{nm}_{j}__{a}'
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'targets.json').write_text(json.dumps(dict(decided={a: sum(ok(r[a]) for r in rows) for a in ARMS}, calls=len(rows), rows=rows), indent=1))
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k51'").replace("experiments/results/ar6-v7k24", "experiments/results/k20-05-v7k51/aq6")
    src = src.replace("ARMS = {'v7k51': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k51': 'experiments.claude_k20_05_v7k51'")
    src = src.replace("'v7k23': 'experiments.claude_x257_cdcl_first'", "'v7k47': 'experiments.claude_z20_02_v7k47'").replace("'v7k23'", "'v7k47'")
    g = {'__name__': 'ar6_for_k2005'}
    exec(compile(src, 'ar6_for_k2005', 'exec'), g)
    assert g['ARMS'] == {'v7k51': 'experiments.claude_k20_05_v7k51', 'v7k47': 'experiments.claude_z20_02_v7k47'}, g['ARMS']
    Path('experiments/results/k20-05-v7k51/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
