"""AC9: when do two graph fragments have interchangeable interfaces in CNF? OpenGoat Note 1 §2's cover circuit, Tseitin-encoded.

Edge predicate of a graph G on vertices 0..n-1: E_G(v) = OR over edges (u, w) of (v_u AND v_w). Two circuits, both
Tseitin-encoded (AND(a, b) -> g: (-g a) (-g b) (g -a -b); OR(xs) -> g: (-g xs) and (g -x) each; empty OR: (-g)):
  direct  A(G)     one AND gate per edge, output o = OR of them
  cover   B(G, C)  each edge is owned by an endpoint in C (u if u in C else w; edges with no endpoint in C are dropped -- the
                   'proposed substitution' reuses a cover circuit whose cover may not cover G); per owner c:
                   k_c = AND(v_c, OR(owned neighbours)), o = OR(k_c)
Interface: v_0..v_(n-1) and o (DIMACS 1..n and n+1 in both fragments); gate variables are internal.
Interchangeable: the projections exists-internal(A) and exists-internal(B) are the same relation on the interface. Both are
compared on every interface pin (2^(n+1) assignments): pin, unit-propagate the Tseitin clauses (all gates are determined
once the inputs are pinned; an unassigned variable after propagation would be reported), and record SAT / UNSAT.
Prediction checked: B(G, C) is interchangeable with A(G) iff C is a vertex cover of G; on failure a distinguishing pin is
returned, and the minimum-weight one is compared with 'the endpoints of an uncovered edge, o = 0'.
Sweep: every graph on n = 4 and n = 5 labelled vertices (2^6, 2^10 edge sets) x every C (2^n). Named controls (the review's):
P5 with cover {1, 3}; + chord (1, 3) (inside the cover); + chord (0, 2) (outside: distinguished at v = 10100).
Cost under signed shuffles: for paths / cycles with chords at n = 5 .. 9, B is shuffled (variables renamed with signs,
literals and clauses shuffled; seed 'ac9:<graph>'), then (1) gates are recovered syntactically, (2) the interface is
recovered blind as the variables never defined by a gate (inputs) plus the gate output used by no gate (o), (3) the
relation is compared with A's on every pin through the planted interface map. CPU of encoding, recovery and comparison and
the clause / variable counts are reported.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac9_fragment_interfaces
Written by Opus (Claude Opus 5.5) for todo.md task AC9.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import random
import time

OUT = Path('experiments/results/ac9-fragment-interfaces')


class Enc:
    def __init__(self, n):
        self.n = n
        self.nv = n + 1                                   # o = n + 1
        self.cl = []

    def new(self):
        self.nv += 1
        return self.nv

    def AND(self, a, b, g=None):
        g = g or self.new()
        self.cl += [(-g, a), (-g, b), (g, -a, -b)]
        return g

    def OR(self, xs, g=None):
        g = g or self.new()
        if not xs:
            self.cl.append((-g,))
            return g
        self.cl.append((-g, *xs))
        self.cl += [(g, -x) for x in xs]
        return g


def direct(n, E):
    e = Enc(n)
    gs = [e.AND(u + 1, w + 1) for u, w in E]
    e.OR(gs, g=n + 1)
    return e.cl, e.nv


def cover(n, E, C):
    e = Enc(n)
    groups = defaultdict(list)
    for u, w in E:
        if u in C:
            groups[u].append(w)
        elif w in C:
            groups[w].append(u)
    ks = [e.AND(c + 1, e.OR([x + 1 for x in groups[c]])) for c in sorted(groups)]
    e.OR(ks, g=n + 1)
    return e.cl, e.nv


def propagate(cl, A):
    A = dict(A)
    changed = True
    while changed:
        changed = False
        for c in cl:
            un, sat = [], False
            for l in c:
                v = A.get(abs(l))
                if v is None:
                    un.append(l)
                elif v == (l > 0):
                    sat = True
                    break
            if sat:
                continue
            if not un:
                return None
            if len(un) == 1:
                A[abs(un[0])] = un[0] > 0
                changed = True
    return A


def relation(cl, nv, iface):
    """iface: list of (variable, sign) in interface order; returns the set of satisfiable pins (tuples of bools)."""
    out = set()
    for bits in product((False, True), repeat=len(iface)):
        A = {v: (b if s > 0 else not b) for (v, s), b in zip(iface, bits)}
        r = propagate(cl, A)
        if r is None:
            continue
        assert len(r) == nv, 'unassigned after propagation'
        out.add(bits)
    return out


def is_cover(E, C):
    return all(u in C or w in C for u, w in E)


def sweep():
    rows = []
    for n in (4, 5):
        pairs = list(combinations(range(n), 2))
        iface = [(i, 1) for i in range(1, n + 2)]
        for mask in range(1 << len(pairs)):
            E = [p for i, p in enumerate(pairs) if mask >> i & 1]
            ra = relation(*direct(n, E), iface)
            for cm in range(1 << n):
                C = {i for i in range(n) if cm >> i & 1}
                rb = relation(*cover(n, E, C), iface)
                diff = sorted(ra ^ rb, key=lambda b: (sum(b), b))
                pin = None
                if diff:
                    d = diff[0]
                    sel = {i for i in range(n) if d[i]}
                    pin = dict(v=''.join('1' if d[i] else '0' for i in range(n)), o=int(d[n]),
                               uncovered_edge_endpoints=any(sel == {u, w} for u, w in E if u not in C and w not in C))
                rows.append(dict(n=n, E=E, C=sorted(C), cover=is_cover(E, C), interchangeable=not diff, pin=pin))
    return rows


def recover(cl):
    """Syntactic Tseitin gate recovery on a signed-shuffled CNF: AND / OR definitions g <-> AND / OR of literals."""
    bins = defaultdict(set)
    for c in cl:
        if len(c) == 2:
            bins[c[0]].add(c[1])
            bins[c[1]].add(c[0])
    defs = {}
    for c in cl:
        if len(c) < 2:
            continue
        for g in c:                                        # (g v -x1 ... -xk) with (-g v xi) for all i: g <-> AND(xi)
            rest = [-l for l in c if l != g]
            if all(x in bins[-g] for x in rest) and abs(g) not in defs:
                defs[abs(g)] = (g > 0, rest)
    units = [c[0] for c in cl if len(c) == 1]
    for u in units:                                      # empty OR: (-g)
        defs.setdefault(abs(u), (u < 0, []))
    used = {abs(x) for _, xs in defs.values() for x in xs}
    inputs = sorted({abs(l) for c in cl for l in c} - set(defs))
    outs = sorted(set(defs) - used)
    return defs, inputs, outs


def shuffle(cl, nv, seed):
    rng = random.Random(seed)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, nv + 1)}
    ren = {v: sg[v] * perm[v - 1] for v in range(1, nv + 1)}
    out = [tuple((1 if l > 0 else -1) * ren[abs(l)] for l in c) for c in cl]
    out = [tuple(rng.sample(c, len(c))) for c in out]
    rng.shuffle(out)
    return out, ren


def costs():
    res = []
    for n in range(5, 10):
        path = [(i, i + 1) for i in range(n - 1)]
        cyc = path + [(n - 1, 0)]
        C = set(range(1, n, 2))
        cyc_C = C | ({0} if n % 2 else set())
        for name, E, Cv in ((f'P{n}', path, C), (f'P{n}+chord(1,3)', path + [(1, 3)], C), (f'P{n}+chord(0,2)', path + [(0, 2)], C),
                            (f'C{n}', cyc, cyc_C), (f'C{n}+chord(0,2)', cyc + [(0, 2)], cyc_C)):
            t0 = time.process_time()
            ca, na = direct(n, E)
            cb, nb = cover(n, E, Cv)
            t_enc = time.process_time() - t0
            sb, ren = shuffle(cb, nb, f'ac9:{name}')
            t0 = time.process_time()
            defs, inputs, outs = recover(sb)
            t_rec = time.process_time() - t0
            planted_inputs = sorted(abs(ren[i]) for i in range(1, n + 1))
            iface_b = [(abs(ren[i]), 1 if ren[i] > 0 else -1) for i in range(1, n + 2)]
            t0 = time.process_time()
            ra = relation(ca, na, [(i, 1) for i in range(1, n + 2)])
            rb = relation(sb, nb, iface_b)
            t_cmp = time.process_time() - t0
            diff = sorted(ra ^ rb, key=lambda b: (sum(b), b))
            res.append(dict(graph=name, n=n, edges=len(E), cover=sorted(Cv), is_cover=is_cover(E, Cv),
                            A=dict(vars=na, clauses=len(ca)), B=dict(vars=nb, clauses=len(cb)),
                            interchangeable=not diff, pin=(''.join('1' if b else '0' for b in diff[0][:n]) + f' o={int(diff[0][n])}') if diff else None,
                            blind_inputs_ok=inputs == planted_inputs, blind_output_ok=outs == [abs(ren[n + 1])], gates=len(defs),
                            cpu=dict(encode=round(t_enc, 5), recover=round(t_rec, 5), compare=round(t_cmp, 4)), pins=2 ** (n + 1)))
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    rows = sweep()
    t_sweep = time.process_time() - t0
    (OUT / 'sweep.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    named = []
    path = [(0, 1), (1, 2), (2, 3), (3, 4)]
    for nm, E in (('P5', path), ('P5+chord(1,3)', path + [(1, 3)]), ('P5+chord(0,2)', path + [(0, 2)])):
        r = next(x for x in rows if x['n'] == 5 and x['E'] == sorted(E) and x['C'] == [1, 3])
        named.append(dict(name=nm, **{k: r[k] for k in ('cover', 'interchangeable', 'pin')}))
    cs = costs()
    (OUT / 'costs.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in cs))
    s = dict(pairs=len(rows), sweep_cpu=round(t_sweep, 1),
             by_n={n: dict(Counter(f"cover={r['cover']}/interchangeable={r['interchangeable']}" for r in rows if r['n'] == n)) for n in (4, 5)},
             prediction_holds=all(r['cover'] == r['interchangeable'] for r in rows),
             failures=sum(not r['interchangeable'] for r in rows),
             failure_pin_is_uncovered_edge=sum(bool(r['pin'] and r['pin']['uncovered_edge_endpoints']) for r in rows),
             failure_pin_o=dict(Counter(r['pin']['o'] for r in rows if r['pin'])),
             named=named, costs=cs)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'costs'}, indent=1))
    for c in cs:
        print(c['graph'], c['is_cover'], c['interchangeable'], c['pin'], c['blind_inputs_ok'], c['blind_output_ok'], c['A'], c['B'], c['cpu'])


if __name__ == '__main__':
    main()
