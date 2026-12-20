"""K20-04: v7k50 = v7k47 (Z20-02: w8 first with a size-proportional slice, then cdcl 4 s) with w8's eo_modq step budget
made size-proportional (Z20-06: on complete_n only eo_modq q = 3 refutes, at about 0.5 s per 100k clauses; its fixed
1 s budget is crossed at n = 19) and the w8 slice cap raised from 5 s to 8 s. PROTOCOL FROZEN HERE BEFORE ANY RUN.
Changes (inputs that are not threshold random 3-CNF, as v7k47): eo_modq budget = max(1.0, 0.75 s x clauses / 100,000)
(W8.steps() wrapped; the other steps' budgets unchanged); w8 slice = min(8, max(1.5, 2.5 s x clauses / 100,000)).
Panel: Y20-22's complete_n plain sources n = 14, 16, 17, 19, 20 (three calls each) paired with v7k47; AQ6's 134 (AR6
protocol) as the no-loss check. v11 replay.
Pre-run smoke (recorded before the freeze): on complete n = 19 / 20 the w8 route starts at 3.7 / 4.5 s CPU (parse and
preamble on 221k / 291k clauses), and w8 alone needs about 4.4 / 5.5 s there (Z20-06), so a timeout inside the 10 s clock
is expected; the run measures it.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_k20_04_v7k50 run SCRATCH WORK AQ6_WORK
  python3 -m experiments.claude_k20_04_v7k50 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task K20-04.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/k20-04-v7k50')
ARMS = {'v7k50': 'experiments.claude_k20_04_v7k50', 'v7k47': 'experiments.claude_z20_02_v7k47'}


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x257_cdcl_first as X257
    if not X257.threshold_3cnf(cnf_path):
        import experiments.claude_x1_one_clock as X1
        import experiments.claude_w8_blind_modular as W8
        import experiments.claude_z20_02_v7k47 as Z02
        ncl = Z02.header_clauses(cnf_path)
        w8s = min(8.0, max(1.5, 2.5 * ncl / 100000))
        mq = max(1.0, 0.75 * ncl / 100000)
        base_steps = W8.steps
        W8.steps = lambda: [(nm, r, (mq if nm == 'eo_modq' else b)) for nm, r, b in base_steps()]
        base = X1.worker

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
    srcs = [(f"complete_{m['n']}", Path(scratch) / 'y2022' / 'src' / f"{m['name']}.cnf")
            for m in json.loads(Path('experiments/results/y20-22-eo-scaling/manifest.json').read_text()) if m['family'] == 'complete']
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, (nm, p) in enumerate(srcs):
        for j in range(3):
            row = dict(name=nm, truth=False, run=j)
            for a in (('v7k50', 'v7k47') if (k + j) % 2 == 0 else ('v7k47', 'v7k50')):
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
    src = src.replace("'v7k24'", "'v7k50'").replace("experiments/results/ar6-v7k24", "experiments/results/k20-04-v7k50/aq6")
    src = src.replace("ARMS = {'v7k50': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k50': 'experiments.claude_k20_04_v7k50'")
    src = src.replace("'v7k23': 'experiments.claude_x257_cdcl_first'", "'v7k47': 'experiments.claude_z20_02_v7k47'").replace("'v7k23'", "'v7k47'")
    g = {'__name__': 'ar6_for_k2004'}
    exec(compile(src, 'ar6_for_k2004', 'exec'), g)
    assert g['ARMS'] == {'v7k50': 'experiments.claude_k20_04_v7k50', 'v7k47': 'experiments.claude_z20_02_v7k47'}, g['ARMS']
    Path('experiments/results/k20-04-v7k50/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
