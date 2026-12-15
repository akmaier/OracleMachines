"""X252: the threshold random 3-CNF residual -- SAT or UNSAT, and how far beyond the 10 s clock?

Every panel since X225 leaves 8-16 random 3-CNF sources uncertified (mostly ratio 4.26, n = 165-195; truth unknown).
Here, for every random3 source of X225 / X228 / X237 / X239 / X240 / X243 / X250 that the panel's candidate did not
certify, offline and without the clock:
  1 X160's adaptive probSAT (as X212 / X236 call it), 300 s
  2 if no model: V89 CDCL (the solver v67 and the CDCL fallback use), 300 s; an UNSAT answer's RUP proof is checked with
    verify_certificate.check_rup on the normalised source
Models are checked by verify_model on the original bytes. Reported per source: verdict, which method, CPU; the SAT /
UNSAT split of the residual, and how many verdicts came within 20 / 60 s (reachable with a longer slot) vs later.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x252_random_truth run WORK x225-heldout6=DIR ...
Written by Opus (Claude Opus 5.5) for todo.md task X252.
"""
from collections import Counter
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x252-random-truth')
CAP = 300.0


def one(cfg):
    sid, path, work = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x160_weighted_probsat as X160
    import verify_certificate as VC
    import verify_model as VM
    raw = Path(path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    row = dict(id=sid, sha256=h, clauses=len(cnf))
    t0 = time.process_time()
    model, _ = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'x252:{h}'), t0 + CAP, True)
    row['probsat_cpu'] = round(time.process_time() - t0, 2)
    if model is not None:
        p = Path(work) / f'{h[:16]}.model.json'
        (Path(work) / f'{h[:16]}.cnf').write_bytes(raw)
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
        ok, why = VM.verify(p)
        row.update(verdict='SAT' if ok else f'model rejected {why}', method='probsat', cpu=row['probsat_cpu'])
        return row
    t1 = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), CAP)
    except (V93.Slice, TimeoutError):
        r = None
    row['cdcl_cpu'] = round(time.process_time() - t1, 2)
    if r is None:
        row.update(verdict='open', method=None, cpu=None)
        return row
    if r[0] == 'SAT':
        p = Path(work) / f'{h[:16]}.model.json'
        (Path(work) / f'{h[:16]}.cnf').write_bytes(raw)
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in r[1].items() if b))))
        ok, why = VM.verify(p)
        row.update(verdict='SAT' if ok else f'model rejected {why}', method='cdcl', cpu=row['cdcl_cpu'])
    else:
        t2 = time.process_time()
        ok, why = VC.check_rup(VC.normalize([list(c) for c in cnf]), [list(c) for c in r[1]])
        row.update(verdict='UNSAT' if ok else f'proof rejected {why}', method='cdcl', cpu=row['cdcl_cpu'],
                   proof_lines=len(r[1]), check_cpu=round(time.process_time() - t2, 2))
    return row


def run(work, *pairs):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    items = []
    for res, d in (x.split('=') for x in pairs):
        rows = [json.loads(l) for l in open(f'experiments/results/{res}/run.jsonl')]
        cand = [a for a in rows[0] if isinstance(rows[0][a], dict) and 'result' in rows[0][a] and a != 'v7j'][0]
        for r in rows:
            if r['family'] == 'random3' and r[cand]['result'] != 'certified':
                p = Path(d) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                items.append((f"{res}:{r['id']}", str(p), work))
    rows = []
    with Pool(3, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, items):
            rows.append(r)
            print(json.dumps(r), flush=True)
    rows.sort(key=lambda r: r['id'])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    cpu = lambda r: r['cpu'] if r.get('cpu') is not None else float('inf')
    s = dict(sources=len(rows), verdicts=dict(Counter(r['verdict'] for r in rows)),
             methods=dict(Counter((r['verdict'], r['method']) for r in rows).items().__iter__()) if False else {f'{v}/{m}': c for (v, m), c in Counter((r['verdict'], r['method']) for r in rows).items()},
             within_20s=sum(cpu(r) <= 20 for r in rows), within_60s=sum(cpu(r) <= 60 for r in rows),
             cpu_sat=sorted(r['cpu'] for r in rows if r['verdict'] == 'SAT'), cpu_unsat=sorted(r['cpu'] for r in rows if r['verdict'] == 'UNSAT'),
             rejected=[r['id'] for r in rows if 'rejected' in str(r['verdict'])])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], *sys.argv[3:])
