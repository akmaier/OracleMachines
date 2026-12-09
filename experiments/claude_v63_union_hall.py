"""V63: a union Hall step.

V59 showed that no single Hall search dominates:
  * V46's 2-colouring (V53's structural sub-formula, V55's identical-output
    fast find) decides tilings and clique colourings, whose candidates
    overlap in a bipartite pattern;
  * V54 (variable-disjoint shaping) decides random and V57 noise;
  * V59 (König violator over overlapping candidates) decides V58's attack.
Route: V55.route -> V55.shaped_route (V54) -> V59 -> V59 with bounded
backtracking (`find_bt`: when the greedy overlap removal fails, retry with
each of the first BRANCHES overlapping clauses of the first non-disjoint
violator removed instead, then continue greedily). Every certificate is
checked by V46.check against the full source.
Inputs: V52, V54, V57, V58 frozen panels; V38's 2,178 inputs as controls.

Run from the repository root: python3 -m experiments.claude_v63_union_hall
Written by Opus (Claude Opus 5.5) for todo.md task V63.
"""
from collections import Counter, defaultdict, deque
import json
from pathlib import Path

import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v53_robust_hall as V53
import experiments.claude_v55_fast_hall as V55
import experiments.claude_v59_overlap_hall as V59
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v63-union-hall')
BRANCHES = 16


def violator(alive, adj, cands):
    """First disjoint violator, or (None, overlap degrees of the first non-disjoint one), or (None, None)."""
    match_h, match_p = V59.matching(alive, adj)
    free = [u for u in alive if u not in match_p]
    if not free:
        return None, None
    first = None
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
            return (S, H), None
        if first is None:
            first = deg
    return None, first


def greedy(alive, adj, cands, rounds):
    for _ in range(rounds):
        found, deg = violator(alive, adj, cands)
        if found or deg is None:
            return found, deg
        worst = max(deg, key=lambda u: (deg[u], u))
        alive = [u for u in alive if u != worst]
    return None, None


def find_bt(cnf):
    ex = V46.exclusions(cnf)
    cands = list(dict.fromkeys(tuple(c) for c in cnf
                               if len(c) >= 2 and len({abs(l) for l in c}) == len(c)
                               and not (len(c) == 2 and c[0] < 0 and c[1] < 0)))
    if not cands or not ex:
        return None
    holes = V59.holes_for(cands, ex)
    hole_of = defaultdict(list)
    for hi, h in enumerate(holes):
        for l in h:
            hole_of[l].append(hi)
    alive = [i for i, c in enumerate(cands) if all(hole_of[l] for l in c)]
    adj = {i: sorted({h for l in cands[i] for h in hole_of[l]}) for i in alive}
    found, deg = violator(alive, adj, cands)
    if found is None and deg is not None:
        for b in sorted(deg, key=lambda u: (-deg[u], u))[:BRANCHES]:
            found, _ = greedy([u for u in alive if u != b], adj, cands, V59.ROUNDS // 4)
            if found:
                break
    if not found:
        return None
    S, H = found
    return dict(pigeons=[list(cands[u]) for u in sorted(S)], holes=[list(holes[h]) for h in sorted(H)])


def bt_route(raw, work):
    cnf = [tuple(c) for c in raw]
    sub = V53.structural(cnf)
    cert = find_bt(sub) if sub else None
    if cert is None or not V46.check(cnf, cert):
        return None, None
    work['step_v63_bt'] += 1
    return False, None


PARTS = [('colour', V55.route), ('shaped', V55.shaped_route), ('overlap', V59.route), ('backtrack', bt_route)]


def route(raw, work):
    for _, r in PARTS:
        a, m = r(raw, work)
        if a is not None:
            return a, m
    return None, None


def main():
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_v57_adversarial_noise as V57
    import experiments.claude_v58_unique_violator as V58
    OUT.mkdir(parents=True, exist_ok=True)
    panels = [('v58', f'a{a}_k{k}_{s}', raw, False) for a, k, s, raw in V58.instances()]
    panels += [('v57', f'{m}_a{a}_r{r}_{s}', raw, False) for m, a, r, s, raw in V57.instances()]
    panels += [('v54', f'{f}_a{a}_r{r}_{s}', raw, t) for f, a, r, s, raw, t in V54.instances()]
    m52 = json.loads(V52.MANIFEST.read_text())['inputs']
    panels += [('v52', f'{f}_{s}', raw, m['truth']) for (f, s, raw, _), m in zip(V52.instances(), m52)]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, name, raw, truth in panels:
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            row = dict(set='panel', group=grp, name=name, truth=truth, v63=t['answer'] is not None,
                       cpu=round(t['cpu_seconds'], 3),
                       part=next((k[5:] for k in t['work'] if k.startswith('step_')), None))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
        import experiments.claude_v38_cdcl_vs_union as V38
        for grp, panel, name, raw, truth, *_ in V38.items():
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            row = dict(set='control', group=grp, panel=panel, name=name, truth=truth,
                       v63=t['answer'] is not None, cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    p = [r for r in rows if r['set'] == 'panel']
    c = [r for r in rows if r['set'] == 'control']
    s = dict(panels={g: dict(unsat=sum(r['group'] == g and r['truth'] is False for r in p),
                             v63=sum(r['v63'] for r in p if r['group'] == g and r['truth'] is False),
                             sat_certified=sum(r['v63'] for r in p if r['group'] == g and r['truth']),
                             parts=dict(Counter(r['part'] for r in p if r['group'] == g and r['v63'])))
                     for g in ('v58', 'v57', 'v54', 'v52')},
             panel_max_cpu=max(r['cpu'] for r in p),
             controls=dict(inputs=len(c), decided=sum(r['v63'] for r in c),
                           decided_sat=sum(r['v63'] and r['truth'] for r in c),
                           over_1s=sum(r['cpu'] > 1 for r in c), max_cpu=max(r['cpu'] for r in c),
                           total_cpu=round(sum(r['cpu'] for r in c), 1)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
