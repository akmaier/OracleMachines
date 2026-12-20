"""Z20-17: v7k48 = v7k42's gate chain (Y20-04) followed by v7k23 with Z20-02's plan wrapper (v7k47: w8 first with slice
min(5, max(1.5, 2.5 s x clauses / 100,000)), then ('cdcl', 4.0), then the rest; inputs that are not threshold random 3-CNF).
PROTOCOL FROZEN HERE BEFORE ANY RUN. Combination chosen by Z20-17's independence reading: v7k42's gates fire on
recognised SAT families before the union and decline otherwise (Y20-04 / Z20-01: 0 losses); v7k47 only reorders X1's
plans (Z20-02: 0 AQ6 losses); v7k40 (Mycielski UNSAT) and v7k43 (Skyscraper size trigger) are subsumed by / orthogonal to
v7k42's chain; v7k45 (hall portfolio) is left out (it changes a nondeterministic route, Y20-03).
Part A: AT9 (4) + AS11 (2) + Langford n = 33-38 (V20-20's bytes), three calls each, v7k48 vs v7k23.
Part B: AQ6's 134 with AR6's protocol. Part C: AS5's 286 with T19-03's runner. Replay: verify_certificate_v13_hints.py.
Compared with v7k46 (Z20-01: AS5 188, AQ6 114, Langford 33 lost) and v7k47 (Z20-02: Langford 33-38 all decided).
Prediction: v7k46's gains kept, no stable loss, 0 wrong. Pre-run smoke (recorded before freezing): on Langford 38 the
gate declines cost 4.4 s CPU (nonogram 1.8 s), and w8 then verifies at 9.4 s -- the two variants compete for the front of
the clock, so Langford 37 / 38 may be lost; w8 alone needs 3.8-7.8 s to decline on AT9 / AS11, so w8 cannot go before the
gates either. The run measures this interaction.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_z20_17_v7k48 run SCRATCH WORK AQ6_WORK AS5_WORK
  python3 -m experiments.claude_z20_17_v7k48 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task Z20-17 (runner from Z20-01's module).
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/z20-17-v7k48')
ARMS = {'v7k48': 'experiments.claude_z20_17_v7k48', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x257_cdcl_first as X257
    if not X257.threshold_3cnf(cnf_path):
        import experiments.claude_x1_one_clock as X1
        import experiments.claude_z20_02_v7k47 as Z02
        base = X1.worker
        w8s = min(5.0, max(1.5, 2.5 * Z02.header_clauses(cnf_path) / 100000))

        def wrapped(policy, *a, **kw):
            plan = X1.PLANS.get(policy)
            if plan and any(r == 'w8' for r, _ in plan) and plan[:2] != [('w8', w8s), ('cdcl', 4.0)]:
                rest = [(r, s) for r, s in plan if r != 'w8']
                X1.PLANS[policy] = [('w8', w8s), ('cdcl', 4.0)] + rest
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
        if m['n'] in (33, 34, 35, 36, 37, 38):
            srcs.append((f"langford_{m['n']}", Path(scratch) / 'v2020' / 'src' / f"{m['name']}.cnf", m['truth']))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, (nm, p, truth) in enumerate(srcs):
        for j in range(3):
            row = dict(name=nm, truth=truth, run=j)
            for a in (('v7k48', 'v7k23') if (k + j) % 2 == 0 else ('v7k23', 'v7k48')):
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
    src = src.replace("'v7k24'", "'v7k48'").replace("experiments/results/ar6-v7k24", "experiments/results/z20-17-v7k48/aq6")
    src = src.replace("ARMS = {'v7k48': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k48': 'experiments.claude_z20_17_v7k48'")
    src = src.replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v13_hints.py")
    g = {'__name__': 'ar6_for_z2017'}
    exec(compile(src, 'ar6_for_z2017', 'exec'), g)
    assert g['ARMS']['v7k48'] == 'experiments.claude_z20_17_v7k48', g['ARMS']
    Path('experiments/results/z20-17-v7k48/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)
    s = Path('experiments/claude_t19_03_v7k28_panel.py').read_text()
    s = s.replace("OUT = Path('experiments/results/t19-03-v7k28-panel')", "OUT = Path('experiments/results/z20-17-v7k48/as5')")
    s = s.replace("ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}",
                  "ARMS = {'v7k48': 'experiments.claude_z20_17_v7k48', 'v7k23': 'experiments.claude_x257_cdcl_first'}")
    s = s.replace("'v7k28'", "'v7k48'").replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v13_hints.py")
    g = {'__name__': 't03_for_z2017'}
    exec(compile(s, 't03_for_z2017', 'exec'), g)
    assert g['ARMS']['v7k48'] == 'experiments.claude_z20_17_v7k48', g['ARMS']
    Path('experiments/results/z20-17-v7k48/as5').mkdir(parents=True, exist_ok=True)
    g['run'](as5_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(*sys.argv[2:6])
    else:
        worker(*sys.argv[2:6])
