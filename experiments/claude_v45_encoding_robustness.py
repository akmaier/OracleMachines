"""V45: encoding robustness of the GF(2) and counting detectors, and a literal-level counting certificate.

Literal-level counting certificate (generalizes V41, invariant under signed
renaming):
  pigeons P -- source clauses, every pigeon literal over a distinct variable
               (across all pigeons);
  holes   H -- sets of literals, pairwise EXCLUDED: for each pair (l1, l2) the
               clause (-l1 v -l2) is a source clause or, with the pre-pass, is
               RUP from the source (checked by V18's engine);
  every pigeon literal in exactly one hole; |P| > |H|.
Sound: each pigeon has a true literal, all on distinct variables, so at least
|P| true pigeon literals; each hole holds at most one.
Pre-pass (for auxiliary-variable encodings): exclusions between pigeon
literals are derived by UP (l1 and l2 assumed true -> conflict), i.e. as RUP
lemmas, and added to the exclusion graph.
Encodings at growing sizes:
  PHP(n+1, n): pairwise AMO (standard); sequential-counter AMO (Sinz,
               auxiliaries); pairwise AMO under a signed renaming;
  Tseitin on random d-regular graphs, d = 4, 6, 8: direct (2^(d-1) clauses per
               vertex) and split into a chain of 3-XORs with auxiliaries.
Routes: V40 (GF(2)), V41 (counting, positive only), the literal-level
counting with and without the pre-pass, and V36's CDCL alone.

Run from the repository root: python3 -m experiments.claude_v45_encoding_robustness
Written by Opus (Claude Opus 5.5) for todo.md task V45.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import random
import time

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v41_cardinality as V41
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v45-encoding-robustness')


# ---------- encodings ----------
def php_pairwise(n):
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(n + 1)]
    raw += [(-x(i, j), -x(k, j)) for j in range(n) for i, k in combinations(range(n + 1), 2)]
    return raw


def php_sequential(n):
    x = lambda i, j: i * n + j + 1
    nxt = [n * (n + 1)]

    def aux():
        nxt[0] += 1
        return nxt[0]
    raw = [tuple(x(i, j) for j in range(n)) for i in range(n + 1)]
    for j in range(n):
        lits = [x(i, j) for i in range(n + 1)]
        s = [aux() for _ in lits[:-1]]
        raw.append((-lits[0], s[0]))
        for i in range(1, len(lits) - 1):
            raw += [(-lits[i], s[i]), (-s[i - 1], s[i]), (-lits[i], -s[i - 1])]
        raw.append((-lits[-1], -s[-1]))
    return raw


def signed(raw, rng):
    vs = sorted({abs(l) for c in raw for l in c})
    sg = {v: rng.choice((1, -1)) for v in vs}
    return [tuple(l * sg[abs(l)] for l in c) for c in raw]


def regular_graph(rng, v, d):
    while True:
        stubs = [x for x in range(v) for _ in range(d)]
        rng.shuffle(stubs)
        edges = [tuple(sorted(stubs[i:i + 2])) for i in range(0, len(stubs), 2)]
        if all(a != b for a, b in edges) and len(set(edges)) == len(edges):
            return edges


def xor_clauses(vs, parity):
    out = []
    for signs in product((0, 1), repeat=len(vs)):
        if sum(signs) % 2 != parity:
            out.append(tuple(-v if s else v for v, s in zip(vs, signs)))
    return out


def tseitin_d(rng, v, d, split):
    edges = regular_graph(rng, v, d)
    nxt = [len(edges)]
    raw = []
    for x in range(v):
        inc = [i + 1 for i, e in enumerate(edges) if x in e]
        par = 1 if x == 0 else 0
        if not split:
            raw += xor_clauses(inc, par)
        else:
            cur = inc[0]
            for k, e in enumerate(inc[1:-1]):
                nxt[0] += 1
                y = nxt[0]
                raw += xor_clauses([cur, e, y], 0)        # y = cur xor e
                cur = y
            raw += xor_clauses([cur, inc[-1]], par)
    return raw


# ---------- literal-level counting ----------
def lit_find(cnf, prepass=False):
    excl = defaultdict(set)
    for c in cnf:
        if len(c) == 2:
            a, b = -c[0], -c[1]                     # a and b cannot both be true
            excl[a].add(b)
            excl[b].add(a)
    pig = [tuple(sorted(c, key=abs)) for c in cnf if len(c) >= 2 and len({abs(l) for l in c}) == len(c)]
    pig = list(dict.fromkeys(pig))
    if prepass and pig:
        e = V18.Engine([tuple(c) for c in cnf])
        lits = sorted({l for p in pig for l in p}, key=abs)
        if len(lits) <= 600:
            for a, b in combinations(lits, 2):
                if abs(a) != abs(b) and b not in excl[a] and e.assumptions_conflict([a, b]):
                    excl[a].add(b)
                    excl[b].add(a)
    if not pig:
        return None, excl

    def conflict(p, q):
        if {abs(l) for l in p} & {abs(l) for l in q}:
            return False
        return all(excl[l] & set(q) for l in p) and all(excl[l] & set(p) for l in q)
    if len(pig) > 2000:
        return None, excl
    nb = {i: [j for j in range(len(pig)) if j != i and conflict(pig[i], pig[j])] for i in range(len(pig))}
    for start in sorted(range(len(pig)), key=lambda i: -len(nb[i]))[:512]:
        P = [start]
        for j in sorted(nb[start], key=lambda j: -len(set(nb[j]) & set(nb[start]))):
            if all(j in nb[i] for i in P):
                P.append(j)
        if len(P) < 2:
            continue
        owner = {l: i for i in P for l in pig[i]}
        holes = []
        for l in sorted(owner, key=abs):
            for h in holes:
                if all(u in excl[l] and owner[u] != owner[l] for u in h):
                    h.append(l)
                    break
            else:
                holes.append([l])
        if len(P) > len(holes):
            return dict(pigeons=[list(pig[i]) for i in P], holes=holes), excl
    return None, excl


def lit_check(cnf, cert):
    clauses = {frozenset(c) for c in cnf}
    e = V18.Engine([tuple(c) for c in cnf])
    seen = set()
    for p in cert['pigeons']:
        if frozenset(p) not in clauses or {abs(l) for l in p} & seen or len({abs(l) for l in p}) != len(p):
            return False
        seen |= {abs(l) for l in p}
    lits = sorted(l for p in cert['pigeons'] for l in p)
    if sorted(l for h in cert['holes'] for l in h) != lits:
        return False
    for h in cert['holes']:
        for a, b in combinations(h, 2):
            if frozenset((-a, -b)) not in clauses and not e.rup((-a, -b)):
                return False
    return len(cert['pigeons']) > len(cert['holes'])


def lit_route(prepass):
    def route(raw, work):
        cnf = [tuple(c) for c in raw]
        cert, _ = lit_find(cnf, prepass)
        if cert is None or not lit_check(cnf, cert):
            return None, None
        work['step_lit_counting'] += 1
        return False, None
    return route


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(45)
    insts = []
    for n in (4, 6, 8, 10, 12):
        insts.append(('php_pairwise', n, php_pairwise(n)))
        insts.append(('php_sequential', n, php_sequential(n)))
        insts.append(('php_pairwise_signed', n, signed(php_pairwise(n), rng)))
    for d in (4, 6, 8):
        for v in (20, 60, 120):
            insts.append((f'tseitin_d{d}', v, tseitin_d(rng, v, d, False)))
            insts.append((f'tseitin_d{d}_split', v, tseitin_d(rng, v, d, True)))
    routes = [('gf2', V40.route), ('counting_pos', V41.route), ('counting_lit', lit_route(False)),
              ('counting_lit_prepass', lit_route(True)), ('cdcl', V36.route)]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, size, raw in insts:
            row = dict(family=fam, size=size, clauses=len(raw))
            for tag, r in routes:
                t = trial([tuple(c) for c in raw], False, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam]
        s[fam] = {tag: f"{sum(r[tag] for r in g)}/{len(g)}" for tag, _ in routes}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
