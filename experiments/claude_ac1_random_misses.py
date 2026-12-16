"""AC1: classify the 12 random3 joint misses of X253 offline (independent model search and CDCL, 600 s each).

X253's frozen ledger (experiments/results/x253-heldout13/j3/run.jsonl) has 12 random3 rows that neither v7k23 nor v7j
decided within 10 s. Step 1 joins them to X252's offline verdicts by full SHA-256 of the source bytes (X252 covered the
random residual of X225-X250, so a transfer needs an identical byte string). Step 2 runs, for every row without a
transferred label, two independent arms in fresh processes, offline (no 10 s clock):
  model    X160's adaptive probSAT, 600 s
  cdcl     V89 CDCL, 600 s
Discovery and checking are timed separately: a model is checked by verify_model on the original bytes, a refutation's
RUP proof by verify_certificate.check_rup on the normalised source. Each row ends with a checked model, a checked proof
or an explicit 'unknown'. These offline classifications are kept apart from the ten-second ledger (nothing in X253's
results is changed).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ac1_random_misses run X253WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task AC1.
"""
from collections import Counter
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/ac1-random-misses')
CAP = 600.0


def arm(cfg):
    sid, path, kind, work = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x160_weighted_probsat as X160
    import verify_certificate as VC
    import verify_model as VM
    raw = Path(path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    row = dict(id=sid, sha256=h, arm=kind)
    t0 = time.process_time()
    if kind == 'model':
        model, _ = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'ac1:{h}'), t0 + CAP, True)
        row['discovery_cpu'] = round(time.process_time() - t0, 2)
        if model is None:
            row['result'] = 'none'
            return row
        d = Path(work)
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        p = d / f'{h[:16]}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
        t1 = time.process_time()
        ok, why = VM.verify(p)
        row.update(result='SAT' if ok else f'model rejected {why}', check_cpu=round(time.process_time() - t1, 2))
        return row
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), CAP)
    except (V93.Slice, TimeoutError):
        r = None
    row['discovery_cpu'] = round(time.process_time() - t0, 2)
    if r is None:
        row['result'] = 'none'
        return row
    t1 = time.process_time()
    if r[0] == 'SAT':
        d = Path(work)
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        p = d / f'{h[:16]}.cdclmodel.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in r[1].items() if b))))
        ok, why = VM.verify(p)
        row.update(result='SAT' if ok else f'model rejected {why}', check_cpu=round(time.process_time() - t1, 2))
    else:
        ok, why = VC.check_rup(VC.normalize([list(c) for c in cnf]), [list(c) for c in r[1]])
        row.update(result='UNSAT' if ok else f'proof rejected {why}', proof_lines=len(r[1]), check_cpu=round(time.process_time() - t1, 2))
    return row


def run(x253work, work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/x253-heldout13/j3/run.jsonl')]
    miss = [r for r in rows if r['family'] == 'random3' and r['v7k23']['result'] != 'certified' and r['v7j']['result'] != 'certified']
    x252 = {r['sha256']: r for r in map(json.loads, open('experiments/results/x252-random-truth/run.jsonl'))}
    items, transferred = [], {}
    for r in miss:
        p = Path(x253work) / 'src' / f"{r['id']}.cnf"
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert h == r['sha256'], r['id']
        if h in x252:
            transferred[r['id']] = x252[h]['verdict']
        else:
            items += [(r['id'], str(p), k, work) for k in ('model', 'cdcl')]
    with Pool(3, maxtasksperchild=1) as pool:
        res = []
        for x in pool.imap_unordered(arm, items):
            res.append(x)
            print(json.dumps(x), flush=True)
    res.sort(key=lambda x: (x['id'], x['arm']))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in res))
    per = {}
    for r in miss:
        a = {x['arm']: x for x in res if x['id'] == r['id']}
        verdicts = {x['result'] for x in a.values() if x['result'] in ('SAT', 'UNSAT')}
        per[r['id']] = dict(sha256=r['sha256'], transferred=transferred.get(r['id']),
                            verdict=transferred.get(r['id']) or (verdicts.pop() if len(verdicts) == 1 else 'conflict' if verdicts else 'unknown'),
                            model=dict((k, a['model'].get(k)) for k in ('result', 'discovery_cpu', 'check_cpu')) if 'model' in a else None,
                            cdcl=dict((k, a['cdcl'].get(k)) for k in ('result', 'discovery_cpu', 'check_cpu', 'proof_lines')) if 'cdcl' in a else None)
    s = dict(misses=len(miss), transferred_by_hash=len(transferred), verdicts=dict(Counter(v['verdict'] for v in per.values())),
             rejected=[x for x in res if 'rejected' in str(x['result'])], per_source=per)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'per_source'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
