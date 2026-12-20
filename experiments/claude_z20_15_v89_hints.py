"""Z20-15: constructive hints for CDCL leaf proofs -- V89's CDCL (experiments.claude_v89_fast_cdcl.cdcl, copied unchanged in
search behaviour) emitting, for each learnt clause, the v13_hints hint list it already knows from conflict analysis:
the level-0 justifications of every level-0 literal met (unit clause ids / reason ids, closed under reasons, in trail
order), then the reasons of the resolved current-level literals in trail order, then the conflict clause. Clause ids:
source clauses 1..m in input order, learnt line k -> m + k + 1 (as v13_hints numbers proof lines with no definitions).
Returns ('UNSAT', [[clause, hints], ...]) or V89's ('SAT', model). The proof clauses are identical to V89's (same search).
Sample: U19-05's Golomb m = 11 tree leaves (AL4.golomb(11, 71) + sigma units), seeded sample of 40 leaves; per leaf:
V89 + AN6.hint_fast CPU vs cdcl_hinted CPU, equality of the proof clauses, and v13_hints.check_hinted verdicts of both.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_15_v89_hints
Written by Opus (Claude Opus 5.5) for todo.md task Z20-15.
"""
from collections import Counter
import heapq
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v36_cdcl_rup as V36

OUT = Path('experiments/results/z20-15-v89-hints')


def cdcl_hinted(clauses, work):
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
    hints = []
    cid = []                                 # cls index -> clause id (source: 1..m in input order; line k: m + k + 1)
    unit_id = [0] * (n + 1)                  # for variables assigned with reason -1 at level 0: the id of their unit clause
    pos = [0] * (n + 1)                      # trail position at assignment
    m_src = len(clauses)
    heap = [(0.0, v) for v in range(1, n + 1)]
    heapq.heapify(heap)

    def assign(x, r):
        val[x] = 1
        val[x ^ 1] = -1
        v = x >> 1
        level[v] = len(lim)
        reason[v] = r
        pos[v] = len(trail)
        trail.append(x)

    def add(c, ident):
        ci = len(cls)
        cls.append(c)
        cid.append(ident)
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
                    pos[v] = len(_trail)
                    _trail.append(first)
                    j += 1
        qhead = q
        return None

    def zero_closure(lits_vars):
        need, stack = set(), list(lits_vars)
        while stack:
            v = stack.pop()
            if v in need or level[v] != 0:
                continue
            need.add(v)
            r = reason[v]
            if r >= 0:
                stack.extend(q >> 1 for q in cls[r] if (q >> 1) != v)
        return [unit_id[v] if reason[v] < 0 else cid[reason[v]] for v in sorted(need, key=lambda u: pos[u])]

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

    for i, c in enumerate(clauses):
        c = [enc(l) for l in dict.fromkeys(c)]
        if not c:
            return 'UNSAT', [[[], []]]
        if len(c) == 1:
            if val[c[0]] == -1:
                return 'UNSAT', [[[], zero_closure([c[0] >> 1]) + [i + 1]]]
            if val[c[0]] == 0:
                assign(c[0], -1)
                unit_id[c[0] >> 1] = i + 1
        else:
            add(c, i + 1)
    confl0 = propagate()
    if confl0 is not None:
        return 'UNSAT', [[[], zero_closure([q >> 1 for q in cls[confl0]]) + [cid[confl0]]]]
    conflicts, restart_i, next_restart = 0, 1, 64 * V36.luby(1)
    while True:
        confl = propagate()
        if confl is not None:
            conflicts += 1
            work['v89_conflicts'] += 1
            if not lim:
                proof.append(())
                hints.append(zero_closure([q >> 1 for q in cls[confl]]) + [cid[confl]])
                return 'UNSAT', [[list(c), h] for c, h in zip(proof, hints)]
            learnt, seen, counter = [], set(), 0
            p, ti = None, len(trail) - 1
            c = cls[confl]
            cur = len(lim)
            used = [confl]
            zero = []
            while True:
                for q in (c if p is None else [x for x in c if x != p]):
                    v = q >> 1
                    if level[v] == 0:
                        zero.append(v)
                        continue
                    if v in seen:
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
                used.append(reason[p >> 1])
            learnt = [p ^ 1] + learnt
            used_sorted = sorted(used[1:], key=lambda r: min(pos[q >> 1] for q in cls[r] if level[q >> 1] == cur and val[q] == 1))
            hints.append(zero_closure(zero) + [cid[r] for r in used_sorted] + [cid[confl]])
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
            lid = m_src + len(proof)
            if len(learnt) == 1:
                assign(learnt[0], -1)
                unit_id[learnt[0] >> 1] = lid
            else:
                k = max(range(1, len(learnt)), key=lambda i: level[learnt[i] >> 1])
                learnt[1], learnt[k] = learnt[k], learnt[1]
                assign(learnt[0], add(learnt, lid))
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


def main():
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_u19_05_golomb_tree as U05
    import experiments.claude_v89_fast_cdcl as V89
    OUT.mkdir(parents=True, exist_ok=True)
    lv, open_ = U05.leaves()
    rng = random.Random('z20-15:sample')
    sample = rng.sample(lv, 40)
    g = [tuple(c) for c in AL4.golomb(11, 71)]
    rows = []
    for sigma in sample:
        cl = g + [(l,) for l in sigma]
        t = time.process_time()
        st, pr = V89.cdcl([list(c) for c in cl], Counter())
        t1 = time.process_time()
        hp = AN6.hint_fast(cl, [], pr)
        t2 = time.process_time()
        st2, hp2 = cdcl_hinted([list(c) for c in cl], Counter())
        t3 = time.process_time()
        same = [tuple(c) for c in pr] == [tuple(c) for c, _ in hp2]
        a = V13H.check_hinted(cl, dict(defs=[], proof=hp))
        b = V13H.check_hinted(cl, dict(defs=[], proof=hp2))
        rows.append(dict(depth=len(sigma), lines=len(pr), v89_cpu=round(t1 - t, 3), an6_cpu=round(t2 - t1, 3), hinted_cdcl_cpu=round(t3 - t2, 3),
                         same_clauses=same, an6_verdict=list(a), constructive_verdict=list(b),
                         hint_entries=[sum(len(h) for _, h in hp), sum(len(h) for _, h in hp2)]))
        print(json.dumps(rows[-1]), flush=True)
    s = dict(leaves=len(rows), all_same_clauses=all(r['same_clauses'] for r in rows),
             constructive_accepted=sum(r['constructive_verdict'][0] is True for r in rows), an6_accepted=sum(r['an6_verdict'][0] is True for r in rows),
             v89_plus_an6_cpu=round(sum(r['v89_cpu'] + r['an6_cpu'] for r in rows), 2), hinted_cdcl_cpu=round(sum(r['hinted_cdcl_cpu'] for r in rows), 2),
             an6_cpu=round(sum(r['an6_cpu'] for r in rows), 2), v89_cpu=round(sum(r['v89_cpu'] for r in rows), 2))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
