"""V36: a pure-Python CDCL with RUP logging for the random UNSAT residue.

cdcl(clauses): two watched literals, first-UIP conflict analysis, activity
branching (bump on conflict, decay 0.95, pick max unassigned by scan),
phase saving, Luby restarts (unit 64 conflicts). Every learned clause is
appended to a proof log; a conflict at level 0 ends the log with ().
Learned clauses are RUP with respect to the original clauses plus earlier
learned ones, so the log is checked by V18's watched-literal checker.
SAT models are checked by trial(). Runs inside trial()'s 10 s budget; the
proof check is charged in the same budget.
Inputs:
  * F114's UNSAT inputs F114 does not decide (34: 31 random + 3 structured,
    the latter decided by V21);
  * V8's random 3-CNF family (n = 20 … 140, ratio 4.26, 3 seeds);
  * V10's UNSAT complement members (8).
Comparator: F114 (none decided) and V18's DPLL proof builder.

Run from the repository root: python3 -m experiments.claude_v36_cdcl_rup
Written by Opus (Claude Opus 5.5) for todo.md task V36.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_f114_union as F114
import experiments.claude_v18_fast_rup as V18
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v36-cdcl-rup')


def luby(i):
    k = 1
    while (1 << k) - 1 < i:
        k += 1
    while (1 << k) - 1 != i:
        i -= (1 << (k - 1)) - 1
        k = 1
        while (1 << k) - 1 < i:
            k += 1
    return 1 << (k - 1)


def cdcl(clauses, work):
    """Returns ('SAT', model) or ('UNSAT', proof lines)."""
    vs = sorted({abs(l) for c in clauses for l in c})
    val, level, reason = {}, {}, {}
    trail, lim = [], []
    cls, watch = [], {}
    proof = []
    act = {v: 0.0 for v in vs}
    inc = [1.0]
    phase = {v: False for v in vs}

    def value(l):
        x = val.get(abs(l))
        return None if x is None else (x if l > 0 else not x)

    def assign(l, r):
        val[abs(l)] = l > 0
        level[abs(l)] = len(lim)
        reason[abs(l)] = r
        trail.append(l)

    def add(c, learned):
        c = list(c)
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
                phase[abs(l)] = l > 0
                del val[abs(l)], level[abs(l)], reason[abs(l)]
        qhead[0] = min(qhead[0], len(trail))

    # initial clauses
    for c in clauses:
        c = list(dict.fromkeys(c))
        if not c:
            proof.append(())
            return 'UNSAT', proof
        if len(c) == 1:
            v = value(c[0])
            if v is False:
                proof.append(())
                return 'UNSAT', proof
            if v is None:
                assign(c[0], None)
        else:
            add(c, False)
    if propagate() is not None:
        proof.append(())
        return 'UNSAT', proof
    conflicts, restart_i, next_restart = 0, 1, 64 * luby(1)
    while True:
        confl = propagate()
        if confl is not None:
            conflicts += 1
            work['v36_conflicts'] += 1
            if not lim:
                proof.append(())
                return 'UNSAT', proof
            # first-UIP analysis
            learnt, seen, counter = [], set(), 0
            p, idx = None, len(trail) - 1
            c = cls[confl]
            cur = len(lim)
            while True:
                for q in (c if p is None else c[1:] if c[0] == p else [x for x in c if x != p]):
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
            bt = max((level[abs(q)] for q in learnt[1:]), default=0)
            proof.append(tuple(learnt))
            work['v36_learned'] += 1
            backtrack(bt)
            if len(learnt) == 1:
                assign(learnt[0], None)
            else:
                # watch the asserting literal and the highest-level other literal
                k = max(range(1, len(learnt)), key=lambda i: level[abs(learnt[i])])
                learnt[1], learnt[k] = learnt[k], learnt[1]
                ci = add(learnt, True)
                assign(learnt[0], ci)
            if conflicts >= next_restart:
                restart_i += 1
                next_restart = conflicts + 64 * luby(restart_i)
                backtrack(0)
            continue
        free = [v for v in vs if v not in val]
        if not free:
            return 'SAT', {v: val[v] for v in vs}
        v = max(free, key=lambda u: act[u])
        lim.append(len(trail))
        assign(v if phase[v] else -v, None)


def route(raw, work):
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    status, out = cdcl(cnf, work)
    if status == 'SAT':
        work['step_v36_cdcl_sat'] += 1
        return True, {abs(l): out.get(abs(l), False) for c in raw for l in c}
    ok, _ = V18.check(cnf, out)
    work['v36_proof_lines'] += len(out)
    if not ok:
        work['v36_proof_rejected'] += 1
        return None, None
    work['step_v36_cdcl_unsat'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    f114 = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            f114[(r['panel'], r['name'])] = r
    for x in F114.inputs():
        r = f114[(x['panel'], x['name'])]
        if not r['new'] and not r['truth']:
            items.append(('f114', x['panel'], x['name'], x['raw'], False, None))
    import experiments.claude_v8_growing_families as V8
    v8 = {(r['family'], r['size'], r['seed']): r['truth'] for r in
          json.loads((V8.OUT / 'run.json').read_text())['rows']}
    for fam, size, seed, raw in V8.inputs():
        if fam == 'random':
            items.append(('v8', fam, f'random_{size}_{seed}', raw, v8[(fam, size, seed)], size))
    for i, r in enumerate(json.loads(Path('experiments/results/claude-v10-partition/run.json').read_text())['complement']):
        if not r['truth']:
            items.append(('v10', r.get('sample', 'census'), f'v10_{i}', r['clauses'], False, r['n']))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, panel, name, raw, truth, n in items:
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            step = next((k[5:] for k in t['work'] if k.startswith('step_')), None)
            row = dict(group=grp, panel=panel, name=name, n=n, truth=truth, decided=t['answer'] is not None,
                       status=t['status'], step=step, cpu=round(t['cpu_seconds'], 3),
                       conflicts=t['work']['v36_conflicts'], lines=t['work']['v36_proof_lines'],
                       rejected=t['work']['v36_proof_rejected'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{r["group"]}|{v}|inputs'] += 1
        s[f'{r["group"]}|{v}|decided'] += r['decided']
        s['proofs_rejected'] += r['rejected']
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(sorted(s.items())), rows=rows), indent=1))
    print(json.dumps(dict(sorted(s.items())), indent=1))


if __name__ == '__main__':
    main()
