"""AI5: v7k23r2 = AH5's v7k23r but with v7k23's normalised clause order kept; paired with v7k23 on X253 and all of W6.

Change (V89.route patched in the worker process; everything else v7k23's):
  * V89.route searches R.physical_normalize(raw) exactly as v7k23 does (AH5's as-parsed order lost random3__200_4 and
    W6 03078)
  * no in-route self-check (V18.check) of the refutation; the worker's own verify_certificate.verify checks the emitted
    certificate once in the clock
  * that in-clock RUP check is served by AG4's array checker (same acceptance); the panel's replay stays verifier v11
Panel, reporting and harness: AH5's (AE6's harness; every changed decision; the four AC1 sources reported explicitly).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ai5_v7k23r2 run X253WORK W6DIR WORK
  python3 -m experiments.claude_ai5_v7k23r2 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task AI5.
"""
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/ai5-v7k23r2')
ARMS = {'v7k23r2': 'experiments.claude_ai5_v7k23r2', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def patch():
    from collections import Counter
    import experiments.claude_v89_fast_cdcl as V89

    def route(raw, work):
        cnf = [tuple(c) for c in V89.R.physical_normalize(raw, Counter())]
        status, out = V89.cdcl(cnf, work)
        if status == 'SAT':
            work['step_v89_cdcl_sat'] += 1
            return True, {abs(l): out.get(abs(l), False) for c in raw for l in c}
        work['step_v89_cdcl_unsat'] += 1
        return False, None
    V89.route = route
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_rup_array as RA
    VC.check_rup = lambda cnf, proof: RA.check_rup(cnf, proof)[:2]


def worker(cnf_path, truth, outdir, name):
    patch()
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(x253work, w6, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_ah5_v7k23r as AH5
    AE6.ARMS.clear()
    AE6.ARMS.update(ARMS)
    AE6.OUT = OUT
    AH5.OUT = OUT
    AH5.ARMS = ARMS

    def summ(load0=None):
        import os
        rows = [json.loads(l) for l in open(OUT / 'run.jsonl')]
        ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
        s = {}
        for st in ('x253', 'w6'):
            rs = [r for r in rows if r['set'] == st]
            s[st] = dict(n=len(rs), v7k23r2=sum(ok(r['v7k23r2']) for r in rs), v7k23=sum(ok(r['v7k23']) for r in rs),
                         gains=[(r['id'], r['v7k23r2']['route'], r['v7k23r2']['cpu']) for r in rs if ok(r['v7k23r2']) and not ok(r['v7k23'])],
                         losses=[(r['id'], r['v7k23']['route'], r['v7k23']['cpu'], r['v7k23r2']['result']) for r in rs if ok(r['v7k23']) and not ok(r['v7k23r2'])],
                         failed_replay=[(r['id'], a, r[a].get('replay')) for r in rs for a in ARMS if r[a]['result'] == 'certified' and not ok(r[a])],
                         wrong=[(r['id'], a) for r in rs for a in ARMS if ok(r[a]) and r['truth'] is not None and r[a].get('answer') is not None and r[a]['answer'] != r['truth']])
        s['ac1_four'] = {r['id']: {a: (r[a]['result'], r[a]['route'], r[a]['cpu']) for a in ARMS} for r in rows if r['set'] == 'x253' and r['id'] in AH5.AC1}
        s['load'] = [load0, os.getloadavg()]
        (OUT / 'run.json').write_text(json.dumps(s, indent=1))
        print(json.dumps(s, indent=1))
    AE6.summarize = summ
    AE6.run(x253work, w6, work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    elif sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
