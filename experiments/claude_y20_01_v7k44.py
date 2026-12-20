"""Y20-01: CDCL before the w8 / v67 slices on structured inputs (v7k44). PROTOCOL FROZEN HERE BEFORE ANY RUN.
W20-14: on AS9 n = 11 k = 1 and Langford n = 36 v7k23 spends 1.5 s (w8) + 4.5 s (v67) with no result before its final
CDCL, which then lacks the time V89 needs (3.84 s; 0.59 s). Y20-02: cdcl_first applies only to threshold random 3-CNF.
v7k44 = v7k23 (experiments.claude_x257_cdcl_first) with X1.worker wrapped (as X257 wraps it): on any plan that contains
a 'w8' step, for inputs that are NOT threshold random 3-CNF, a ('cdcl', 4.0) slice is prepended (X1's sliced cdcl step,
as X22's 'interleave' plan uses it); the rest of the plan is unchanged (its final cdcl restarts cold, as in X22).
Panel: targets -- AS9 n = 11 k = 1 (01a1c56c...), Langford n = 33-36 (V20-20's sources) -- three calls each; AQ6's 134
with AR6's protocol (no-loss check; X22's interleave lost 13 late SAT CDCL rescues on W6). v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_y20_01_v7k44 run SCRATCH WORK AQ6_WORK
  python3 -m experiments.claude_y20_01_v7k44 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task Y20-01.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/y20-01-v7k44')
ARMS = {'v7k44': 'experiments.claude_y20_01_v7k44', 'v7k23': 'experiments.claude_x257_cdcl_first'}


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
    X257.worker(cnf_path, truth, outdir, name)


def run(scratch, work, aq6_work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    srcs = [('as9_n11_k1', Path(scratch) / 'as9' / 'src' / '01a1c56c61c8b698.cnf', False)]
    for m in json.loads(Path('experiments/results/v20-20-langford/manifest.json').read_text()):
        if m['n'] in (33, 34, 35, 36):
            srcs.append((f"langford_{m['n']}", Path(scratch) / 'v2020' / 'src' / f"{m['name']}.cnf", m['truth']))
    rows = []
    for k, (nm, p, truth) in enumerate(srcs):
        for j in range(3):
            row = dict(name=nm, truth=truth, run=j)
            for a in (('v7k44', 'v7k23') if (k + j) % 2 == 0 else ('v7k23', 'v7k44')):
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
    src = src.replace("'v7k24'", "'v7k44'").replace("experiments/results/ar6-v7k24", "experiments/results/y20-01-v7k44/aq6")
    src = src.replace("ARMS = {'v7k44': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k44': 'experiments.claude_y20_01_v7k44'")
    g = {'__name__': 'ar6_for_y2001'}
    exec(compile(src, 'ar6_for_y2001', 'exec'), g)
    assert g['ARMS']['v7k44'] == 'experiments.claude_y20_01_v7k44', g['ARMS']
    Path('experiments/results/y20-01-v7k44/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
