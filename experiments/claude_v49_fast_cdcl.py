"""V49: a faster pure-Python CDCL for the random frontier.

Changes against V36:
  * branching: activity heap (heapq with lazy entries) instead of a linear
    scan over all variables;
  * learned clauses carry their LBD (number of distinct decision levels);
    every 2,000 conflicts (growing by 300) the worse half of the learned
    clauses (by LBD, then age) is deleted, keeping LBD <= 2 ("glue") and
    clauses that are currently reasons; deleted clauses are skipped lazily in
    the watch lists;
  * Luby restarts (unit 100).
Proof: every learned clause is logged (deletions are not -- each lemma stays
RUP with respect to the original clauses plus all earlier lemmas, so the log
is checked by V18 exactly as V36's).
Inputs: random 3-CNF at ratio 4.26, n = 100, 150, 200, 250, 300, 5 seeds each
(truth by Z3 with a 60 s limit; unknown-truth instances are scored only when
a checked answer is produced), and V42's four misses. Comparator: V36.

Run from the repository root: python3 -m experiments.claude_v49_fast_cdcl
Written by Opus (Claude Opus 5.5) for todo.md task V49.
"""
from collections import Counter
import heapq
import json
from pathlib import Path
import random

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v36_cdcl_rup as V36
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import clause
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v49-fast-cdcl')


def cdcl2(clauses, work):
    vs = sorted({abs(l) for c in clauses for l in c})
    val, level, reason, trail, lim = {}, {}, {}, [], []
    cls, watch, deleted, lbd, learned = [], {}, set(), {}, []
    proof = []
    act = {v: 0.0 for v in vs}
    inc = [1.0]
    phase = {v: False for v in vs}
    heap = [(-0.0, v) for v in vs]
    heapq.heapify(heap)

    def value(l):
        x = val.get(abs(l))
        return None if x is None else (x if l > 0 else not x)

    def assign(l, r):
        val[abs(l)] = l > 0
        level[abs(l)] = len(lim)
        reason[abs(l)] = r
        trail.append(l)

    def add(c):
        idx = len(cls)
        cls.append(c)
        if len(c) >= 2:
            watch.setdefault(c[0], []).append(idx)
            watch.setdefault(c[1], []).append(idx)
        return idx

    qhead = [0]

    def propagate():
        while qhead[0] < len(trail):
            fl = -trail[qhead[0]]
            qhead[0] += 1
            ws = watch.get(fl, [])
            j = 0
            while j < len(ws):
                ci = ws[j]
                if ci in deleted:
                    ws[j] = ws[-1]
                    ws.pop()
                    continue
                c = cls[ci]
                if c[0] == fl:
                    c[0], c[1] = c[1], c[0]
                if value(c[0]) is True:
                    j += 1
                    continue
                for k in range(2, len(c)):
                    if value(c[k]) is not False:
                        c[1], c[k] = c[k], c[1]
                        watch.setdefault(c[1], []).append(ci)
                        ws[j] = ws[-1]
                        ws.pop()
                        break
                else:
                    if value(c[0]) is False:
                        return ci
                    assign(c[0], ci)
                    j += 1
        return None

    def backtrack(lvl):
        while len(lim) > lvl:
            start = lim.pop()
            while len(trail) > start:
                l = trail.pop()
                v = abs(l)
                phase[v] = l > 0
                del val[v], level[v], reason[v]
                heapq.heappush(heap, (-act[v], v))
        qhead[0] = min(qhead[0], len(trail))

    for c in clauses:
        c = list(dict.fromkeys(c))
        if not c:
            return 'UNSAT', [()]
        if len(c) == 1:
            v = value(c[0])
            if v is False:
                return 'UNSAT', [()]
            if v is None:
                assign(c[0], None)
        else:
            add(c)
    if propagate() is not None:
        return 'UNSAT', [()]
    conflicts, restart_i = 0, 1
    next_restart = 100 * V36.luby(1)
    next_reduce, reduce_inc = 2000, 300
    while True:
        confl = propagate()
        if confl is not None:
            conflicts += 1
            work['v49_conflicts'] += 1
            if not lim:
                proof.append(())
                return 'UNSAT', proof
            learnt, seen, counter = [], set(), 0
            p, idx = None, len(trail) - 1
            c = cls[confl]
            cur = len(lim)
            while True:
                for q in (c if p is None else [x for x in c if x != p]):
                    v = abs(q)
                    if v in seen or level[v] == 0:
                        continue
                    seen.add(v)
                    act[v] += inc[0]
                    if level[v] == cur:
                        counter += 1
                    else:
                        learnt.append(q)
                while abs(trail[idx]) not in seen:
                    idx -= 1
                p = trail[idx]
                idx -= 1
                counter -= 1
                if counter == 0:
                    break
                c = cls[reason[abs(p)]]
            learnt = [-p] + learnt
            inc[0] /= 0.95
            if inc[0] > 1e100:
                for v in act:
                    act[v] *= 1e-100
                inc[0] *= 1e-100
            proof.append(tuple(learnt))
            bt = max((level[abs(q)] for q in learnt[1:]), default=0)
            glue = len({level[abs(q)] for q in learnt})
            backtrack(bt)
            if len(learnt) == 1:
                assign(learnt[0], None)
            else:
                k = max(range(1, len(learnt)), key=lambda i: level[abs(learnt[i])])
                learnt[1], learnt[k] = learnt[k], learnt[1]
                ci = add(learnt)
                lbd[ci] = glue
                learned.append(ci)
                assign(learnt[0], ci)
            if conflicts >= next_reduce:
                next_reduce = conflicts + 2000 + reduce_inc
                reduce_inc += 300
                locked = {reason[abs(l)] for l in trail if reason.get(abs(l)) is not None}
                cand = [ci for ci in learned if ci not in deleted and lbd[ci] > 2 and ci not in locked]
                cand.sort(key=lambda ci: (-lbd[ci], ci))
                for ci in cand[:len(cand) // 2]:
                    deleted.add(ci)
                work['v49_deleted'] += len(cand) // 2
                learned = [ci for ci in learned if ci not in deleted]
            if conflicts >= next_restart:
                restart_i += 1
                next_restart = conflicts + 100 * V36.luby(restart_i)
                backtrack(0)
            continue
        v = None
        while heap:
            _, u = heapq.heappop(heap)
            if u not in val:
                v = u
                break
        if v is None:
            free = [u for u in vs if u not in val]
            if not free:
                return 'SAT', {u: val[u] for u in vs}
            v = free[0]
        lim.append(len(trail))
        assign(v if phase[v] else -v, None)


def route(raw, work):
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    status, out = cdcl2(cnf, work)
    if status == 'SAT':
        work['step_v49_sat'] += 1
        return True, {abs(l): out.get(abs(l), False) for c in raw for l in c}
    if not V18.check(cnf, out)[0]:
        work['v49_proof_rejected'] += 1
        return None, None
    work['v49_lines'] += len(out)
    work['step_v49_unsat'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_v42_certified as V42
    rng = random.Random(49)
    insts = []
    for n in (100, 150, 200, 250, 300):
        for s in range(5):
            raw = [clause(rng, list(range(1, n + 1))) for _ in range(round(4.26 * n))]
            insts.append((f'random_{n}_{s}', n, raw, V42.truth_of(raw)))
    m42 = {r['name']: r for r in json.loads((V42.MANIFEST).read_text())['inputs']}
    for g, p, name, raw, _ in V42.new_families():
        if name in ('random_200_1', 'random_200_2', 'random_250_1', 'random_250_2'):
            insts.append((f'v42_{name}', int(name.split('_')[1]), raw, m42[name]['truth']))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for name, n, raw, truth in insts:
            row = dict(name=name, n=n, truth=truth)
            for tag, r in (('v36', V36.route), ('v49', route)):
                if truth is None:
                    row[tag] = None
                    continue
                t = trial(raw, truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_conflicts'] = t['work'].get('v36_conflicts', 0) + t['work'].get('v49_conflicts', 0)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for n in (100, 150, 200, 250, 300):
        g = [r for r in rows if r['n'] == n and r['truth'] is not None and not r['name'].startswith('v42')]
        s[f'n{n}'] = dict(instances=len(g), v36=sum(r['v36'] for r in g), v49=sum(r['v49'] for r in g))
    s['v42_misses'] = {r['name']: dict(v36=r['v36'], v49=r['v49'], v49_cpu=r.get('v49_cpu'))
                       for r in rows if r['name'].startswith('v42')}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
