"""X137: a probSAT progress probe as a SAT predictor (SAT witness, after X128).

X128: no clause-shape gate separates W6's planted sat_* from pigeon-like UNSAT. Probe, fixed and committed before any
measurement:
  probe(cnf) = X109's probSAT step rule (frozen c_b = 2.3, eps = 1; seed 'x137:<sha256 of the bytes>') for at most
               20,000 flips with exact minimum tracking; predict SAT iff it finds a model or its minimum number of
               unsatisfied clauses is <= max(1, 0.002 m) (m = number of clauses); probe CPU recorded
Measured on X116's 332 W6 sources (302 late + 30 controls), whose truth is known, including X116's 9 probSAT gains and
29 UNSAT losses. Reported: precision / recall of 'predict SAT' by truth, how many gains it keeps and how many losses it
admits, and the probe's CPU. If it admits no loss, a gated policy is the next step (not run here).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x137_probe_gate W6DIR
  python3 -m experiments.claude_x137_probe_gate one CNF   (worker, RLIMIT_CPU = 10 s)
Written by Opus (Claude Opus 5.5) for todo.md task X137.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x137-probe-gate')
FLIPS, FRACTION = 20000, 0.002


def probe(cnf, rng):
    """X109.probsat's loop stopped after FLIPS flips; returns (model found, minimum unsatisfied clauses, flips)."""
    import experiments.claude_x109_local_search as X109
    nv = max(abs(l) for c in cnf for l in c)
    val = [False] + [rng.random() < 0.5 for _ in range(nv)]
    occ = [[] for _ in range(2 * nv + 2)]
    idx = lambda l: 2 * abs(l) + (l < 0)
    for ci, c in enumerate(cnf):
        for l in c:
            occ[idx(l)].append(ci)
    ntrue, crit, brk = [0] * len(cnf), [0] * len(cnf), [0] * (nv + 1)
    unsat, pos = [], [-1] * len(cnf)
    for ci, c in enumerate(cnf):
        t = [l for l in c if val[abs(l)] == (l > 0)]
        ntrue[ci] = len(t)
        if not t:
            pos[ci] = len(unsat)
            unsat.append(ci)
        elif len(t) == 1:
            crit[ci] = abs(t[0])
            brk[abs(t[0])] += 1
    table = [(X109.EPS + b) ** -X109.CB for b in range(64)]
    flips, best = 0, len(unsat)
    while unsat and flips < FLIPS:
        ci = unsat[rng.randrange(len(unsat))]
        c = cnf[ci]
        ws = [table[brk[abs(l)]] if brk[abs(l)] < 64 else 0.0 for l in c]
        r = rng.random() * sum(ws)
        k = 0
        while k < len(c) - 1 and r >= ws[k]:
            r -= ws[k]
            k += 1
        v = abs(c[k])
        flips += 1
        val[v] = not val[v]
        now_true, now_false = (2 * v) if val[v] else (2 * v + 1), (2 * v + 1) if val[v] else (2 * v)
        for cj in occ[now_true]:
            ntrue[cj] += 1
            if ntrue[cj] == 1:
                j = pos[cj]
                last = unsat.pop()
                if last != cj:
                    unsat[j] = last
                    pos[last] = j
                pos[cj] = -1
                crit[cj] = v
                brk[v] += 1
            elif ntrue[cj] == 2:
                brk[crit[cj]] -= 1
        for cj in occ[now_false]:
            ntrue[cj] -= 1
            if ntrue[cj] == 0:
                pos[cj] = len(unsat)
                unsat.append(cj)
                brk[v] -= 1
            elif ntrue[cj] == 1:
                w = next(abs(l) for l in cnf[cj] if val[abs(l)] == (l > 0))
                crit[cj] = w
                brk[w] += 1
        best = min(best, len(unsat))
    return not unsat, (0 if not unsat else best), flips


def worker(cnf_path):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    found, best, flips = probe(cnf, random.Random(f'x137:{hashlib.sha256(raw).hexdigest()}'))
    print(json.dumps(dict(model=found, min_unsat=best, m=len(cnf), predict_sat=found or best <= max(1, FRACTION * len(cnf)),
                          flips=flips, probe_cpu=round(time.process_time() - t0, 3))), flush=True)


def call(path):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x137_probe_gate', 'one', str(path)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(error='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', predict_sat=False)


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    x116 = [json.loads(l) for l in open('experiments/results/x116-policy-v7h/run.jsonl')]
    ok = lambda r, a: r[a]['result'] == 'certified'
    with ThreadPoolExecutor(3) as ex:
        res = list(ex.map(lambda r: call(Path(w6) / 'src' / f"{r['id']}.cnf"), x116))
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for r, p in zip(x116, res):
            row = dict(id=r['id'], name=r['name'], set=r['set'], truth=r['truth'], gain=ok(r, 'v7h') and not ok(r, 'v7g'),
                       loss=ok(r, 'v7g') and not ok(r, 'v7h'), **p)
            rows.append(row)
            f.write(json.dumps(row) + '\n')
    pos = [r for r in rows if r['predict_sat']]
    s = dict(n=len(rows), predicted_sat=len(pos), predicted_sat_true=sum(r['truth'] == 'True' for r in pos), predicted_sat_false=sum(r['truth'] == 'False' for r in pos),
             sat_total=sum(r['truth'] == 'True' for r in rows), precision=round(sum(r['truth'] == 'True' for r in pos) / max(1, len(pos)), 3),
             recall=round(sum(r['truth'] == 'True' for r in pos) / max(1, sum(r['truth'] == 'True' for r in rows)), 3),
             gains_kept=[r['name'] for r in rows if r['gain'] and r['predict_sat']], gains_missed=[r['name'] for r in rows if r['gain'] and not r['predict_sat']],
             losses_admitted=[r['name'] for r in rows if r['loss'] and r['predict_sat']],
             unsat_admitted=sorted(r['name'] for r in pos if r['truth'] == 'False'),
             probe_cpu_median=sorted(r.get('probe_cpu', 10.0) for r in rows)[len(rows) // 2], probe_cpu_max=max(r.get('probe_cpu', 10.0) for r in rows),
             errors=sum('error' in r for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(sys.argv[2])
    else:
        main(sys.argv[1])
