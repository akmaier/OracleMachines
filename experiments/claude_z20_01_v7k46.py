"""Z20-01: v7k46 = v7k42's gate chain (Y20-04: one memoised parse; costas, latin, golomb, mycielski, nonogram, graeco)
followed by v7k27 with Y20-01's CDCL-first slice (a ('cdcl', 4.0) step prepended to every X1 plan containing w8, for
inputs that are not threshold random 3-CNF). PROTOCOL FROZEN HERE BEFORE ANY RUN.
Part A: AT9 (4) + AS11 (2) + Langford n = 33-36 (V20-20's bytes), three calls each, v7k46 vs v7k23.
Part B: AQ6's 134 with AR6's protocol. Part C: AS5's 286 with T19-03's runner. Replay: verify_certificate_v13_hints.py
(delegates to v13 -> v11 for other formats).
Compared with v7k42 (AS5 188, 16 gains) and v7k44 (AQ6 103: AK12 51d837a0, AN11 d304bd01, AP4 de45a0cc; Langford SAT
35 / 36). Prediction: the union of both gain sets, no stable loss, 0 wrong; Langford 33 decided later than v7k23 (w8 after
the CDCL slice).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_z20_01_v7k46 run SCRATCH WORK AQ6_WORK AS5_WORK
  python3 -m experiments.claude_z20_01_v7k46 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task Z20-01.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/z20-01-v7k46')
ARMS = {'v7k46': 'experiments.claude_z20_01_v7k46', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x257_cdcl_first as X257
    if not X257.threshold_3cnf(cnf_path):
        import experiments.claude_x1_one_clock as X1
        base = X1.worker

        def wrapped(policy, *a, **kw):
            plan = X1.PLANS.get(policy)
            if plan and any(r == 'w8' for r, _ in plan) and plan[0] != ('cdcl', 4.0):
                X1.PLANS[policy] = [('cdcl', 4.0)] + list(plan)
            return base(policy, *a, **kw)
        X1.worker = wrapped
    import experiments.claude_y20_04_v7k42 as Y42
    Y42.worker(cnf_path, truth, outdir, name)


def run(scratch, work, aq6_work, as5_work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    srcs = [(f"at9_{m['name']}", Path(scratch) / 'at9' / 'src' / f"{m['name']}.cnf", m['truth'])
            for m in json.loads(Path('experiments/results/at9-graeco-large/manifest.json').read_text())]
    for m, L, seed in ((11, 72, 'as11:blind:'), (12, 85, 'as11:blind12:')):
        cnf = AL4.golomb(m, L)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        p = work / 'src' / f'golomb_{m}_{L}.cnf'
        p.write_bytes(AC17.dimacs(AC17.blind(cnf, f'{seed}{ch}')))
        srcs.append((f'as11_{m}', p, True))
    for m in json.loads(Path('experiments/results/v20-20-langford/manifest.json').read_text()):
        if m['n'] in (33, 34, 35, 36):
            srcs.append((f"langford_{m['n']}", Path(scratch) / 'v2020' / 'src' / f"{m['name']}.cnf", m['truth']))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, (nm, p, truth) in enumerate(srcs):
        for j in range(3):
            row = dict(name=nm, truth=truth, run=j)
            for a in (('v7k46', 'v7k23') if (k + j) % 2 == 0 else ('v7k23', 'v7k46')):
                tag = f'{nm}_{j}__{a}'
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v13_hints.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'part_a.json').write_text(json.dumps(dict(decided={a: sum(ok(r[a]) for r in rows) for a in ARMS}, rows=rows), indent=1))
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k46'").replace("experiments/results/ar6-v7k24", "experiments/results/z20-01-v7k46/aq6")
    src = src.replace("ARMS = {'v7k46': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k46': 'experiments.claude_z20_01_v7k46'")
    src = src.replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v13_hints.py")
    g = {'__name__': 'ar6_for_z2001'}
    exec(compile(src, 'ar6_for_z2001', 'exec'), g)
    assert g['ARMS']['v7k46'] == 'experiments.claude_z20_01_v7k46', g['ARMS']
    Path('experiments/results/z20-01-v7k46/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)
    s = Path('experiments/claude_t19_03_v7k28_panel.py').read_text()
    s = s.replace("OUT = Path('experiments/results/t19-03-v7k28-panel')", "OUT = Path('experiments/results/z20-01-v7k46/as5')")
    s = s.replace("ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}",
                  "ARMS = {'v7k46': 'experiments.claude_z20_01_v7k46', 'v7k23': 'experiments.claude_x257_cdcl_first'}")
    s = s.replace("'v7k28'", "'v7k46'").replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v13_hints.py")
    g = {'__name__': 't03_for_z2001'}
    exec(compile(s, 't03_for_z2001', 'exec'), g)
    assert g['ARMS']['v7k46'] == 'experiments.claude_z20_01_v7k46', g['ARMS']
    Path('experiments/results/z20-01-v7k46/as5').mkdir(parents=True, exist_ok=True)
    g['run'](as5_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(*sys.argv[2:6])
    else:
        worker(*sys.argv[2:6])
