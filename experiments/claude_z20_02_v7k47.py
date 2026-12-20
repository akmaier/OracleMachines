"""Z20-02: w8 first with a size-proportional slice, then Y20-01's CDCL-first slice (v7k47). PROTOCOL FROZEN HERE BEFORE ANY
RUN. Z20-18 / Z20-21: w8 alone refutes Langford UNSAT n <= 38 in 0.61-2.33 s and complete_n n <= 17 in <= 2.6 s; the
union misses them because w8's plan slice is fixed at 1.5 s; Y20-01's CDCL slice before w8 delays w8 by 4 s.
v7k47 = v7k23 with X1's plans wrapped (as X257 / Y20-01 do it), for inputs that are not threshold random 3-CNF: on any plan
containing a ('w8', s) step, that step is moved to the front with slice min(5, max(1.5, 2.5 s x clauses / 100,000)), followed
by ('cdcl', 4.0), then the rest of the plan unchanged.
Panel: Langford n = 33, 34, 37, 38 (UNSAT) and 35, 36 (SAT) (V20-20's bytes), complete_n n = 14, 16, 17 (Y20-22's plain
bytes) -- three calls each, paired with v7k23; AQ6's 134 with AR6's protocol (no-loss check). v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_z20_02_v7k47 run SCRATCH WORK AQ6_WORK
  python3 -m experiments.claude_z20_02_v7k47 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task Z20-02.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/z20-02-v7k47')
ARMS = {'v7k47': 'experiments.claude_z20_02_v7k47', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def header_clauses(path):
    with open(path) as f:
        for ln in f:
            if ln.startswith('p cnf'):
                return int(ln.split()[3])
    return 0


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x257_cdcl_first as X257
    if not X257.threshold_3cnf(cnf_path):
        import experiments.claude_x1_one_clock as X1
        base = X1.worker
        w8s = min(5.0, max(1.5, 2.5 * header_clauses(cnf_path) / 100000))

        def wrapped(policy, *a, **kw):
            plan = X1.PLANS.get(policy)
            if plan and any(r == 'w8' for r, _ in plan) and plan[:2] != [('w8', w8s), ('cdcl', 4.0)]:
                rest = [(r, s) for r, s in plan if r != 'w8']
                X1.PLANS[policy] = [('w8', w8s), ('cdcl', 4.0)] + rest
            return base(policy, *a, **kw)
        X1.worker = wrapped
    X257.worker(cnf_path, truth, outdir, name)


def run(scratch, work, aq6_work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    srcs = []
    for m in json.loads(Path('experiments/results/v20-20-langford/manifest.json').read_text()):
        if m['n'] in (33, 34, 35, 36, 37, 38):
            srcs.append((f"langford_{m['n']}", Path(scratch) / 'v2020' / 'src' / f"{m['name']}.cnf", m['truth']))
    for m in json.loads(Path('experiments/results/y20-22-eo-scaling/manifest.json').read_text()):
        if m['family'] == 'complete' and m['n'] in (14, 16, 17):
            srcs.append((f"complete_{m['n']}", Path(scratch) / 'y2022' / 'src' / f"{m['name']}.cnf", False))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, (nm, p, truth) in enumerate(srcs):
        for j in range(3):
            row = dict(name=nm, truth=truth, run=j)
            for a in (('v7k47', 'v7k23') if (k + j) % 2 == 0 else ('v7k23', 'v7k47')):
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
    src = src.replace("'v7k24'", "'v7k47'").replace("experiments/results/ar6-v7k24", "experiments/results/z20-02-v7k47/aq6")
    src = src.replace("ARMS = {'v7k47': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k47': 'experiments.claude_z20_02_v7k47'")
    g = {'__name__': 'ar6_for_z2002'}
    exec(compile(src, 'ar6_for_z2002', 'exec'), g)
    assert g['ARMS']['v7k47'] == 'experiments.claude_z20_02_v7k47', g['ARMS']
    Path('experiments/results/z20-02-v7k47/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
