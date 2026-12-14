"""X173: the random 3-CNF threshold residual (SAT near-miss).

X153: random_0, 3, 4, 7 (n = 200, 852 clauses, ratio 4.26, seed 'x153:r:<i>') are certified by neither v7k6 nor v7j.
Here each of these 4 and 20 fresh draws (same generator, seed 'x173:r:<i>') gets two 600 s CPU runs, each in its own
process:
  probsat  X160's adaptive-weight probSAT (breakout weights, c_b = 2.3), seed 'x173:<id>'; reports CPU to model, and
           for unresolved runs the minimum number of violated clauses seen and the CPU when it was first reached
  cdcl     V89's CDCL; an UNSAT answer's refutation is checked by v6's RUP checker (v1 semantics) on the input
Every model is checked against every clause.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x173_random_residual run
  python3 -m experiments.claude_x173_random_residual one ARM ID   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X173.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x173-random-residual')
SLICE = 600
CB, EPS = 2.3, 1.0
X153_RESIDUAL = (0, 3, 4, 7)


def draw(sid):
    tag, i = sid.rsplit('_', 1)
    rng = random.Random(f'{tag}:r:{i}')
    return [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, 201), 3)) for _ in range(852)]


def ids():
    return [f'x153_{i}' for i in X153_RESIDUAL] + [f'x173_{i}' for i in range(20)]


def wprobsat_min(cnf, rng, deadline, t0):
    """X160's adaptive wprobsat with the minimum violated count tracked."""
    nv = max(abs(l) for c in cnf for l in c)
    val = [False] + [rng.random() < 0.5 for _ in range(nv)]
    occ = [[] for _ in range(2 * nv + 2)]
    idx = lambda l: 2 * abs(l) + (l < 0)
    for ci, c in enumerate(cnf):
        for l in c:
            occ[idx(l)].append(ci)
    w = [1] * len(cnf)
    ntrue = [0] * len(cnf)
    crit = [0] * len(cnf)
    brk = [0.0] * (nv + 1)
    unsat, pos = [], [-1] * len(cnf)
    for ci, c in enumerate(cnf):
        t = [l for l in c if val[abs(l)] == (l > 0)]
        ntrue[ci] = len(t)
        if not t:
            pos[ci] = len(unsat)
            unsat.append(ci)
        elif len(t) == 1:
            crit[ci] = abs(t[0])
            brk[abs(t[0])] += w[ci]
    flips = 0
    best, best_t = len(unsat), 0.0
    while unsat:
        if len(unsat) < best:
            best, best_t = len(unsat), time.process_time() - t0
        if (flips & 1023) == 0 and time.process_time() > deadline:
            return None, flips, best, best_t
        if flips and flips % 2000 == 0:
            for ci in unsat:
                w[ci] += 1
        ci = unsat[rng.randrange(len(unsat))]
        c = cnf[ci]
        ps = [(EPS + brk[abs(l)]) ** -CB for l in c]
        r = rng.random() * sum(ps)
        for l, p in zip(c, ps):
            r -= p
            if r <= 0:
                break
        v = abs(l)
        val[v] = not val[v]
        flips += 1
        tl = v if val[v] else -v
        for cj in occ[idx(tl)]:
            ntrue[cj] += 1
            if ntrue[cj] == 1:
                p = pos[cj]
                last = unsat.pop()
                if last != cj:
                    unsat[p] = last
                    pos[last] = p
                pos[cj] = -1
                crit[cj] = v
                brk[v] += w[cj]
            elif ntrue[cj] == 2:
                brk[crit[cj]] -= w[cj]
                crit[cj] = 0
        for cj in occ[idx(-tl)]:
            ntrue[cj] -= 1
            if ntrue[cj] == 0:
                brk[v] -= w[cj]
                crit[cj] = 0
                pos[cj] = len(unsat)
                unsat.append(cj)
            elif ntrue[cj] == 1:
                u = next(l2 for l2 in cnf[cj] if val[abs(l2)] == (l2 > 0))
                crit[cj] = abs(u)
                brk[abs(u)] += w[cj]
    return {v: val[v] for v in range(1, nv + 1)}, flips, 0, time.process_time() - t0


def one(arm, sid):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (SLICE + 60, SLICE + 61))
    sys.path.insert(0, 'verifier')
    cnf = draw(sid)
    t0 = time.process_time()
    if arm == 'probsat':
        model, flips, best, best_t = wprobsat_min(cnf, random.Random(f'x173:{sid}'), t0 + SLICE, t0)
        ok = model is not None and all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)
        print(json.dumps(dict(id=sid, arm=arm, result='model' if ok else ('bad_model' if model else 'none'), cpu=round(time.process_time() - t0, 2),
                              flips=flips, min_unsat=best, min_unsat_cpu=round(best_t, 2))))
        return
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import verify_certificate_v6 as V6
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), SLICE)
    except (V93.Slice, TimeoutError):
        r = None
    cpu = time.process_time() - t0
    if not r:
        print(json.dumps(dict(id=sid, arm=arm, result='timeout', cpu=round(cpu, 2))))
        return
    if r[0] == 'UNSAT':
        proof = [list(c) for c in r[1]]
        if not proof or proof[-1]:
            proof.append([])
        t = time.process_time()
        ok, why = V6.check_rup(cnf, proof)
        print(json.dumps(dict(id=sid, arm=arm, result='refuted' if ok else 'bad_proof', reason=why, cpu=round(cpu, 2), lines=len(proof),
                              check_cpu=round(time.process_time() - t, 2))))
        return
    model = r[1] if len(r) > 1 else None
    ok = isinstance(model, dict) and all(any(model.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    print(json.dumps(dict(id=sid, arm=arm, result='model' if ok else f'sat_unchecked:{r[0]}', cpu=round(cpu, 2))))


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(a, s) for s in ids() for a in ('probsat', 'cdcl')]

    def go(job):
        a, s = job
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x173_random_residual', 'one', a, s], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return ev[-1] if ev else dict(id=s, arm=a, result='error', stderr=pr.stderr[-300:])
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(go, jobs):
            r['sha256'] = hashlib.sha256(json.dumps(draw(r['id'])).encode()).hexdigest()
            rows.append(r)
            print(json.dumps(r), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    by = {}
    for r in rows:
        by.setdefault(r['id'], {})[r['arm']] = r
    status = {s: ('SAT' if any(x['result'] == 'model' for x in d.values()) else 'UNSAT' if any(x['result'] == 'refuted' for x in d.values()) else 'open')
              for s, d in by.items()}
    tm = sorted(d['probsat']['cpu'] for d in by.values() if d['probsat']['result'] == 'model')
    s = dict(n=len(by), status=Counter(status.values()), x153_residual={s: status[s] for s in by if s.startswith('x153')},
             probsat_models=len(tm), probsat_cpu_to_model=tm, cdcl=Counter(d['cdcl']['result'] for d in by.values()),
             cdcl_refuted_cpu=sorted(d['cdcl']['cpu'] for d in by.values() if d['cdcl']['result'] == 'refuted'),
             cdcl_model_cpu=sorted(d['cdcl']['cpu'] for d in by.values() if d['cdcl']['result'] == 'model'),
             open_min_unsat={s: d['probsat'].get('min_unsat') for s, d in by.items() if status[s] == 'open'},
             bad=sum(x['result'] in ('bad_model', 'bad_proof', 'error') or x['result'].startswith('sat_unchecked') for x in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run()
    else:
        one(sys.argv[2], sys.argv[3])
