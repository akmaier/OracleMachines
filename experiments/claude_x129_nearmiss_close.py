"""X129: closing q-hidden near-misses (SAT near-miss, after X120).

X120: X109's frozen probSAT misses balanced q-hidden 3-SAT from n = 400 at exactly one unsatisfied clause. Three arms,
fixed before running, each one cold process with RLIMIT_CPU = 10 s, every model checked by verify_model:
  base      X120's probSAT (X109 parameters, exact minimum tracking)
  restart   the same walk, but every 200,000 flips the assignment is reset to the best one seen so far (fewest
            unsatisfied clauses; ties keep the earlier); a fresh walk from a near-miss
  phase     X120's probSAT for 6 s of CPU keeping the best assignment, then V89 CDCL for the rest of the clock with
            that assignment as its initial phases. V89's phases all start False and are saved, so the hint is applied
            by flipping the sign of every variable the best assignment sets true (V89 unchanged); a model is mapped
            back before checking
Inputs: X120's four q-hidden misses (regenerated deterministically, hashes compared with X120's ledger) and fresh
q-hidden instances (X120's generator, w = (0, 1, 0.6, 0.4), ratio 4.2) at n = 400, 800, 1600, five each, seeds
'x129q:<n>:<i>'.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x129_nearmiss_close WORKDIR
  python3 -m experiments.claude_x129_nearmiss_close one ARM CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X129.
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

import experiments.claude_x109_local_search as X109
import experiments.claude_x120_planted_nearmiss as X120

OUT = Path('experiments/results/x129-nearmiss-close')
RESTART = 200000


def walk(cnf, rng, say, restart=False, budget=None):
    """X120.probsat_min's loop; optionally resets to the best assignment every RESTART flips; returns
    (model or None, best assignment, best unsat, flips)."""
    nv = max(abs(l) for c in cnf for l in c)
    val = [False] + [rng.random() < 0.5 for _ in range(nv)]
    occ = [[] for _ in range(2 * nv + 2)]
    idx = lambda l: 2 * abs(l) + (l < 0)
    for ci, c in enumerate(cnf):
        for l in c:
            occ[idx(l)].append(ci)
    table = [(X109.EPS + b) ** -X109.CB for b in range(64)]

    def init():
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
        return ntrue, crit, brk, unsat, pos
    ntrue, crit, brk, unsat, pos = init()
    flips, best, best_val = 0, len(unsat), list(val)
    t0 = time.process_time()
    while unsat:
        if budget is not None and flips % 1000 == 0 and time.process_time() - t0 > budget:
            return None, best_val, best, flips
        if restart and flips and flips % RESTART == 0:
            val[:] = best_val
            ntrue, crit, brk, unsat, pos = init()
            if not unsat:
                break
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
        if len(unsat) < best:
            best, best_val = len(unsat), list(val)
            if best < 20:
                say(step='min', min_unsat=best, flips=flips)
        if flips % 200000 == 0:
            say(step='progress', flips=flips, unsat=len(unsat), min_unsat=best)
    return {v: val[v] for v in range(1, nv + 1)}, val, 0, flips


def worker(arm, cnf_path, outdir):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    rng = random.Random(f'x109:{Path(cnf_path).stem}')
    if arm == 'base':
        model, _, _, flips = walk(cnf, rng, say)
    elif arm == 'restart':
        model, _, _, flips = walk(cnf, rng, say, restart=True)
    else:
        model, best_val, best, flips = walk(cnf, rng, say, budget=6.0)
        if model is None:
            say(step='phase_handoff', min_unsat=best, flips=flips)
            flip = {v for v in range(1, len(best_val)) if best_val[v]}
            q = [tuple(-l if abs(l) in flip else l for l in c) for c in cnf]
            st, res = V89.cdcl(q, Counter())
            if st == 'SAT':
                model = {v: (not res.get(v, False)) if v in flip else bool(res.get(v, False)) for v in range(1, len(best_val))}
            else:
                say(final='unsat_claimed')
                return
    name = f'{Path(cnf_path).stem}__{arm}'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p = Path(outdir) / f'{name}.model.json'
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    say(final='model' if ok else 'rejected', flips=flips, reason=why)


def call(arm, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x129_nearmiss_close', 'one', arm, str(path), str(d)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    mins = [e['min_unsat'] for e in ev if 'min_unsat' in e]
    hand = next((e for e in ev if e.get('step') == 'phase_handoff'), None)
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), cpu=fin['cpu'] if fin else 10.0,
                min_unsat=0 if fin and fin['final'] == 'model' else (min(mins) if mins else None),
                handoff_min_unsat=hand['min_unsat'] if hand else None, solved_by_cdcl=bool(hand and fin and fin['final'] == 'model'))


def main(work):
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'out').mkdir(exist_ok=True)
    x120 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x120-planted-nearmiss/run.jsonl')}
    items = []
    for sid, r in sorted(x120.items()):
        if r['family'] == 'qhidden' and r['probsat']['result'] != 'model':
            n, i = r['n'], int(sid.rsplit('_', 1)[1])
            text = W6.dimacs(X120.planted(n, f'x120q:{n}:{i}', True)).encode()
            assert hashlib.sha256(text).hexdigest() == r['sha256'], sid
            p = work / 'src' / f'{sid}.cnf'
            p.write_bytes(text)
            items.append(dict(id=sid, set='x120_miss', n=n, sha256=r['sha256'], path=str(p)))
    for n in (400, 800, 1600):
        for i in range(5):
            text = W6.dimacs(X120.planted(n, f'x129q:{n}:{i}', True)).encode()
            p = work / 'src' / f'x129q_{n}_{i}.cnf'
            p.write_bytes(text)
            items.append(dict(id=p.stem, set='fresh', n=n, sha256=hashlib.sha256(text).hexdigest(), path=str(p)))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for it, r in zip(items, ex.map(lambda it: {a: call(a, it['path'], work / 'out') for a in ('base', 'restart', 'phase')}, items)):
            row = dict({k: v for k, v in it.items() if k != 'path'}, **r)
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], **{a: (row[a]['result'], row[a]['cpu'], row[a]['min_unsat']) for a in ('base', 'restart', 'phase')})), flush=True)
    s = {}
    for part in ('x120_miss', 'fresh_400', 'fresh_800', 'fresh_1600'):
        g = [r for r in rows if (r['set'] == part) or (part.startswith('fresh') and r['set'] == 'fresh' and r['n'] == int(part.split('_')[1]))]
        s[part] = dict(n=len(g), **{a: dict(models=sum(r[a]['result'] == 'model' for r in g),
                                            min_unsat_missed=sorted(r[a]['min_unsat'] for r in g if r[a]['result'] != 'model' and r[a]['min_unsat'] is not None))
                                     for a in ('base', 'restart', 'phase')},
                       phase_solved_by_cdcl=sum(r['phase']['solved_by_cdcl'] for r in g))
    s['rejected'] = sum(r[a]['result'] == 'rejected' for r in rows for a in ('base', 'restart', 'phase'))
    s['unsat_claimed'] = sum(r[a]['result'] == 'unsat_claimed' for r in rows for a in ('base', 'restart', 'phase'))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(sys.argv[1])
