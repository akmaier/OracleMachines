"""V89: a faster pure-Python CDCL core (same algorithm as V36).

V36's CDCL spends most of its time on interpreter overhead: every decision
scans all variables twice (`free = [...]`, then `max` by activity), and every
literal lookup in propagation is a function call through dicts. `cdcl` below
keeps V36's algorithm -- two watched literals, first-UIP learning, VSIDS
(bump 1, decay 0.95, rescale at 1e100), phase saving, Luby restarts with unit
64, decisions by maximum activity with ties to the smallest variable -- and
changes only the data structures:
  * variables renumbered 1..n, literals as integers 2v (positive) / 2v+1;
  * per-literal value array (1 true, -1 false, 0 free), level / reason arrays;
  * watch lists indexed by literal, propagation inlined with local bindings;
  * decisions from a lazy max-heap of (-activity, variable).
Learned clauses are logged in the original literals, so the proof is checked
by V18 exactly as V36's. Returns ('SAT', model) or ('UNSAT', proof) like V36.
Inputs: V49's random 3-CNF (n = 100-300), V56's 13 large SAT matching misses,
V67's two lost inputs, and a seeded sample of 300 of V67's CDCL decisions.
Comparator: V36 (10 CPU s each via trial()).

Run from the repository root: python3 -m experiments.claude_v89_fast_cdcl
Written by Opus (Claude Opus 5.5) for todo.md task V89.
"""
from collections import Counter
import heapq
import json
from pathlib import Path
import random

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v36_cdcl_rup as V36
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v89-fast-cdcl')


def cdcl(clauses, work):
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
        confl = propagate()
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


def route(raw, work):
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    status, out = cdcl(cnf, work)
    if status == 'SAT':
        work['step_v89_cdcl_sat'] += 1
        return True, {abs(l): out.get(abs(l), False) for c in raw for l in c}
    if not V18.check(cnf, out)[0]:
        work['v89_proof_rejected'] += 1
        return None, None
    work['step_v89_cdcl_unsat'] += 1
    return False, None


def safe_trial(raw, truth, r):
    try:
        return trial(raw, truth, r, cutoff=True)
    except TimeoutError:
        return dict(answer=None, status='budget', cpu_seconds=10.0, work=Counter())


def items():
    from experiments.claude_v3_transfer_panel import clause
    import experiments.claude_v54_shaped_hall as V54
    out = []
    v49 = {r['name']: r['truth'] for r in json.loads(Path('experiments/results/claude-v49-fast-cdcl/run.json')
                                                     .read_text())['rows']}
    rng = random.Random(49)
    for nv in (100, 150, 200, 250, 300):
        for s in range(5):
            raw = [clause(rng, list(range(1, nv + 1))) for _ in range(round(4.26 * nv))]
            if v49.get(f'random_{nv}_{s}') is not None:
                out.append(('v49', f'random_{nv}_{s}', raw, v49[f'random_{nv}_{s}']))
    und = {u['name'] for u in json.loads(Path('experiments/results/claude-v56-ordered-certified/run.json')
                                         .read_text())['undecided'] if u['group'] == 'v54'}
    for f, a, r, s, raw, t in V54.instances():
        if f'{f}_{a}_{r}_{s}' in und:
            out.append(('v56_sat_miss', f'{f}_{a}_{r}_{s}', raw, t))
    import experiments.claude_v67_ordered_certified as V67
    run = json.loads((V67.OUT / 'run.json').read_text())['rows']
    xs = V67.items()
    cdcl_rows = [i for i, r in enumerate(run) if r['step'] in ('v36_cdcl_sat', 'v36_cdcl_unsat')]
    pick = set(random.Random(89).sample(cdcl_rows, 300))
    for i, ((g, p, n, raw, t), r) in enumerate(zip(xs, run)):
        if (g, n) in (('v43', 'ordering_15'), ('v54', 'sat_200_4_1')):
            out.append(('v67_lost', n, raw, t))
        elif i in pick:
            out.append(('v67_cdcl', f'{g}:{n}', raw, t))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for src, name, raw, truth in items():
            row = dict(source=src, name=name, truth=truth)
            for tag, r in (('v36', V36.route), ('v89', route)):
                t = safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_conflicts'] = t['work'].get('v36_conflicts', 0) + t['work'].get('v89_conflicts', 0)
                row[f'{tag}_rejected'] = t['work'].get('v89_proof_rejected', 0) + t['work'].get('v36_proof_rejected', 0)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for src in ('v49', 'v56_sat_miss', 'v67_lost', 'v67_cdcl'):
        g = [r for r in rows if r['source'] == src]
        both = [r for r in g if r['v36'] and r['v89']]
        s[src] = dict(n=len(g), v36=sum(r['v36'] for r in g), v89=sum(r['v89'] for r in g),
                      only_v36=sum(r['v36'] and not r['v89'] for r in g), only_v89=sum(r['v89'] and not r['v36'] for r in g),
                      cpu_both=dict(v36=round(sum(r['v36_cpu'] for r in both), 1), v89=round(sum(r['v89_cpu'] for r in both), 1)),
                      conflicts_per_s=dict(
                          v36=round(sum(r['v36_conflicts'] for r in g) / max(1e-9, sum(r['v36_cpu'] for r in g)), 1),
                          v89=round(sum(r['v89_conflicts'] for r in g) / max(1e-9, sum(r['v89_cpu'] for r in g)), 1)),
                      proofs_rejected=sum(r['v89_rejected'] for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
