"""V59: Hall violators over overlapping candidates.

V54 makes candidate pigeons variable-disjoint BEFORE the search (drop the
most-overlapping), V58 also tries the opposite order; both are exploitable
(V58: V54 0 / 24). Here disjointness is resolved inside the violator:
  1. candidates: clauses of V53's structural sub-formula (not exclusions);
     holes: clique clauses plus a greedy cover of all candidate literals by
     pairwise-excluded groups (V55's partner-indexed first fit);
     only candidates whose every literal lies in a hole are kept (a clause
     with an uncovered literal can never be a pigeon -- V58's noise);
  2. maximum matching candidates -> holes (iterative augmenting paths);
     for each free candidate, König's alternating BFS gives S, H with
     |S| > |H|;
  3. if some S is variable-disjoint, it is the certificate; otherwise remove
     the candidate overlapping the most others inside that S and repeat
     (at most ROUNDS rounds).
A pigeon may hit a hole with two of its literals; this is still sound (each
pigeon maps to the hole of one true literal; a hole holds at most one true
literal) and is what V46.check accepts. Certificates are checked by V46.check
against the FULL source.
Inputs: V58's, V57's, V54's and V52's frozen panels; V38's 2,178 inputs as
cost and false-positive controls. Comparators: V54 (with V55's find), V58
two-order. 10 CPU s each via trial().

Run from the repository root: python3 -m experiments.claude_v59_overlap_hall
Written by Opus (Claude Opus 5.5) for todo.md task V59.
"""
from collections import Counter, defaultdict, deque
from itertools import combinations
import json
from pathlib import Path

import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v53_robust_hall as V53
import experiments.claude_v55_fast_hall as V55
import experiments.claude_v58_unique_violator as V58
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v59-overlap-hall')
ROUNDS = 200


def holes_for(cands, ex):
    holes = [tuple(sorted(c, key=abs)) for c in cands if all(b in ex[a] for a, b in combinations(c, 2))]
    covered = {l for h in holes for l in h}
    greedy, gidx = [], {}
    for l in sorted({l for c in cands for l in c} - covered, key=abs):
        for gi in sorted({gidx[u] for u in ex[l] if u in gidx}):
            if all(u in ex[l] for u in greedy[gi]):
                greedy[gi].append(l)
                gidx[l] = gi
                break
        else:
            gidx[l] = len(greedy)
            greedy.append([l])
    holes += [tuple(h) for h in greedy if len(h) >= 2]
    return list(dict.fromkeys(holes))


def matching(alive, adj):
    match_h, match_p = {}, {}
    for u0 in alive:
        # iterative DFS for an augmenting path from u0
        parent, seen, stack, found = {}, set(), [u0], None
        while stack and found is None:
            u = stack.pop()
            for h in adj[u]:
                if h in seen:
                    continue
                seen.add(h)
                parent[h] = u
                if h not in match_h:
                    found = h
                    break
                stack.append(match_h[h])
        if found is None:
            continue
        h = found
        while True:
            u = parent[h]
            prev = match_p.get(u)
            match_h[h], match_p[u] = u, h
            if u == u0:
                break
            h = prev
    return match_h, match_p


def find(cnf, work=None):
    ex = V46.exclusions(cnf)
    cands = list(dict.fromkeys(tuple(c) for c in cnf
                               if len(c) >= 2 and len({abs(l) for l in c}) == len(c)
                               and not (len(c) == 2 and c[0] < 0 and c[1] < 0)))
    if not cands or not ex:
        return None
    holes = holes_for(cands, ex)
    hole_of = defaultdict(list)
    for hi, h in enumerate(holes):
        for l in h:
            hole_of[l].append(hi)
    alive = [i for i, c in enumerate(cands) if all(hole_of[l] for l in c)]
    adj = {i: sorted({h for l in cands[i] for h in hole_of[l]}) for i in alive}
    for rnd in range(ROUNDS):
        match_h, match_p = matching(alive, adj)
        free = [u for u in alive if u not in match_p]
        if not free:
            return None
        worst = None
        for u0 in free:
            S, H, q = {u0}, set(), deque([u0])
            while q:
                u = q.popleft()
                for h in adj[u]:
                    if h not in H:
                        H.add(h)
                        v = match_h.get(h)
                        if v is not None and v not in S:
                            S.add(v)
                            q.append(v)
            by_var = defaultdict(list)
            for u in S:
                for l in cands[u]:
                    by_var[abs(l)].append(u)
            deg = Counter()
            for us in by_var.values():
                if len(us) > 1:
                    for u in us:
                        deg[u] += len(us) - 1
            if not deg:
                if work is not None:
                    work['v59_rounds'] += rnd
                return dict(pigeons=[list(cands[u]) for u in sorted(S)], holes=[list(holes[h]) for h in sorted(H)])
            if worst is None:
                worst = max(deg, key=lambda u: (deg[u], u))
        alive = [u for u in alive if u != worst]
    return None


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    sub = V53.structural(cnf)
    cert = find(sub, work) if sub else None
    if cert is None or not V46.check(cnf, cert):
        return None, None
    work['step_v59_hall'] += 1
    return False, None


def main():
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_v57_adversarial_noise as V57
    OUT.mkdir(parents=True, exist_ok=True)
    panels = [('v58', f'a{a}_k{k}_{s}', raw, False) for a, k, s, raw in V58.instances()]
    panels += [('v57', f'{m}_a{a}_r{r}_{s}', raw, False) for m, a, r, s, raw in V57.instances()]
    panels += [('v54', f'{f}_a{a}_r{r}_{s}', raw, t) for f, a, r, s, raw, t in V54.instances()]
    m52 = json.loads(V52.MANIFEST.read_text())['inputs']
    panels += [('v52', f'{f}_{s}', raw, m['truth']) for (f, s, raw, _), m in zip(V52.instances(), m52)]
    routes = (('v54', V55.shaped_route), ('v58', V58.two_order), ('v59', route))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, name, raw, truth in panels:
            row = dict(set='panel', group=grp, name=name, truth=truth)
            for tag, r in routes:
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
        import experiments.claude_v38_cdcl_vs_union as V38
        for grp, panel, name, raw, truth, *_ in V38.items():
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            row = dict(set='control', group=grp, panel=panel, name=name, truth=truth,
                       v59=t['answer'] is not None, cpu=round(t['cpu_seconds'], 3),
                       rounds=t['work'].get('v59_rounds', 0))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    p = [r for r in rows if r['set'] == 'panel']
    c = [r for r in rows if r['set'] == 'control']
    s = dict(panels={g: {t: sum(r[t] for r in p if r['group'] == g and r['truth'] is False)
                         for t in ('v54', 'v58', 'v59')} | dict(unsat=sum(r['group'] == g and r['truth'] is False
                                                                          for r in p),
                                                               sat_certified=sum(r['v59'] for r in p
                                                                                 if r['group'] == g and r['truth']))
                     for g in ('v58', 'v57', 'v54', 'v52')},
             panel_max_cpu={t: max(r[f'{t}_cpu'] for r in p) for t in ('v54', 'v58', 'v59')},
             controls=dict(inputs=len(c), decided=sum(r['v59'] for r in c),
                           decided_sat=sum(r['v59'] and r['truth'] for r in c),
                           over_1s=sum(r['cpu'] > 1 for r in c), over_0_1s=sum(r['cpu'] > 0.1 for r in c),
                           max_cpu=max(r['cpu'] for r in c), total_cpu=round(sum(r['cpu'] for r in c), 1)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
