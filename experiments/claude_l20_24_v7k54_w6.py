"""L20-24: the next frozen union from December 20's variants, run on all of W6. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k54 = v7k53 (K20-26: linear_modq front route for one-hot Z3 Tseitin; v7k52: cheap threshold test; v7k51: SAT-shape
checks off on exactly-one encodings; v7k47: w8 first with a size-proportional slice, then cdcl 4 s; on v7k23) with
v7k49's hall portfolio (K20-15: X241 wdeg before X230, node-capped, separately seeded) installed as X247.worker_b.
Not included: v7k42's gate chain (Z20-17: it competes with w8 / cdcl for the clock; AS5 gains would need L20-08's cheaper
declines), v7k50's eo_modq budget (K20-04: one edge decision at 2 / 3).
Run: every W6 source (3,500, SCRATCH/w6/src, truth from SCRATCH/w6/sources.json read only for scoring), one AE6.call
each (10 s clock), three at a time; certified artifacts replayed with checker CPU by K20-22's helper through K20-26's
dispatcher (v26 for oracle-cert-26, v11 otherwise); per call: result, route, worker CPU, checker CPU, total, load.
Reference (not paired; different load and day): x238's v7k18a W6 record (3,472 / 3,500, 28 timeouts).
Reported: decided, fits 10 s with checking, wrong, routes, per-source differences against the v7k18a record.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_l20_24_v7k54_w6 run SCRATCH WORK
  python3 -m experiments.claude_l20_24_v7k54_w6 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task L20-24.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/l20-24-v7k54-w6')


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x247_v7k21 as X247
    import experiments.claude_k20_15_v7k49 as K15
    X247.worker_b = K15.worker_b
    import experiments.claude_k20_26_v7k53 as K26
    K26.worker(cnf_path, truth, outdir, name)


def run(scratch, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_k20_26_rereplay as RR
    S, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = json.loads((S / 'w6' / 'sources.json').read_text())
    truth = {r['id']: r['truth'] for r in srcs}
    ids = sorted(truth)
    done = {}
    jl = OUT / 'run.jsonl'
    if jl.exists():
        for l in open(jl):
            r = json.loads(l)
            done[r['id']] = r

    def one(i):
        if i in done:
            return done[i]
        load = round(os.getloadavg()[0], 1)
        r = AE6.call('experiments.claude_l20_24_v7k54_w6', S / 'w6' / 'src' / f'{i}.cnf', certs, i)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'], r['checker_cpu'], r['checker'] = RR.disp(certs, i)
            if r['checker_cpu'] is not None:
                r['total'] = round(r['cpu'] + r['checker_cpu'], 3)
            for q in certs.glob(f'{i}.*'):
                q.unlink()
        row = dict(id=i, truth=truth[i], load=load, **r)
        with open(jl, 'a') as f:
            f.write(json.dumps(row) + '\n')
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, ids))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    ref = {}
    for l in open('experiments/results/x238-v7k18a/w6/run.jsonl'):
        r = json.loads(l)
        v = r.get('v7k18a') or {}
        ref[r['id']] = v.get('result') == 'certified'
    s = dict(sources=len(rows), decided=sum(ok(r) for r in rows), fits_10s=sum(1 for r in rows if ok(r) and r.get('total', 99) <= 10.0),
             wrong=[r['id'] for r in rows if ok(r) and r.get('answer') is not None and str(r['truth']) in ('True', 'False') and r['answer'] != (str(r['truth']) == 'True')],
             routes=dict(Counter(r.get('route') for r in rows if ok(r))),
             by_truth={t: dict(n=sum(1 for r in rows if str(r['truth']) == t), decided=sum(1 for r in rows if str(r['truth']) == t and ok(r))) for t in ('True', 'False')},
             reference_v7k18a=sum(ref.values()), only_v7k54=sorted(r['id'] for r in rows if ok(r) and not ref.get(r['id'])),
             only_v7k18a=sorted(r['id'] for r in rows if not ok(r) and ref.get(r['id'])), load_end=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
