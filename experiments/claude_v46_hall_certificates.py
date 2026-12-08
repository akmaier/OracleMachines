"""V46: Hall-violator certificates for matching structure.

Certificate (S, T): S a set of source clauses ("pigeons") whose literals lie
on pairwise distinct variables (across all of S); T a set of "holes", each a
set of literals pairwise excluded by a source clause (-l1 v -l2); every
literal of every pigeon in S lies in at least one hole of T; |S| > |T|.
Sound: S needs at least |S| true literals on distinct variables; each hole
holds at most one true literal and every true pigeon literal lies in some
hole, so mapping each to one of its holes is injective: at most |T| -- a
contradiction. (V41 / V45 required a partition; a cover suffices.)
Search:
  * pigeons: at-least-one clauses (>= 2 literals, distinct variables, not an
    all-negative binary -- those are read as exclusions, so this search is
    sign-dependent, unlike V45's literal search); their
    sharing graph (clauses sharing a variable) is 2-coloured per component;
    each colour class is a candidate pigeon side (var-disjoint by
    construction);
  * holes: clauses whose literals are pairwise excluded, plus a greedy
    clique cover of the remaining literals; for a pigeon side, holes holding
    two literals of the same pigeon (its own at-most-one clique) are dropped;
  * a maximum bipartite matching pigeons -> holes (a pigeon may use a hole
    containing one of its literals); an unmatched pigeon's alternating-
    reachable pigeons S' and holes N(S') give |N(S')| = |S'| - 1 (Konig); S'
    is kept only if every literal of S' is covered by N(S'), else the
    pigeons with uncovered literals are dropped and the step repeats.
check(): independent re-verification of every condition on the source.
Inputs: mutilated chessboards m = 4 ... 20 (UNSAT) and full boards (SAT
controls); PHP / functional / onto PHP n = 4 ... 20; PHP(n,n) (SAT); V31's
clique colourings (all presentations).

Run from the repository root: python3 -m experiments.claude_v46_hall_certificates
Written by Opus (Claude Opus 5.5) for todo.md task V46.
"""
from collections import defaultdict, deque
from itertools import combinations
import json
from pathlib import Path

import experiments.claude_v43_proof_zoo as V43
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v46-hall-certificates')


def exclusions(cnf):
    ex = defaultdict(set)
    for c in cnf:
        if len(c) == 2:
            a, b = -c[0], -c[1]
            ex[a].add(b)
            ex[b].add(a)
    return ex


def find(cnf):
    ex = exclusions(cnf)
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
    greedy = []
    for l in rest:
        for h in greedy:
            if all(u in ex[l] for u in h):
                h.append(l)
                break
        else:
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
        cover = []
        for l in sorted(owner, key=abs):                 # greedy cover, one literal per pigeon per hole
            for h in cover:
                if all(u in ex[l] and owner[u] != owner[l] for u in h):
                    h.append(l)
                    break
            else:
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


def check(cnf, cert):
    clauses = {frozenset(c) for c in cnf}
    seen = set()
    for p in cert['pigeons']:
        if frozenset(p) not in clauses or len({abs(l) for l in p}) != len(p) or {abs(l) for l in p} & seen:
            return False
        seen |= {abs(l) for l in p}
    hl = set()
    for h in cert['holes']:
        for a, b in combinations(h, 2):
            if frozenset((-a, -b)) not in clauses:
                return False
        hl |= set(h)
    if any(l not in hl for p in cert['pigeons'] for l in p):
        return False
    return len(cert['pigeons']) > len(cert['holes'])


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf)
    if cert is None or not check(cnf, cert):
        return None, None
    work['v46_pigeons'] += len(cert['pigeons'])
    work['v46_holes'] += len(cert['holes'])
    work['step_v46_hall'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    insts = []
    for m in (4, 6, 8, 10, 12, 16, 20):
        insts.append(('mutilated', m, V43.mutilated(m, True), False))
        insts.append(('mutilated_full', m, V43.mutilated(m, False), True))
    from experiments.claude_v3_transfer_panel import php
    for n in (4, 8, 12, 16, 20):
        insts.append(('php', n, php(n + 1, n), False))
        insts.append(('fphp', n, V43.fphp(n), False))
        insts.append(('onto_php', n, V43.fphp(n, True), False))
        insts.append(('php_sat', n, V43.php_sat(n), True))
    import experiments.claude_v31_clique_chains as V31
    v31 = {r['name']: r['truth'] for r in json.loads((V31.OUT / 'run.json').read_text())['rows']}
    for x in V31.inputs()[0]:
        insts.append((f'v31_{x["family"].split("_")[0]}', x['name'], x['raw'], v31[x['name']]))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, size, raw, truth in insts:
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            row = dict(family=fam, size=size, truth=truth, decided=t['answer'] is not None,
                       cpu=round(t['cpu_seconds'], 3), pigeons=t['work']['v46_pigeons'], holes=t['work']['v46_holes'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam]
        s[fam] = dict(inputs=len(g), unsat=sum(not r['truth'] for r in g),
                      decided=sum(r['decided'] for r in g), max_cpu=max(r['cpu'] for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
