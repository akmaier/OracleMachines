"""AB8: the full one-clock complement at the current calibration point (X149's 42 W6 misses of v7k), by family.

Inputs: every W6 source that X149's v7k did not certify (20 SAT, 22 UNSAT by generator truth), with the SHA-256 of its
W6 bytes checked against AA1's bytes_sha256. This includes the 21 UNSAT misses inherited from AA1's v7j and the Sinz source
02582 that moved between runs (AB5: a clock-edge source certified at 10.03 s in AA1).
Per source:
  family       the generator family (the name without its size / seed suffix)
  AA11 cell    the five AA11 gate predicates (sat_shape, pigeon, xor, split, random) and how many fire
  other runs   whether any other recorded full-W6 run certified it within 10 s: AA1 (v7j, v7), X175 (v7k11, v7j),
               X172 (v7k11t)
  fallbacks    two independent decisions outside the clock, each in its own process with a 120 s CPU limit and checked
               independently: V89 CDCL (an UNSAT answer's refutation checked by v6's RUP checker, a SAT answer's model
               on every clause) and X160's adaptive probSAT (model checked on every clause)
  stages       X149's v7k attempt log (route, result, CPU at each attempt) as the in-clock bottleneck evidence
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ab8_complement run W6DIR
  python3 -m experiments.claude_ab8_complement one SOLVER CNF   (fallback worker)
Written by Opus (Claude Opus 5.5) for todo.md task AB8.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import time

OUT = Path('experiments/results/ab8-complement')
LIMIT = 120


def family(name):
    return re.sub(r'(_renamed)?(_[0-9.]+)+$', '', name).replace('_sat', '')


def one(solver, path):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT + 30, LIMIT + 31))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t0 = time.process_time()
    if solver == 'probsat':
        import experiments.claude_x160_weighted_probsat as X160
        model, flips = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'ab8:{Path(path).stem}'), t0 + LIMIT, True)
        ok = model is not None and all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)
        print(json.dumps(dict(result='model' if ok else ('bad_model' if model else 'none'), cpu=round(time.process_time() - t0, 2))))
        return
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import verify_certificate_v6 as V6
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), LIMIT)
    except (V93.Slice, TimeoutError):
        r = None
    cpu = time.process_time() - t0
    if not r:
        print(json.dumps(dict(result='timeout', cpu=round(cpu, 2))))
    elif r[0] == 'UNSAT':
        proof = [list(c) for c in r[1]]
        if not proof or proof[-1]:
            proof.append([])
        t = time.process_time()
        ok, why = V6.check_rup(V6.V1.normalize([list(c) for c in cnf]), proof)
        print(json.dumps(dict(result='refuted' if ok else 'bad_proof', cpu=round(cpu, 2), check_cpu=round(time.process_time() - t, 2), lines=len(proof))))
    else:
        ok = all(any(r[1].get(abs(l)) == (l > 0) for l in c) for c in cnf)
        print(json.dumps(dict(result='model' if ok else 'bad_model', cpu=round(cpu, 2))))


def run(w6):
    import experiments.claude_aa11_partition as AA11
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    w6 = Path(w6)
    srcs = {s['id']: s for s in json.loads((w6 / 'sources.json').read_text())}
    x149 = [json.loads(l) for l in open('experiments/results/x149-v7k-w6/run.jsonl')]
    miss = [r for r in x149 if r['v7k']['result'] != 'certified']
    other = {}
    for path, arms in (('experiments/results/aa1-w6-transfer/run.jsonl', ('v7j', 'v7')), ('experiments/results/x175-v7k11/w6/run.jsonl', ('v7k11', 'v7j')),
                       ('experiments/results/x172-transcript-kind/w6_full.jsonl', ('v7k11t',))):
        for l in open(path):
            r = json.loads(l)
            for a in arms:
                if a in r and r[a].get('result') == 'certified':
                    other.setdefault(r['id'], []).append(f"{path.split('/')[2]}:{a}:{r[a].get('route')}:{r[a].get('cpu')}")
    byte_hash = {json.loads(l)['id']: json.loads(l)['bytes_sha256'] for l in open('experiments/results/aa1-w6-transfer/run.jsonl')}
    rows = []
    for r in miss:
        s = srcs[r['id']]
        raw = (w6 / 'src' / f"{r['id']}.cnf").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == byte_hash[r['id']], r['id']      # AA1's bytes_sha256 (sources.json's sha256 is another identity)
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        pred, _ = AA11.predicates(cnf)
        pv = {k: bool(pred[k]) for k in AA11.NAMES}
        rows.append(dict(id=r['id'], name=r['name'], family=family(r['name']), truth=r['truth'], bytes_sha256=byte_hash[r['id']], source_sha256=s['sha256'], clauses=len(cnf),
                         variables=max(abs(l) for c in cnf for l in c), aa11=pv, aa11_fired=sum(pv.values()),
                         aa11_cell='zero' if not any(pv.values()) else ('one' if sum(pv.values()) == 1 else 'multiple'),
                         other_runs=other.get(r['id'], []), x149_stages=r['v7k'].get('attempts')))
    jobs = [(i, sv) for i in range(len(rows)) for sv in ('cdcl', 'probsat')]

    def go(job):
        i, sv = job
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ab8_complement', 'one', sv, str(w6 / 'src' / f"{rows[i]['id']}.cnf")],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return i, sv, (ev[-1] if ev else dict(result='error', stderr=pr.stderr[-200:]))
    with ThreadPoolExecutor(4) as ex:
        for i, sv, res in ex.map(go, jobs):
            rows[i][sv] = res
            print(json.dumps(dict(id=rows[i]['id'], name=rows[i]['name'], solver=sv, **res)), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    fams = sorted({r['family'] for r in rows})
    decided = lambda r: (r['cdcl']['result'] in ('refuted', 'model')) or r['probsat']['result'] == 'model'
    s = dict(n=len(rows), sat=sum(r['truth'] is True for r in rows), unsat=sum(r['truth'] is False for r in rows),
             aa11_cells=dict(Counter(r['aa11_cell'] for r in rows)),
             by_family={f: dict(n=sum(r['family'] == f for r in rows), sat=sum(r['family'] == f and r['truth'] is True for r in rows),
                                fallback_decided=sum(r['family'] == f and decided(r) for r in rows),
                                other_runs_certified=sum(r['family'] == f and bool(r['other_runs']) for r in rows)) for f in fams},
             fallback=dict(cdcl=dict(Counter(r['cdcl']['result'] for r in rows)), probsat=dict(Counter(r['probsat']['result'] for r in rows)),
                           decided=sum(decided(r) for r in rows), wrong=sum((r['cdcl']['result'] == 'refuted' and r['truth'] is True) or
                                                                           ((r['cdcl']['result'] == 'model' or r['probsat']['result'] == 'model') and r['truth'] is False) for r in rows)),
             certified_by_other_runs=[(r['id'], r['name'], r['other_runs']) for r in rows if r['other_runs']])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        one(*sys.argv[2:4])
