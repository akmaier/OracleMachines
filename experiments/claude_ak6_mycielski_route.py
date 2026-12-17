"""AK6: a route that recognizes the Mycielski structure from blinded colouring clauses and emits AI8's v13 certificate.

Recognition (no variable numbers, signs or clause order):
  1. colouring structure: every clause of width >= 3 is a vertex's at-least-one clause (ALO); its literals are that
     vertex's colour literals, all vertices have the same k; every other clause is binary (-l v -m) over colour literals
     -- of the same vertex (AMO: all C(k, 2) pairs must be present) or of two vertices (an edge-colour conflict).
     Decline if a literal is in two ALO clauses or a clause fits neither form.
  2. colour names: an edge (u, v) is present iff some binary clause joins their literals; it must pair the k colour
     literals of u and v as a bijection (k clauses). Colour indices are propagated along these bijections by BFS from
     one vertex per component; any inconsistency declines. (k = 1 has no AMO and is fine.)
  3. Mycielski peel: G is mu(G') iff there is an apex z whose neighbourhood U is independent, |U| = (|V| - 1) / 2, the
     rest C = V - U - {z} induces G', and a bijection sh: C -> U with N(sh(c)) = N_C(c) + {z} (neighbours of a shadow are
     the copy neighbours of its vertex plus the apex) -- found by matching neighbourhoods (decline if not unique up to
     twins, see below). Recurse on G' down to K_2.
     Twins (copy vertices with equal neighbourhoods) make sh ambiguous; any consistent choice is valid since the
     argument only uses the adjacency facts it checks.
  4. certificate: AI8's construction (experiments.claude_ai8_mycielski_lift) on the recognized vertex / colour literals
     -- the same lines with X[(v, a)] = the recognized literal of vertex v, colour a, in the recognized nesting.
Decision: if the instance is k-colouring of M_(k+1) (k + 1 = recursion depth + 1), UNSAT with the v13 certificate; else
decline (the route never answers SAT).
Panel: AH4's eight blinded sources (regenerated, sha256 = manifest), M7 at 6 colours (blinded with seed
'ak6:blind:<canonical sha256>'), and 20 controls: M5 / M6 at chi - 1 colours with one edge's k clauses removed or one
non-edge's k clauses added (seeded), blinded likewise. Every decision checked by v13 (in-process) under one 10 s clock.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ak6_mycielski_route
Written by Opus (Claude Opus 5.5) for todo.md task AK6.
"""
from collections import defaultdict, deque
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13   # noqa: E402

OUT = Path('experiments/results/ak6-mycielski-route')
CAP = 10.0


def colouring_structure(cnf):
    """(vertices: list of literal lists in colour order, adjacency sets) or (None, reason)."""
    alo = [c for c in cnf if len(c) >= 3]
    bins = [c for c in cnf if len(c) == 2]
    if len(alo) + len(bins) != len(cnf):
        return None, 'clause widths'
    if not alo:                                        # k = 2: ALO and AMO are a complementary pair (p v q), (-p v -q)
        sets = defaultdict(list)
        for c in bins:
            sets[frozenset(map(abs, c))].append(c)
        pairs = {vs: cs for vs, cs in sets.items() if len(cs) == 2 and set(cs[0]) == {-l for l in cs[1]}}
        edge_lits = defaultdict(set)
        for vs, cs in sets.items():
            if vs not in pairs:
                for c in cs:
                    for l in c:
                        edge_lits[abs(l)].add(-l)        # an edge clause holds the negated colour literal
        alo = []
        for vs, cs in pairs.items():
            col = {l for v in vs for l in edge_lits[v]}
            c = next((c for c in cs if set(c) == col), None)
            if c is None:
                return None, 'k = 2: colour polarity'
            alo.append(c)
        bins = [c for c in bins if c not in alo]
        if not alo:
            return None, 'no ALO clauses'
    k = len(alo[0])
    if any(len(c) != k for c in alo):
        return None, 'ALO widths'
    owner = {}
    for vi, c in enumerate(alo):
        for l in c:
            if l in owner or -l in owner:
                return None, 'literal in two ALO clauses'
            owner[l] = vi
    amo = defaultdict(set)
    pair = defaultdict(set)                 # (u, v) -> set of (lit_u, lit_v)
    for a, b in bins:
        la, lb = -a, -b
        if la not in owner or lb not in owner:
            return None, 'binary clause not over colour literals'
        u, v = owner[la], owner[lb]
        if u == v:
            amo[u].add(frozenset((la, lb)))
        else:
            if u > v:
                u, v, la, lb = v, u, lb, la
            pair[(u, v)].add((la, lb))
    n = len(alo)
    if k > 1 and any(len(amo[u]) != k * (k - 1) // 2 for u in range(n)):
        return None, 'AMO incomplete'
    colour = {}
    adj = defaultdict(set)
    nbr = defaultdict(list)
    for (u, v), ps in pair.items():
        if len(ps) != k or len({a for a, _ in ps}) != k or len({b for _, b in ps}) != k:
            return None, 'edge not a colour bijection'
        adj[u].add(v)
        adj[v].add(u)
        nbr[u].append((v, {a: b for a, b in ps}))
        nbr[v].append((u, {b: a for a, b in ps}))
    lits = [None] * n
    for s0 in range(n):
        if lits[s0] is not None:
            continue
        lits[s0] = list(alo[s0])
        q = deque([s0])
        while q:
            u = q.popleft()
            for v, m in nbr[u]:
                want = [m[l] for l in lits[u]]
                if lits[v] is None:
                    lits[v] = want
                    q.append(v)
                elif lits[v] != want:
                    return None, 'colour names inconsistent'
    return (lits, adj, k), 'ok'


def peel(V, adj):
    """V: set of vertices (graph = adj restricted to V). Returns (apex, copy list, shadow map) or None."""
    n = len(V)
    if n < 5 or (n - 1) % 2:
        return None
    m = (n - 1) // 2
    for z in sorted(V, key=lambda x: (len(adj[x] & V), x)):
        U = adj[z] & V
        if len(U) != m or any(adj[u] & U for u in U):
            continue
        C = V - U - {z}
        sh, used = {}, set()
        ok = True
        for c in sorted(C):
            want = (adj[c] & C) | {z}
            cand = [u for u in U if u not in used and (adj[u] & V) == want]
            if not cand:
                ok = False
                break
            sh[c] = min(cand)
            used.add(sh[c])
        if not ok:
            continue
        if any((adj[u] & V) != (adj[c] & C) | {z} for c, u in sh.items()):
            continue
        return z, C, sh
    return None


def recognize(cnf):
    st, why = colouring_structure([tuple(c) for c in cnf])
    if st is None:
        return None, why
    lits, adj, k = st
    V = set(range(len(lits)))
    levels = []
    while len(V) > 2:
        p = peel(V, adj)
        if p is None:
            return None, f'no Mycielski peel at {len(V)} vertices'
        levels.append(p)
        V = p[1]
    if len(V) != 2 or not (adj[min(V)] & V):
        return None, 'base is not K2'
    depth = len(levels) + 2
    if k != depth - 1:
        return None, f'{k} colours for M_{depth} (route only refutes chi - 1)'
    return dict(lits=lits, levels=levels, base=sorted(V), k=k), 'ok'


def certificate(rec, top):
    """AI8's construction over the recognized structure."""
    lits, levels, k = rec['lits'], rec['levels'], rec['k']
    defs, proof = [], []
    nxt = [top]

    def fresh(op, ls):
        nxt[0] += 1
        defs.append([nxt[0], op, ls])
        return nxt[0]

    def level(li, K, X, guard):
        if li == len(levels):
            proof.append(list(guard))
            return
        z, C, sh = levels[li]
        Cs = sorted(C)
        edges = [(v, w) for v, w in combinations(Cs, 2) if w in ADJ[v]]
        for c in K:
            K2 = [a for a in K if a != c]
            g2 = guard + [-X[(z, c)]]
            Y, P = {}, {}
            for v in Cs:
                for a in K2:
                    P[(v, a)] = fresh('and', [X[(v, c)], X[(sh[v], a)]])
                    Y[(v, a)] = fresh('or', [X[(v, a)], P[(v, a)]])
            for v in Cs:
                proof.append([Y[(v, a)] for a in K2] + g2)
                for a, b in combinations(K2, 2):
                    proof.append([-X[(v, a)], -Y[(v, b)]] + g2)
                    proof.append([-P[(v, a)], -Y[(v, b)]] + g2)
                    proof.append([-Y[(v, a)], -Y[(v, b)]] + g2)
            for v, w in edges:
                for a in K2:
                    proof.append([-X[(v, a)], -Y[(w, a)]] + g2)
                    proof.append([-P[(v, a)], -Y[(w, a)]] + g2)
                    proof.append([-Y[(v, a)], -Y[(w, a)]] + g2)
            level(li + 1, K2, Y, g2)
        proof.append(list(guard))

    global ADJ
    X = {(v, a): lits[v][a] for v in range(len(lits)) for a in range(k)}
    level(0, list(range(k)), X, [])
    return defs, proof


ADJ = None


def route(cnf):
    global ADJ
    st, _ = colouring_structure([tuple(c) for c in cnf])
    rec, why = recognize(cnf)
    if rec is None:
        return 'declined', why
    ADJ = st[1]
    top = max(abs(l) for c in cnf for l in c)
    defs, proof = certificate(rec, top)
    ok, reason = V13.check_extended([tuple(c) for c in cnf], dict(defs=defs, proof=proof))
    return ('UNSAT' if ok else 'UNSAT_unchecked'), dict(defs=len(defs), lines=len(proof), reason=reason)


def timed(cnf):
    import experiments.claude_v93_cdcl_slice as V93
    t0 = time.process_time()
    try:
        r = V93.run_slice(lambda: route(cnf), CAP)
    except (V93.Slice, TimeoutError):
        r = None
    if r is None:                                   # run_slice returns None on expiry
        r = ('timeout', None)
    return dict(result=r[0], info=r[1], cpu=round(time.process_time() - t0, 3))


def sources():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    out = []
    man = json.loads(Path('experiments/results/ah4-mycielski/manifest.json').read_text())
    for m, cnf in AH4.instances():
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'ah4:blind:{ch}'))
        e = next(x for x in man if x['canonical_sha256'] == ch)
        out.append(dict(kind='ah4', graph=m['graph'], colours=m['colours'], truth=m['truth'],
                        manifest_match=hashlib.sha256(raw).hexdigest() == e['sha256'], cnf=AH4_read(raw)))
    n, E = AH4.mycielski(7)
    cnf = AH4.colouring(n, E, 6)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    out.append(dict(kind='m7', graph='M7', colours=6, truth=False, cnf=AC17.blind(cnf, f'ak6:blind:{ch}')))
    rng = random.Random('ak6:controls')
    for i in (5, 6):
        n, E = AH4.mycielski(i)
        Es = set(E)
        for j in range(5):
            for mode in ('remove', 'add'):
                if mode == 'remove':
                    E2 = sorted(Es - {rng.choice(sorted(Es))})
                else:
                    non = [(a, b) for a in range(n) for b in range(a + 1, n) if (a, b) not in Es]
                    E2 = sorted(Es | {rng.choice(non)})
                cnf = AH4.colouring(n, E2, i - 1)
                ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
                out.append(dict(kind=f'control_{mode}', graph=f'M{i}', colours=i - 1, truth=None, cnf=AC17.blind(cnf, f'ak6:blind:{ch}')))
    return out


def AH4_read(raw):
    import verify_model as VM
    return [tuple(c) for c in VM.read_dimacs(raw)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in sources():
        r = timed(s['cnf'])
        row = {k: v for k, v in s.items() if k != 'cnf'}
        row.update(clauses=len(s['cnf']), **r)
        if r['result'] == 'timeout' and s['kind'] == 'm7':             # M7's check alone takes ~50 s (AI8): also uncapped
            t0 = time.process_time()
            v, info = route(s['cnf'])
            row['uncapped'] = dict(result=v, info=info, cpu=round(time.process_time() - t0, 3))
        rows.append(row)
        print(json.dumps(row), flush=True)
    summ = dict(load=os.getloadavg(),
                by_kind={k: dict(sources=sum(r['kind'] == k for r in rows), results=dict(__import__('collections').Counter(r['result'] for r in rows if r['kind'] == k)))
                         for k in sorted({r['kind'] for r in rows})},
                wrong=sum(r['result'] == 'UNSAT' and r['truth'] is True for r in rows),
                manifest_match=all(r.get('manifest_match', True) for r in rows))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
