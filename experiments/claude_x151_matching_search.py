"""X151: matching-space local search for shaped-Hall SAT (SAT witness, after X148).

V54's SAT generator: V52.matching_cnf (per left vertex the at-least-one clause over its edges; per right vertex the
at-most-one pairs) for a bipartite graph with a planted perfect matching, plus 3-clause noise consistent with it. With
|left| = |right| every model is a perfect matching satisfying the noise.
Recognition (no numbering assumed): all-negative binary clauses form cliques = right groups (checked complete); the
left groups are an exact cover of the matching variables by positive clauses (all-positive noise clauses overlap them):
a variable with a single remaining candidate fixes that clause, overlapping candidates are dropped, iterated; every
variable must lie in exactly one left and one right group, #left = #right; all remaining clauses are "noise". Anything
else declines.
Search (state = perfect matching, score = violated noise clauses): Hopcroft-Karp start (networkx), then WalkSAT-style
moves: pick a random violated noise clause; for each literal, the move that makes it true:
  add edge (u, w)    unmatch u-w' and u'-w, match u-w, re-match u' by a BFS augmenting path to a free right vertex
  remove edge (u, w) unmatch it, re-match u by a BFS augmenting path avoiding (u, w)
(the BFS order is randomized); pick the move with the fewest violated clauses afterwards, or with probability p = 0.2 a
random feasible one. Stop at score 0 (model; checked against every clause of the input) or at the slice.
Inputs: X148's 27 (the 7 AA17 residual + 20 fresh draws, a = 200 / 400, rate 1 / 2) and 10 fresh a = 600 (rate 1 / 2),
plus non-matching controls (random 3-CNF, one AA17 noisy UNSAT) that must be declined or return no model.
One cold process per input, 120 s CPU (X148's budget).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x151_matching_search AA17DIR X148WORK WORK
  python3 -m experiments.claude_x151_matching_search one CNF ID   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X151.
"""
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x151-matching-search')
SLICE = 120


def recognize(cnf):
    pos = [tuple(c) for c in cnf if all(l > 0 for l in c)]
    neg2 = [c for c in cnf if len(c) == 2 and all(l < 0 for l in c)]
    adj = defaultdict(set)
    for a, b in neg2:
        adj[-a].add(-b)
        adj[-b].add(-a)
    right_of, groups = {}, []
    for v in sorted(adj):
        if v in right_of:
            continue
        g = {v} | adj[v]
        if any(adj[x] | {x} != g for x in g):
            return None
        for x in g:
            right_of[x] = len(groups)
        groups.append(g)
    for c in pos:                                          # right vertices of degree 1 have no at-most-one clauses
        for l in c:
            if l not in right_of and l not in adj:
                right_of[l] = len(groups)
                groups.append({l})
    # left groups: an exact cover of the matching variables by positive clauses (all-positive noise clauses overlap
    # them); a variable left with one candidate fixes that clause, overlapping candidates are dropped
    cand = {i: set(c) for i, c in enumerate(pos) if all(l in right_of for l in c)}
    by_var = defaultdict(set)
    for i, c in cand.items():
        for l in c:
            by_var[l].add(i)
    chosen, covered = [], set()
    changed = True
    while changed:
        changed = False
        for v in sorted(right_of):
            if v in covered:
                continue
            live = [i for i in by_var[v] if i in cand]
            if len(live) == 1:
                i = live[0]
                c = cand.pop(i)
                chosen.append(i)
                covered |= c
                for x in c:
                    for j in list(by_var[x]):
                        cand.pop(j, None)
                changed = True
            elif not live:
                return None
    if covered != set(right_of) or len(chosen) != len(groups):
        return None
    left_of = {l: k for k, i in enumerate(chosen) for l in pos[i]}
    used = {pos[i] for i in chosen} | set(map(tuple, neg2))
    noise = [c for c in cnf if tuple(c) not in used]
    if any(abs(l) not in left_of for c in noise for l in c):
        return None
    edge = {v: (left_of[v], right_of[v]) for v in left_of}
    return edge, noise, len(chosen)


def search(edge, noise, n, rng, deadline):
    import networkx as nx
    by_lr = {e: v for v, e in edge.items()}
    nbr = defaultdict(list)
    for (u, w) in edge.values():
        nbr[u].append(w)
    G = nx.Graph()
    G.add_edges_from((('L', u), ('R', w)) for u, w in edge.values())
    hk = nx.bipartite.hopcroft_karp_matching(G, top_nodes=[('L', u) for u in range(n)])
    mate_l = {u: hk[('L', u)][1] for u in range(n) if ('L', u) in hk}
    if len(mate_l) != n:
        return None, 0
    mate_r = {w: u for u, w in mate_l.items()}
    occ = defaultdict(list)
    for i, c in enumerate(noise):
        for l in c:
            occ[abs(l)].append(i)
    val = lambda v: mate_l.get(edge[v][0]) == edge[v][1]
    sat = lambda c: any(val(abs(l)) == (l > 0) for l in c)
    viol = {i for i, c in enumerate(noise) if not sat(c)}

    def augment(u, banned):
        """BFS alternating path from free left u to a free right vertex; returns the new (u, w) pairs or None."""
        prev, q, seen = {}, deque([u]), {u}
        while q:
            x = q.popleft()
            ws = nbr[x][:]
            rng.shuffle(ws)
            for w in ws:
                if (x, w) in banned or ('r', w) in prev:
                    continue
                prev[('r', w)] = x
                y = mate_r.get(w)
                if y is None:
                    path, cur = [], w
                    while True:
                        lx = prev[('r', cur)]
                        path.append((lx, cur))
                        if lx == u:
                            return path
                        cur = mate_l[lx]
                if y not in seen:
                    seen.add(y)
                    q.append(y)
        return None

    def apply(pairs_out, pairs_in):
        for u, w in pairs_out:
            del mate_l[u]
            del mate_r[w]
        for u, w in pairs_in:
            mate_l[u] = w
            mate_r[w] = u

    def move(v, want):
        """Make edge variable v take value `want`; returns the net (removed, added) pairs or None (state unchanged)."""
        orig = dict(mate_l)
        u, w = edge[v]
        if want:
            w2, u2 = mate_l[u], mate_r[w]
            apply([(u, w2), (u2, w)], [(u, w)])
            start, banned = u2, set()
        else:
            apply([(u, w)], [])
            start, banned = u, {(u, w)}
        p = augment(start, banned)
        if p is not None:
            apply([(lx, mate_l[lx]) for lx, _ in p if lx in mate_l], p)
        removed = {(x, y) for x, y in orig.items() if mate_l.get(x) != y}
        added = {(x, y) for x, y in mate_l.items() if orig.get(x) != y}
        if p is None:
            apply(added, removed)
            return None
        return removed, added

    def touched(pairs):
        return {i for (u, w) in pairs for i in occ[by_lr[(u, w)]]}

    steps = 0
    while viol and time.process_time() < deadline:
        steps += 1
        ci = rng.choice(sorted(viol)) if len(viol) < 64 else rng.choice(list(viol))
        cands = []
        for l in noise[ci]:
            r = move(abs(l), l > 0)
            if r is None:
                continue
            out, inn = r
            ts = touched(out) | touched(inn)
            new_bad = sum(1 for i in ts if not sat(noise[i]))
            old_bad = sum(1 for i in ts if i in viol)
            cands.append((new_bad - old_bad, l, out, inn, ts))
            apply(inn, out)                                # undo
        if not cands:
            continue
        pick = rng.choice(cands) if rng.random() < 0.2 else min(cands, key=lambda c: (c[0], rng.random()))
        _, l, out, inn, ts = pick
        apply(out, inn)
        for i in ts:
            if sat(noise[i]):
                viol.discard(i)
            else:
                viol.add(i)
    if viol:
        return None, steps
    return {v: val(v) for v in edge}, steps


def one(path, sid):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t = time.process_time()
    rec = recognize(cnf)
    if rec is None:
        print(json.dumps(dict(id=sid, result='declined', cpu=round(time.process_time() - t, 3))))
        return
    edge, noise, n = rec
    model, steps = search(edge, noise, n, random.Random(f'x151:{sid}'), t + SLICE)
    ok = model is not None and all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    print(json.dumps(dict(id=sid, result='model' if ok else ('bad_model' if model else 'none'), cpu=round(time.process_time() - t, 2),
                          steps=steps, n=n, noise=len(noise))))


def main(aa17dir, x148work, work):
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x148_hall_sat_residual as X148
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    items = [(sid, 'residual', Path(aa17dir) / 'src' / f'{sid}.cnf') for sid in X148.RESIDUAL]
    items += [(p.stem, 'fresh', p) for p in sorted(Path(x148work).glob('fresh_*.cnf'))]
    for r in (1, 2):
        for i in range(5):
            rng = random.Random(f'x151:600:{r}:{i}')
            raw, var, model = V54.sat_instance(rng, 600)
            p = work / f'fresh_600_{r}_{i}.cnf'
            p.write_text(W6.dimacs([list(c) for c in raw + V54.noise(rng, len(var), round(r * 600), model)]))
            items.append((p.stem, 'fresh600', p))
    rng = random.Random('x151:ctrl')
    rc = [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, 201), 3)) for _ in range(852)]
    p = work / 'ctrl_random3.cnf'
    p.write_text(W6.dimacs([list(c) for c in rc]))
    items.append((p.stem, 'control', p))
    items.append(('noisy_200_1_0', 'control', Path(aa17dir) / 'src' / 'noisy_200_1_0.cnf'))

    def go(it):
        sid, part, p = it
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x151_matching_search', 'one', str(p), sid], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return dict(ev[-1] if ev else dict(id=sid, result='error', stderr=pr.stderr[-300:]), set=part)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(go, items):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(row), flush=True)
    x148 = {(json.loads(l)['id'], json.loads(l)['solver']): json.loads(l) for l in open('experiments/results/x148-hall-sat-residual/run.jsonl')}
    s = {}
    for part in ('residual', 'fresh', 'fresh600', 'control'):
        g = [r for r in rows if r['set'] == part]
        s[part] = dict(n=len(g), models=sum(r['result'] == 'model' for r in g), declined=sum(r['result'] == 'declined' for r in g),
                       bad_models=sum(r['result'] == 'bad_model' for r in g), cpu=sorted(r.get('cpu') for r in g if r['result'] == 'model'),
                       x148_probsat=sum(x148.get((r['id'], 'probsat'), {}).get('result') == 'model' for r in g),
                       x148_cdcl=sum(x148.get((r['id'], 'cdcl'), {}).get('result') == 'model' for r in g))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(*sys.argv[2:4])
    else:
        main(*sys.argv[1:4])
