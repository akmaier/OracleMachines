"""v7k55 (follow-up of L20-24): v7k54 with v7k47's w8-first reorder applied ONLY to exactly-one encodings.
PROTOCOL FROZEN HERE BEFORE ANY RUN. L20-24: v7k54 loses 25 W6 decisions against x238's v7k18a, 13 of them v67-decided
families starved by the global w8-first (up to 5 s) + cdcl 4 s reorder.
v7k55 = v7k53's front route (linear_modq for one-hot Z3 Tseitin) + v7k52's cheap threshold test + v7k51's SAT-shape bypass
+ v7k49's hall portfolio, on v7k23; X1's plans are rewritten to w8 first (size-proportional slice) + cdcl 4 s only when
V96's exactly-one groups cover >= 90 % of the variables (K20-05's test); every other input keeps v7k23's plan order.
Smoke before the freeze: 02774 certified by v67 (lost in v7k54), exact4 641 by w8; 02294 no final event in the smoke call.
Run: all 3,500 W6 sources as L20-24 (one AE6.call each, 10 s clock, three at a time, replay with checker CPU through the
v26 / v11 dispatcher). Compared with L20-24's v7k54 run (same day, similar load) and x238's v7k18a record.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_l20_25_v7k55_w6 run SCRATCH WORK
  python3 -m experiments.claude_l20_25_v7k55_w6 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) as a follow-up of todo.md task L20-24.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/l20-25-v7k55-w6')


def eo_cover(cnf_path):
    import verify_model as VM
    import experiments.claude_v96_parity_principle as V96
    cl = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
    nv = len({abs(l) for c in cl for l in c})
    cov = len({abs(l) for g in V96.groups(cl) for l in g})
    return bool(nv) and cov >= 0.9 * nv


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x247_v7k21 as X247
    import experiments.claude_k20_15_v7k49 as K15
    X247.worker_b = K15.worker_b
    import experiments.claude_k20_26_v7k53 as K26
    if K26.front(cnf_path, outdir, name):
        return
    import experiments.claude_x257_cdcl_first as X257
    import experiments.claude_k20_25_v7k52 as K25
    base_t = X257.threshold_3cnf
    X257.threshold_3cnf = lambda path: False if K25.quick_not_threshold(path, X257.RATIO) else base_t(path)
    import experiments.claude_y2_policy_v7b as Y2
    import experiments.claude_x125_policy_v7i as V7J
    eo = eo_cover(cnf_path)
    if eo:
        Y2.sat_shape_v4 = lambda cnf, *a, **kw: False
        V7J.sat_shape_v4 = lambda cnf, *a, **kw: False
        if not X257.threshold_3cnf(cnf_path):
            import experiments.claude_x1_one_clock as X1
            import experiments.claude_z20_02_v7k47 as Z02
            base = X1.worker
            w8s = min(5.0, max(1.5, 2.5 * Z02.header_clauses(cnf_path) / 100000))

            def wrapped(policy, *a, **kw):
                plan = X1.PLANS.get(policy)
                if plan and any(r == 'w8' for r, _ in plan) and plan[:2] != [('w8', w8s), ('cdcl', 4.0)]:
                    X1.PLANS[policy] = [('w8', w8s), ('cdcl', 4.0)] + [(r, s) for r, s in plan if r != 'w8']
                return base(policy, *a, **kw)
            X1.worker = wrapped
    X257.worker(cnf_path, truth, outdir, name)


def run(scratch, work):
    import experiments.claude_l20_24_v7k54_w6 as L24
    L24.OUT = OUT
    src = Path('experiments/claude_l20_24_v7k54_w6.py').read_text()
    assert "'experiments.claude_l20_24_v7k54_w6'" in src
    g = dict(L24.__dict__)
    code = src[src.index('def run(scratch, work):'):src.index("if __name__ == '__main__':")]
    code = code.replace("'experiments.claude_l20_24_v7k54_w6'", "'experiments.claude_l20_25_v7k55_w6'")
    exec(compile(code, 'l20_25_run', 'exec'), g)
    g['OUT'] = OUT
    g['run'](scratch, work)
    s = json.loads((OUT / 'run.json').read_text())
    prev = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/l20-24-v7k54-w6/run.jsonl')}
    rows = {json.loads(l)['id']: json.loads(l) for l in open(OUT / 'run.jsonl')}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    s['vs_v7k54'] = dict(v7k54=sum(ok(r) for r in prev.values()), only_v7k55=sorted(i for i in rows if ok(rows[i]) and not ok(prev[i])),
                         only_v7k54=sorted(i for i in rows if ok(prev[i]) and not ok(rows[i])))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s['vs_v7k54'], indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
