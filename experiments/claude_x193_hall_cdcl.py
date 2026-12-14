"""X193: CDCL with Hall-violation learning on shaped-Hall SAT (cdcl_hall).

X186: at a = 400, adaptive probSAT finds models up to noise rate 1 within 120 s (and 1 / 5 at rate 2), V89 CDCL degrades
already at rate 1, and a complete Hall-pruned search without learning finds none at any rate.
cdcl_hall = V89's CDCL (copied; V89 is unchanged) plus a matching propagator over X151's blindly recovered structure
(edge variable -> (left u, right w)):
  at every propagation fixpoint before a decision, a matching on the live (not false) edges is repaired incrementally
  (left vertices whose matched edge became false are re-augmented by an alternating search); if a left vertex cannot be
  augmented, the left vertices S reached by its search have |N_live(S)| = |S| - 1 (a Hall violator), and the clause
  OR{ x(u, w) : u in S, w not in N_live(S) } -- every literal currently false -- is added as the conflict and analysed
  by the usual first-UIP learning (after backtracking to its highest level)
The Hall clause follows from the input (every perfect matching uses an edge of S outside N_live(S)), so models are
unaffected; UNSAT answers carry no proof here and are not used. Every model is checked against every clause.
Inputs: X186's 20 instances (V54 a = 400, rates 0.5 / 1 / 1.5 / 2, 5 seeds; regenerated, hashes compared with X186's
run.jsonl) and W6's four uncertified a = 400 SAT sources; 120 s CPU each, one process each, 4 jobs; compared with
X186's probSAT / CDCL / Hall-search results on the same instances.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x193_hall_cdcl run W6DIR WORK
  python3 -m experiments.claude_x193_hall_cdcl one CNF ID   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X193.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import heapq
import json
from pathlib import Path
import random
import subprocess
import sys
import time

import experiments.claude_v36_cdcl_rup as V36

OUT = Path('experiments/results/x193-hall-cdcl')
LIMIT = 120


def cdcl_hall(clauses, work, edge=None):
    names = sorted({abs(l) for c in clauses for l in c})
    idx = {v: i + 1 for i, v in enumerate(names)}
    n = len(names)

    def enc(l):
        return 2 * idx[abs(l)] + (l < 0)

    def dec(x):
        v = names[(x >> 1) - 1]
        return -v if x & 1 else v
    val = [0] * (2 * n + 2)                  # per literal: 1 true, -1 false, 0 free
    level = [0] * (n + 1)
    reason = [-1] * (n + 1)
    phase = [False] * (n + 1)
    act = [0.0] * (n + 1)
    inc = 1.0
    trail, lim = [], []
    cls, watches = [], [[] for _ in range(2 * n + 2)]
    proof = []
    heap = [(0.0, v) for v in range(1, n + 1)]
    heapq.heapify(heap)
    hall = edge is not None
    pending = [None]
    if hall:                                  # X193: matching over edge literals (positive literal = edge used)
        adj = defaultdict(list)               # u -> [(w, x)]
        for var, (u, w) in edge.items():
            if var in idx:
                adj[u].append((w, 2 * idx[var]))
        Ls = sorted(adj)
        mate_l, mate_r = {}, {}               # u -> (w, x), w -> u

    def augment(u0):
        """Alternating search from free left vertex u0 over live (not false) edges: (True, None, None) after
        augmenting, or (False, S, N(S)) with S the reached left vertices and N(S) their live neighbours, all matched
        within S \\ {u0}: |N(S)| = |S| - 1, a Hall violator."""
        par, seenr, stack, S = {}, set(), [u0], {u0}
        while stack:
            u = stack.pop()
            for w, x in adj[u]:
                if val[x] == -1 or w in seenr:
                    continue
                seenr.add(w)
                par[w] = (u, x)
                if w not in mate_r:
                    while True:
                        pu, px = par[w]
                        prev = mate_l.get(pu)
                        mate_l[pu] = (w, px)
                        mate_r[w] = pu
                        if pu == u0:
                            return True, None, None
                        w = prev[0]
                u2 = mate_r[w]
                if u2 not in S:
                    S.add(u2)
                    stack.append(u2)
        return False, S, seenr

    def hall_conflict():
        """Repair the matching after assignments; on a Hall violator S return the clause of S's edges leaving N(S)
        (all currently false; every perfect matching uses one of them, so the clause follows from the input)."""
        for u in Ls:
            m = mate_l.get(u)
            if m is not None and val[m[1]] == -1:
                del mate_l[u]
                if mate_r.get(m[0]) == u:
                    del mate_r[m[0]]
        for u in Ls:
            if u in mate_l:
                continue
            ok, S, NS = augment(u)
            if not ok:
                work['x193_hall'] += 1
                return [x for s in S for w, x in adj[s] if w not in NS]
        return None

    def assign(x, r):
        val[x] = 1
        val[x ^ 1] = -1
        v = x >> 1
        level[v] = len(lim)
        reason[v] = r
        trail.append(x)

    def add(c):
        ci = len(cls)
        cls.append(c)
        if len(c) >= 2:
            watches[c[0]].append(ci)
            watches[c[1]].append(ci)
        return ci

    qhead = 0

    def propagate():
        nonlocal qhead
        _val, _cls, _watches, _trail, _level, _reason = val, cls, watches, trail, level, reason
        q = qhead
        nlim = len(lim)
        while q < len(_trail):
            fl = _trail[q] ^ 1                    # the literal that became false
            q += 1
            ws = _watches[fl]
            j = 0
            nws = len(ws)
            while j < nws:
                ci = ws[j]
                c = _cls[ci]
                if c[0] == fl:
                    c[0], c[1] = c[1], fl
                first = c[0]
                if _val[first] == 1:
                    j += 1
                    continue
                for k in range(2, len(c)):
                    if _val[c[k]] != -1:
                        c[1], c[k] = c[k], fl
                        _watches[c[1]].append(ci)
                        nws -= 1
                        ws[j] = ws[nws]
                        ws.pop()
                        break
                else:
                    if _val[first] == -1:
                        qhead = q
                        return ci
                    _val[first] = 1
                    _val[first ^ 1] = -1
                    v = first >> 1
                    _level[v] = nlim
                    _reason[v] = ci
                    _trail.append(first)
                    j += 1
        qhead = q
        return None

    def backtrack(lvl):
        nonlocal qhead
        while len(lim) > lvl:
            start = lim.pop()
            while len(trail) > start:
                x = trail.pop()
                v = x >> 1
                phase[v] = not (x & 1)
                val[x] = val[x ^ 1] = 0
                heapq.heappush(heap, (-act[v], v))
        qhead = min(qhead, len(trail))

    for c in clauses:
        c = [enc(l) for l in dict.fromkeys(c)]
        if not c:
            return 'UNSAT', [()]
        if len(c) == 1:
            if val[c[0]] == -1:
                return 'UNSAT', [()]
            if val[c[0]] == 0:
                assign(c[0], -1)
        else:
            add(c)
    if propagate() is not None:
        return 'UNSAT', [()]
    conflicts, restart_i, next_restart = 0, 1, 64 * V36.luby(1)
    while True:
        confl, pending[0] = (pending[0], None) if pending[0] is not None else (propagate(), None)
        if confl is not None:
            conflicts += 1
            work['v89_conflicts'] += 1
            if not lim:
                proof.append(())
                return 'UNSAT', proof
            learnt, seen, counter = [], set(), 0
            p, ti = None, len(trail) - 1
            c = cls[confl]
            cur = len(lim)
            while True:
                for q in (c if p is None else [x for x in c if x != p]):
                    v = q >> 1
                    if v in seen or level[v] == 0:
                        continue
                    seen.add(v)
                    act[v] += inc
                    heapq.heappush(heap, (-act[v], v))
                    if level[v] == cur:
                        counter += 1
                    else:
                        learnt.append(q)
                while (trail[ti] >> 1) not in seen:
                    ti -= 1
                p = trail[ti]
                ti -= 1
                counter -= 1
                if counter == 0:
                    break
                c = cls[reason[p >> 1]]
            learnt = [p ^ 1] + learnt
            inc /= 0.95
            if inc > 1e100:
                for v in range(1, n + 1):
                    act[v] *= 1e-100
                inc *= 1e-100
                heap[:] = [(-act[v], v) for v in range(1, n + 1) if val[2 * v] == 0]
                heapq.heapify(heap)
            bt = max((level[q >> 1] for q in learnt[1:]), default=0)
            proof.append(tuple(dec(x) for x in learnt))
            backtrack(bt)
            if len(learnt) == 1:
                assign(learnt[0], -1)
            else:
                k = max(range(1, len(learnt)), key=lambda i: level[learnt[i] >> 1])
                learnt[1], learnt[k] = learnt[k], learnt[1]
                assign(learnt[0], add(learnt))
            if conflicts >= next_restart:
                restart_i += 1
                next_restart = conflicts + 64 * V36.luby(restart_i)
                backtrack(0)
            continue
        if hall:
            hc = hall_conflict()
            if hc is not None:
                if not hc:
                    return 'UNSAT', None
                hc.sort(key=lambda x: -level[x >> 1])
                if level[hc[0] >> 1] == 0:
                    return 'UNSAT', None
                if len(hc) == 1:
                    backtrack(0)
                    assign(hc[0], -1)
                    continue
                backtrack(level[hc[0] >> 1])
                pending[0] = add(hc)
                continue
        v = 0
        while heap:
            a, u = heapq.heappop(heap)
            if val[2 * u] == 0 and -a == act[u]:
                v = u
                break
        if v == 0:
            free = [u for u in range(1, n + 1) if val[2 * u] == 0]
            if not free:
                return 'SAT', {names[u - 1]: val[2 * u] == 1 for u in range(1, n + 1)}
            v = max(free, key=lambda u: act[u])
        lim.append(len(trail))
        assign(2 * v + (0 if phase[v] else 1), -1)


def one(path, sid):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT + 30, LIMIT + 31))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x151_matching_search as X151
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t0 = time.process_time()
    rec = X151.recognize(cnf)
    work = Counter()
    if rec is None:
        print(json.dumps(dict(result='declined', cpu=round(time.process_time() - t0, 2))))
        return
    try:
        r = V93.run_slice(lambda: cdcl_hall(cnf, work, rec[0]), LIMIT)
    except (V93.Slice, TimeoutError):
        r = None
    cpu = round(time.process_time() - t0, 2)
    st = dict(hall_clauses=work['x193_hall'], conflicts=work['v89_conflicts'])
    if r and r[0] == 'SAT':
        m = r[1]
        ok = all(any(m.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        print(json.dumps(dict(result='model' if ok else 'bad_model', cpu=cpu, **st)))
    else:
        print(json.dumps(dict(result='timeout' if not r else 'unsat_claim', cpu=cpu, **st)))


def run(w6, work):
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    x186 = {r['id']: r for r in map(json.loads, open('experiments/results/x186-hall-sat-rates/run.jsonl'))}
    items = []
    for r in (0.5, 1, 1.5, 2):
        for i in range(5):
            rng = random.Random(f'x186:{r}:{i}')
            raw, var, model = V54.sat_instance(rng, 400)
            cnf = raw + V54.noise(rng, len(var), round(r * 400), model)
            p = d / f'sat400_r{r}_{i}.cnf'
            p.write_text(W6.dimacs([list(c) for c in cnf]))
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            assert h == x186[p.stem]['sha256'], p.stem
            items.append(dict(id=p.stem, rate=r, path=str(p), sha256=h))
    srcs = {s['aliases'][0]['name']: s['id'] for s in json.loads((Path(w6) / 'sources.json').read_text())}
    for nm in ('sat_400_1_0', 'sat_400_1_1', 'sat_400_2_0', 'sat_400_2_1'):
        items.append(dict(id=f'w6_{nm}', rate=float(nm.split('_')[2]), path=str(Path(w6) / 'src' / f'{srcs[nm]}.cnf')))

    def go(it):
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x193_hall_cdcl', 'one', it['path'], it['id']],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return dict(it, hall_cdcl=ev[-1] if ev else dict(result='error', stderr=pr.stderr[-300:]))
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(go, items):
            o = x186[r['id']]
            r.update({m: o[m] for m in ('probsat', 'cdcl', 'hall')})
            rows.append(r)
            print(json.dumps(dict(id=r['id'], **{m: (r[m]['result'], r[m]['cpu']) for m in ('hall_cdcl', 'probsat', 'cdcl', 'hall')})), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    M = ('hall_cdcl', 'probsat', 'cdcl', 'hall')
    s = {str(rt): {m: dict(models=sum(x[m]['result'] == 'model' for x in rows if x['rate'] == rt and not x['id'].startswith('w6_')),
                           cpu=sorted(x[m]['cpu'] for x in rows if x['rate'] == rt and not x['id'].startswith('w6_') and x[m]['result'] == 'model')) for m in M}
         for rt in (0.5, 1, 1.5, 2)}
    s['w6'] = {x['id']: {m: (x[m]['result'], x[m]['cpu']) for m in M} for x in rows if x['id'].startswith('w6_')}
    s['bad_models'] = sum(x['hall_cdcl']['result'] == 'bad_model' for x in rows)
    s['hall_clauses'] = {x['id']: x['hall_cdcl'].get('hall_clauses') for x in rows}
    s['conflicts'] = {x['id']: x['hall_cdcl'].get('conflicts') for x in rows}
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        one(sys.argv[2], sys.argv[3])
