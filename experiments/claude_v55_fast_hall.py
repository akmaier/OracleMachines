"""V55: bound the Hall search cost.

V53's profile (V55): on V38's slow controls, `V46.find` spends 1.3-8.7 s,
almost all in its two greedy hole-cover loops, which compare every literal
with every group built so far (literal x group). A group can accept literal l
only if all its members are exclusion partners of l, so a non-empty group must
already contain some partner u in ex[l]. `find` below is V46's with both loops
restricted to the groups indexed by l's partners, visited in creation order:
the first fit -- and hence the cover, the matching and the certificate -- is
identical to V46's. V46 itself is unchanged (V48's freeze hashes it).
Acceptance: identical `find` output to V46 on V52's and V54's panels and on a
sample of V53's slow controls; per-input CPU of V53's route on V38's 2,178
controls before (V53's run.json) and after; decided set unchanged.

Run from the repository root: python3 -m experiments.claude_v55_fast_hall
Written by Opus (Claude Opus 5.5) for todo.md task V55.
"""
from collections import defaultdict, deque
from itertools import combinations
import json
from pathlib import Path
import time

import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v53_robust_hall as V53
import experiments.claude_v54_shaped_hall as V54
import experiments.claude_v52_hall_panel as V52
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v55-fast-hall')
SAMPLE_EVERY = 14


def find(cnf):
    ex = V46.exclusions(cnf)
    alo = [tuple(c) for c in cnf if len(c) >= 2 and len({abs(l) for l in c}) == len(c)
           and not (len(c) == 2 and c[0] < 0 and c[1] < 0)]        # all-negative binaries are exclusions
    alo = list(dict.fromkeys(alo))
    if not alo or not ex:
        return None
    by_var = defaultdict(list)
    for i, c in enumerate(alo):
        for l in c:
            by_var[abs(l)].append(i)
    colour = {}
    for s in range(len(alo)):
        if s in colour:
            continue
        colour[s] = 0
        q = deque([s])
        ok = True
        while q:
            u = q.popleft()
            for l in alo[u]:
                for w in by_var[abs(l)]:
                    if w == u:
                        continue
                    if w not in colour:
                        colour[w] = 1 - colour[u]
                        q.append(w)
                    elif colour[w] == colour[u]:
                        ok = False
        if not ok:
            # odd cycle: this component offers no colour class; its clauses stay uncoloured
            for u in [u for u in list(colour) if colour[u] is not None and u >= s]:
                pass
    # holes: clauses that are pairwise-excluded cliques, plus a greedy cover
    holes = []
    for c in alo:
        if all(b in ex[a] for a, b in combinations(c, 2)):
            holes.append(tuple(sorted(c, key=abs)))
    covered = {l for h in holes for l in h}
    rest = sorted({l for c in alo for l in c} - covered, key=abs)
    greedy, gidx = [], {}
    for l in rest:
        for gi in sorted({gidx[u] for u in ex[l] if u in gidx}):
            h = greedy[gi]
            if all(u in ex[l] for u in h):
                h.append(l)
                gidx[l] = gi
                break
        else:
            gidx[l] = len(greedy)
            greedy.append([l])
    holes += [tuple(h) for h in greedy if len(h) >= 2]
    holes = list(dict.fromkeys(holes))
    hole_of = defaultdict(list)
    for hi, h in enumerate(holes):
        for l in h:
            hole_of[l].append(hi)
    for side in (0, 1):
        P = [i for i in range(len(alo)) if colour.get(i) == side]
        # pigeons must be var-disjoint: drop any sharing a variable with an earlier one
        seen, pig = set(), []
        for i in P:
            vs = {abs(l) for l in alo[i]}
            if not vs & seen:
                pig.append(i)
                seen |= vs
        owner = {l: i for i in pig for l in alo[i]}
        side_holes = [h for h in holes
                      if len([owner[l] for l in h if l in owner]) == len({owner[l] for l in h if l in owner})]
        cover, cidx = [], {}
        for l in sorted(owner, key=abs):                 # greedy cover, one literal per pigeon per hole
            for ci in sorted({cidx[u] for u in ex[l] if u in cidx}):
                h = cover[ci]
                if all(u in ex[l] and owner[u] != owner[l] for u in h):
                    h.append(l)
                    cidx[l] = ci
                    break
            else:
                cidx[l] = len(cover)
                cover.append([l])
        side_holes += [tuple(h) for h in cover if len(h) >= 2]
        holes = list(dict.fromkeys(side_holes))
        hole_of = defaultdict(list)
        for hi, h in enumerate(holes):
            for l in h:
                hole_of[l].append(hi)
        pig = [i for i in pig if all(hole_of[l] for l in alo[i])]
        while len(pig) >= 2:
            match_h = {}

            def augment(u, vis):
                for l in alo[u]:
                    for h in hole_of[l]:
                        if h in vis:
                            continue
                        vis.add(h)
                        if h not in match_h or augment(match_h[h], vis):
                            match_h[h] = u
                            return True
                return False
            free = [u for u in pig if not augment(u, set())]
            if not free:
                break
            u0 = free[0]
            Sset, Hset, q = {u0}, set(), deque([u0])
            matched_to = {v: h for h, v in match_h.items()}
            while q:
                u = q.popleft()
                for l in alo[u]:
                    for h in hole_of[l]:
                        if h not in Hset:
                            Hset.add(h)
                            v = match_h.get(h)
                            if v is not None and v not in Sset:
                                Sset.add(v)
                                q.append(v)
            cert = dict(pigeons=[list(alo[u]) for u in sorted(Sset)], holes=[list(holes[h]) for h in sorted(Hset)])
            if len(Sset) > len(Hset):
                return cert
            break
    return None



def route(raw, work):
    """V53's route with the fast find."""
    cnf = [tuple(c) for c in raw]
    sub = V53.structural(cnf)
    cert = find(sub) if sub else None
    if cert is None or not V46.check(cnf, cert):
        return None, None
    work['step_v55_hall'] += 1
    return False, None


def shaped_route(raw, work):
    """V54's route with the fast find."""
    cnf = [tuple(c) for c in raw]
    sub = V54.shaped(cnf)
    cert = find(sub) if sub else None
    if cert is None or not V46.check(cnf, cert):
        return None, None
    work['step_v55_shaped'] += 1
    return False, None


def timed(f, *a):
    t = time.process_time()
    r = f(*a)
    return r, time.process_time() - t


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    log = open(OUT / 'run.jsonl', 'w')

    def emit(row):
        rows.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
        print(json.dumps(row), flush=True)
    panels = [('v52', f'{f}_{s}', raw) for f, s, raw, _ in V52.instances()]
    panels += [('v54', f'{f}_{a}_{r}_{s}', raw) for f, a, r, s, raw, _ in V54.instances()]
    for grp, name, raw in panels:
        cnf = [tuple(c) for c in raw]
        for tag, prep in (('structural', V53.structural), ('shaped', V54.shaped)):
            sub = prep(cnf)
            old, t_old = timed(V46.find, sub)
            new, t_new = timed(find, sub)
            emit(dict(set='equality', group=grp, name=name, prep=tag, same=old == new, found=new is not None,
                      v46_cpu=round(t_old, 3), v55_cpu=round(t_new, 3)))
    before = {r['name']: r for r in json.loads((V53.OUT / 'run.json').read_text())['rows'] if r['set'] == 'control'}
    import experiments.claude_v38_cdcl_vs_union as V38
    slow = 0
    for grp, panel, name, raw, truth, *_ in V38.items():
        cnf = [tuple(c) for c in raw]
        t = trial(cnf, truth, route, cutoff=True)
        b = before[name]
        row = dict(set='control', group=grp, panel=panel, name=name, truth=truth,
                   v55=t['answer'] is not None, cpu=round(t['cpu_seconds'], 3), v53=b['v53'], v53_cpu=b['cpu'])
        if b['cpu'] > 1:
            slow += 1
            if slow % SAMPLE_EVERY == 1:
                sub = V53.structural(cnf)
                old, t_old = timed(V46.find, sub)
                new, t_new = timed(find, sub)
                row.update(same=old == new, find_v46_cpu=round(t_old, 3), find_v55_cpu=round(t_new, 3))
        emit(row)
    log.close()
    e = [r for r in rows if r['set'] == 'equality']
    c = [r for r in rows if r['set'] == 'control']
    smp = [r for r in c if 'same' in r]
    cpus = sorted(r['cpu'] for r in c)
    s = dict(equality=dict(compared=len(e) + len(smp), identical=sum(r['same'] for r in e + smp),
                           found=sum(r['found'] for r in e)),
             controls=dict(inputs=len(c), v53_decided=sum(r['v53'] for r in c), v55_decided=sum(r['v55'] for r in c),
                           decided_sets_equal=all(r['v53'] == r['v55'] for r in c),
                           decided_sat=sum(r['v55'] and r['truth'] for r in c),
                           over_1s_before=sum(r['v53_cpu'] > 1 for r in c), over_1s_after=sum(r['cpu'] > 1 for r in c),
                           over_0_1s_after=sum(r['cpu'] > 0.1 for r in c),
                           max_before=max(r['v53_cpu'] for r in c), max_after=cpus[-1],
                           median_after=cpus[len(cpus) // 2], total_before=round(sum(r['v53_cpu'] for r in c), 1),
                           total_after=round(sum(r['cpu'] for r in c), 1)),
             sampled_slow=dict(n=len(smp), max_find_v46=max((r['find_v46_cpu'] for r in smp), default=None),
                               max_find_v55=max((r['find_v55_cpu'] for r in smp), default=None)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
