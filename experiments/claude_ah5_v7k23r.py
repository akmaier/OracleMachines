"""AH5: v7k23r = v7k23 with AG3's single-check change, paired with v7k23 on X253 and all of W6.

Change (only V89.route, patched in the worker process; every other route and the worker are v7k23's):
  * search the clauses as parsed (no R.physical_normalize reordering; AG3: the normalized order gave 6-33 % longer
    proofs on the four AC1 sources)
  * no in-route self-check of the refutation (V18.check): the worker writes the RUP certificate and its own
    verify_certificate.verify checks it on the emitted artifact, as for every other route, so the decision is still
    checked once inside the clock and replayed by verifier v11 in the panel
  * the worker's in-clock RUP check (verify_certificate.check_rup, called by verify_certificate.verify) is served by
    AG4's independently written array checker (verifier/verify_rup_array.py: same acceptance rule, same verdicts on
    AC1's 12 proofs and 60 controls, ~1.85x faster); the panel's replay stays verifier v11 (reference checker)
    (added after a smoke test: with the reference checker in the clock, random3__200_12 searched in 4.2 s and then
    spent > 5 s in the single check)
SAT answers are unchanged in kind (the model is checked by the worker's verify_model as before).
Panel: AE6's harness (X253's 208 and W6's 3,500, arms alternating, three at a time, v11 replay); every changed decision
reported with both arms' routes and CPU; the four AC1 sub-10 s sources (X253 random3__164_15 / 200_6 / 200_12 / 200_2)
reported explicitly. Host load recorded (AD9).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ah5_v7k23r run X253WORK W6DIR WORK
  python3 -m experiments.claude_ah5_v7k23r one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task AH5.
"""
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/ah5-v7k23r')
ARMS = {'v7k23r': 'experiments.claude_ah5_v7k23r', 'v7k23': 'experiments.claude_x257_cdcl_first'}
AC1 = ('random3__164_15', 'random3__200_6', 'random3__200_12', 'random3__200_2')


def patch():
    import experiments.claude_v89_fast_cdcl as V89

    def route(raw, work):
        cnf = [tuple(c) for c in raw]
        status, out = V89.cdcl(cnf, work)                 # module attribute: the worker's trace wrapper sees it
        if status == 'SAT':
            work['step_v89_cdcl_sat'] += 1
            return True, {abs(l): out.get(abs(l), False) for c in raw for l in c}
        work['step_v89_cdcl_unsat'] += 1
        return False, None
    V89.route = route
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_rup_array as RA
    VC.check_rup = lambda cnf, proof: RA.check_rup(cnf, proof)[:2]   # AG4's array checker, same acceptance


def worker(cnf_path, truth, outdir, name):
    patch()
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(x253work, w6, work):
    import experiments.claude_ae6_v7k25a as AE6
    AE6.ARMS.clear()
    AE6.ARMS.update(ARMS)
    AE6.OUT = OUT
    AE6.summarize = summarize
    AE6.run(x253work, w6, work)


def summarize(load0=None):
    import os
    rows = [json.loads(l) for l in open(OUT / 'run.jsonl')]
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    s = {}
    for st in ('x253', 'w6'):
        rs = [r for r in rows if r['set'] == st]
        s[st] = dict(n=len(rs), v7k23r=sum(ok(r['v7k23r']) for r in rs), v7k23=sum(ok(r['v7k23']) for r in rs),
                     gains=[(r['id'], r['v7k23r']['route'], r['v7k23r']['cpu']) for r in rs if ok(r['v7k23r']) and not ok(r['v7k23'])],
                     losses=[(r['id'], r['v7k23']['route'], r['v7k23']['cpu'], r['v7k23r']['result']) for r in rs if ok(r['v7k23']) and not ok(r['v7k23r'])],
                     failed_replay=[(r['id'], a, r[a].get('replay')) for r in rs for a in ARMS if r[a]['result'] == 'certified' and not ok(r[a])],
                     wrong=[(r['id'], a) for r in rs for a in ARMS if ok(r[a]) and r['truth'] is not None and r[a].get('answer') is not None and r[a]['answer'] != r['truth']])
    s['ac1_four'] = {r['id']: {a: (r[a]['result'], r[a]['route'], r[a]['cpu']) for a in ARMS} for r in rows if r['set'] == 'x253' and r['id'] in AC1}
    s['load'] = [load0, os.getloadavg()]
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    elif sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'summarize':
        summarize()
