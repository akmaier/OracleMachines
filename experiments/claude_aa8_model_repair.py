"""AA8: can v7j's W6 SAT misses reuse a previously verified model after a small, checkable edit?

Misses: the 24 W6 SAT sources v7j (X125 v7i) did not certify in AA1. Solved pool: every W6 SAT source v7j certified in
AA1 with a verified model on disk (oracle-model-1, re-checked by verify_model before use).
Per miss, one cold process with RLIMIT_CPU = 10 s for the whole route (search included):
  features   (variables, clauses, clause-width histogram, name family = alias with trailing numbers removed); the pool's
             features are an index built once over the solved pool (its CPU reported separately, amortized over misses);
             the miss's own features, the ranking and everything after are inside the miss's clock
  neighbours the 16 pool sources nearest by feature distance (same family first)
  edit map   per neighbour, in order:
               identity   same variable count: the map is the identity, the edit is the symmetric difference of the
                          normalized clause sets (added / removed clauses listed and re-derived by the checker)
               renaming   same variable and clause counts: 2-colour refinement on the literal-clause graph of both
                          formulas; if every variable's colour is unique and the induced signed bijection maps the
                          neighbour's clause set exactly onto the miss's, the map is accepted (checked clause by clause)
  repair     the neighbour's model is transported through the map and used as the start of X109's probSAT walk on the
             miss (remaining clock); a model is checked by verify_model on the miss's bytes
Comparators: cold V89 CDCL and cold X109 probSAT, 10 s each (X109's worker).
Reported per miss: neighbours tried, maps found (kind, edit size), unsatisfied clauses of the transported model, result
and CPU, including every failed search.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa8_model_repair W6DIR AA1CERTS WORKDIR
  python3 -m experiments.claude_aa8_model_repair one MISSID W6DIR AA1CERTS OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task AA8.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import time

OUT = Path('experiments/results/aa8-model-repair')
K = 16


def family(name):
    return re.sub(r'[_\d.]+$', '', re.sub(r'(_\d+(\.\d+)?)+$', '', name or ''))


def features(cnf):
    vs = {abs(l) for c in cnf for l in c}
    w = Counter(len(c) for c in cnf)
    return dict(n=len(vs), m=len(cnf), w={k: v for k, v in w.items()})


def fdist(a, b):
    ws = set(a['w']) | set(b['w'])
    return abs(a['n'] - b['n']) / max(1, a['n']) + abs(a['m'] - b['m']) / max(1, a['m']) + \
        sum(abs(a['w'].get(k, 0) - b['w'].get(k, 0)) for k in ws) / max(1, a['m'])


def refine(cnf, rounds=6):
    """Colour refinement on literals: start by (occurrence count, sign-free), refine by multiset of clause signatures."""
    occ = defaultdict(list)
    for i, c in enumerate(cnf):
        for l in c:
            occ[l].append(i)
    vs = sorted({abs(l) for c in cnf for l in c})
    col = {l: (len(occ[l]),) for v in vs for l in (v, -v)}
    for _ in range(rounds):
        csig = [tuple(sorted(col[l] for l in c)) for c in cnf]
        col = {l: hash((col[l], tuple(sorted(csig[i] for i in occ[l])))) for l in col}
    return col


def renaming(src, dst):
    """Signed bijection src var -> dst literal from refinement colours, or None; verified on the clause sets."""
    cs, cd = refine(src), refine(dst)
    vs = sorted({abs(l) for c in src for l in c})
    vd = sorted({abs(l) for c in dst for l in c})
    if len(vs) != len(vd):
        return None
    byc = defaultdict(list)
    for v in vd:
        byc[cd[v]].append(v)
        byc[cd[-v]].append(-v)
    m = {}
    for v in vs:
        cand = byc.get(cs[v], [])
        if len(cand) != 1:
            return None
        m[v] = cand[0]
    if len({abs(x) for x in m.values()}) != len(m):
        return None
    img = {frozenset((1 if l > 0 else -1) * m[abs(l)] for l in c) for c in src}
    return m if img == {frozenset(c) for c in dst} else None


def walk_from(cnf, init, rng, budget):
    import experiments.claude_x109_local_search as X109
    nv = max(abs(l) for c in cnf for l in c)
    val = [False] + [bool(init.get(v, rng.random() < 0.5)) for v in range(1, nv + 1)]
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
    start_unsat = len(unsat)
    table = [(X109.EPS + b) ** -X109.CB for b in range(64)]
    t0, flips = time.process_time(), 0
    while unsat:
        if flips % 1000 == 0 and time.process_time() - t0 > budget:
            return None, start_unsat, flips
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
        nt, nf = (2 * v) if val[v] else (2 * v + 1), (2 * v + 1) if val[v] else (2 * v)
        for cj in occ[nt]:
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
        for cj in occ[nf]:
            ntrue[cj] -= 1
            if ntrue[cj] == 0:
                pos[cj] = len(unsat)
                unsat.append(cj)
                brk[v] -= 1
            elif ntrue[cj] == 1:
                w = next(abs(l) for l in cnf[cj] if val[abs(l)] == (l > 0))
                crit[cj] = w
                brk[w] += 1
    return {v: val[v] for v in range(1, nv + 1)}, start_unsat, flips


def worker(miss_id, w6, certs, outdir):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    srcs = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    pool = json.loads((Path(outdir) / 'pool.json').read_text())
    read = lambda sid: [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f'{sid}.cnf').read_bytes())]
    raw = (Path(w6) / 'src' / f'{miss_id}.cnf').read_bytes()
    miss = [tuple(c) for c in VM.read_dimacs(raw)]
    fm = features(miss)
    fm['w'] = {str(k): v for k, v in fm['w'].items()}
    fam = family((srcs[miss_id].get('aliases') or [{}])[0].get('name'))
    cands = []
    for pid, fp in pool.items():
        cands.append((family((srcs[pid].get('aliases') or [{}])[0].get('name')) != fam, fdist(fm, fp), pid, fp))
    cands.sort()
    say(step='features', pool=len(pool))
    mset = {frozenset(c) for c in miss}
    tried = []
    for _, d, pid, fp in cands[:K]:
        nb = read(pid)
        mp, kind, edit = None, None, None
        if fp['n'] == fm['n']:
            nset = {frozenset(c) for c in nb}
            mp, kind, edit = {v: v for v in range(1, fm['n'] + 1)}, 'identity', len(nset ^ mset)
        if fp['n'] == fm['n'] and fp['m'] == fm['m']:
            rn = renaming(nb, miss)
            if rn is not None:
                mp, kind, edit = rn, 'renaming', 0
        if mp is None:
            tried.append(dict(neighbour=pid, map=None))
            continue
        model = json.loads((Path(certs) / f'{pid}__v7j.model.json').read_text())
        true = set(model['true'])
        init = {}
        for v, w in mp.items():
            b = v in true
            init[abs(w)] = b if w > 0 else not b
        remaining = 10 - time.process_time() - 0.3
        if remaining <= 0.2:
            tried.append(dict(neighbour=pid, map=kind, edit=edit, skipped='clock'))
            break
        found, start_unsat, flips = walk_from(miss, init, random.Random(f'aa8:{miss_id}:{pid}'), min(remaining, 3.0))
        tried.append(dict(neighbour=pid, map=kind, edit=edit, start_unsat=start_unsat, flips=flips, model=found is not None))
        say(step='try', **tried[-1])
        if found is not None:
            name = f'{miss_id}__aa8'
            (Path(outdir) / f'{name}.cnf').write_bytes(raw)
            p = Path(outdir) / f'{name}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), true=sorted(v for v, b in found.items() if b))))
            ok, why = VM.verify(p)
            say(final='model' if ok else 'rejected', neighbour=pid, map=kind, edit=edit, tried=len(tried))
            return
    say(final='no repair', tried=len(tried), maps=sum(t.get('map') is not None for t in tried))


def call(args):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_aa8_model_repair', 'one'] + [str(a) for a in args], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    tries = [e for e in ev if e.get('step') == 'try']
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), cpu=fin['cpu'] if fin else 10.0,
                tries=tries, final=fin, stderr=None if fin or pr.returncode in (-24, -9, 152, 137) else pr.stderr[-200:])


def main(w6, certs, work):
    import experiments.claude_x109_local_search as X109
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    R = [json.loads(l) for l in open('experiments/results/aa1-w6-transfer/run.jsonl')]
    misses = [r for r in R if r['truth'] is True and r['v7j']['result'] != 'certified']
    pool = {}
    t0 = time.process_time()
    for r in R:
        if r['truth'] is True and r['v7j']['result'] == 'certified' and (Path(certs) / f"{r['id']}__v7j.model.json").exists():
            ok, _ = VM.verify(Path(certs) / f"{r['id']}__v7j.model.json")
            if ok:
                fp = features([tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{r['id']}.cnf").read_bytes())])
                fp['w'] = {str(k): v for k, v in fp['w'].items()}
                pool[r['id']] = fp
    index_cpu = time.process_time() - t0
    (work / 'pool.json').write_text(json.dumps(pool))

    def one(r):
        rep = call([r['id'], w6, certs, work])
        cd = X109.call('cdcl', Path(w6) / 'src' / f"{r['id']}.cnf", work)
        ps = X109.call('probsat', Path(w6) / 'src' / f"{r['id']}.cnf", work)
        return dict(id=r['id'], name=r['name'], repair=rep, cdcl=dict(result=cd['result'], cpu=cd['cpu']), probsat=dict(result=ps['result'], cpu=ps['cpu']))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(one, misses):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            fin = row['repair']['final'] or {}
            print(json.dumps(dict(name=row['name'], repair=(row['repair']['result'], row['repair']['cpu'], fin.get('neighbour'), fin.get('map'), fin.get('edit')),
                                  maps=[(t.get('map'), t.get('edit'), t.get('start_unsat')) for t in row['repair']['tries']][:4],
                                  cdcl=(row['cdcl']['result'], row['cdcl']['cpu']), probsat=(row['probsat']['result'], row['probsat']['cpu']))), flush=True)
    s = dict(misses=len(rows), pool=len(pool), index_cpu=round(index_cpu, 2), repaired=sum(r['repair']['result'] == 'model' for r in rows),
             cdcl=sum(r['cdcl']['result'] == 'model' for r in rows), probsat=sum(r['probsat']['result'] == 'model' for r in rows),
             repair_only=[r['name'] for r in rows if r['repair']['result'] == 'model' and r['cdcl']['result'] != 'model' and r['probsat']['result'] != 'model'],
             rejected=sum(r['repair']['result'] == 'rejected' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    else:
        main(*sys.argv[1:4])
