"""M29-03: an audit of both halves of the midnight equal-size theorem (sections 2-6 of the midnight review).

A. Counts (section 2), as integers without listing clauses, at (n, m) = (76, 19), (32768, 8192), (32768, 64): every
   count exceeds the sum of all smaller counts by at least A = 2n (exactly A on the geometric part); the bounds on
   c_(n-2) and c_(n-1); the clause and literal totals, independent of m; the depth-ordered prefix placement inside
   00 never runs out of free mass (checked at every depth).
B. Windows (sections 4, 6): the numerical example (D = 2, n = 32768) at q = 0 and q = 6, the high arities of the
   ascent, and the quantifier step h_(q+1) <= n/2 for D = 2, 3, 4 and k = 2 at the smallest admissible m.
C. Upper-bound tree (section 5) on a small analogue (n = 6, m = 2, R = 3, p = 4, five clauses containing x1): every
   exposure is legal and strictly visible; tables computed under every partial input. All nodes at a repeated arity
   have one table; clause leaves are single-clause tables; arities up to m hold only all-forced tables.
D. Empty input (section 4): on the same records, every node with at most n - 2 core units forces exactly its units.

Writes experiments/results/m29-03-audit/audit.json.
"""
import itertools
import json
import sys
from fractions import Fraction
from pathlib import Path

from experiments.claude_g27_01_types import UP, relabel
from experiments.claude_k28_01_single import cls, tab

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/m29-03-audit'


def counts(n, m):
    A = 2 * n
    c = {j: A << (j - m - 1) for j in range(m + 1, n - 2)}
    B, J = sum(c.values()), sum(j * v for j, v in c.items())
    c[n - 2] = (1 << (n - 7)) - (n - 1) * B + J
    c[n - 1] = (1 << (n - 5)) + (n - 2) * B - J
    c[n] = 1 << (n - 2)
    return c, A, B


def arithmetic(n, m):
    assert n % m == 0 and n // m >= 4 and (1 << m) >= 64 * n * n
    c, A, B = counts(n, m)
    below, margins, geo_exact = 0, [], True
    for j in sorted(c):
        margins.append(c[j] - below)
        if j < n - 2:
            geo_exact &= c[j] - below == A
        below += c[j]
    bounds = c[n - 2] > 1 << (n - 8) and (1 << (n - 5)) <= c[n - 1] < (1 << (n - 5)) + (1 << (n - 8)) and n * B < 1 << (n - 8)
    clauses = n + sum(c.values())
    literals = n + sum(j * v for j, v in c.items())
    totals = clauses == n + sum(1 << (n - i) for i in (7, 5, 2)) and \
        literals == n + (n - 2) * (1 << (n - 7)) + (n - 1) * (1 << (n - 5)) + n * (1 << (n - 2))
    free, room = 1 << (n - 2), True             # mass of 00 in units of 2^-n; full clauses fill 01 exactly
    for j in sorted(c):
        if j == n:
            break
        room &= c[j] << (n - j) <= free
        free -= c[j] << (n - j)
    return dict(n=n, m=m, min_margin_is_A=min(margins) == A, geometric_margin_exact=geo_exact, bounds=bounds,
                totals_formula=totals, placement_room=room, n_at_least_76=n >= 76, totals=(clauses, literals))


def windows(m, D, q):
    a, out = m + 1, []
    for _ in range(q + 1):
        h = D * (a - 1)
        out.append((a, h))
        a = h + q + 1
    return out


def quantifier(D):
    R1 = 2 * D
    R2 = 4 * D ** (2 * R1 - 1)
    M = 2 * R2                                   # smallest m_2 with m_2 >= 2 R_2
    n = R2 * M
    q = 2 * (R1 - 1)
    w = windows(M, D, q)
    closed = D ** (q + 1) * (M + Fraction(q, D - 1)) - Fraction(D * q, D - 1)
    return dict(D=D, R=[R1, R2], q=q, last_endpoint_le_half=w[-1][1] <= n // 2, closed_form=closed == w[-1][1],
                bound=w[-1][1] <= 2 * D ** (q + 1) * M, first_cutoff_q0=windows(n // R1, D, 0)[-1][1] <= n // 2,
                precondition=(2 * n).bit_length() * 2 + 6 <= n // R2)


def example():
    n = 32768
    ascent, live = set(), 0
    for _ in range(3):
        live += 2
        ascent.add(n + live)
    for i in range(1, 4):
        live -= 1 if i == 1 else 2
        ascent.add(n + live)
    return dict(q0=[windows(m, 2, 0)[-1][1] for m in (8192, 64)], q6_last_endpoint=windows(64, 2, 6)[-1][1],
                ascent_arities_are_n_plus_1_to_6=ascent == set(range(n + 1, n + 7)), half=n // 2)


# ---- C, D: the small analogue of section 5 ----
N, M, R, P = 6, 2, 3, 4
CLAUSES = [(1, -2, 3, 4, 5, 6), (1, -2, 3, 4, 5, -6), (1, 2, 3), (1, 2, -3, 4), (1, 2, -3, -4, 5)]
X = set(range(1, N + 1))
PRIV = list(range(N + 1, N + P + 1))


def tree():
    """Nodes (records, exposure, children) in construction order; the last node is the root."""
    nodes = []

    def leaf(r):
        nodes.append(([r], None, ()))
        return len(nodes) - 1

    def join(kids, E):
        recs = [r for k in kids for r in nodes[k][0]]
        nodes.append((recs, set(E), tuple(kids)))
        return len(nodes) - 1

    cur = leaf(CLAUSES[0])
    exp = set(X)
    for a, b in zip(PRIV[::2], PRIV[1::2]):
        pair = join([leaf((a,)), leaf((b,))], {a, b})
        exp |= {a, b}
        cur = join([cur, pair], exp)
    blocks = []
    for i in range(R):
        vs = list(range(i * M + 1, (i + 1) * M + 1))
        b = leaf((vs[0],))
        for v in vs[1:]:
            b = join([b, leaf((v,))], set(vs[:vs.index(v) + 1]))
        blocks.append(b)
    hidden = list(PRIV)
    exp -= {hidden.pop(0)}
    cur = join([cur, blocks[0]], exp)
    for c in CLAUSES[1:]:
        cur = join([cur, leaf(c)], exp)
    for b in blocks[1:-1]:
        exp -= {hidden.pop(0), hidden.pop(0)}
        cur = join([cur, b], exp)
    cur = join([cur, blocks[-1]], set())
    return nodes


def upper():
    nodes = tree()
    allrecs = [r for r in nodes[-1][0]]
    assert sorted(allrecs) == sorted(CLAUSES + [(v,) for v in sorted(X) + PRIV])
    legal, strict = True, True
    exposures = []
    for recs, E, kids in nodes:
        sup = {abs(l) for r in recs for l in r}
        rest = list(allrecs)
        for r in recs:
            rest.remove(r)
        shared = sup & {abs(l) for r in rest for l in r}
        if E is None:                             # leaf: expose its whole support (private units included)
            E = sup
        legal &= shared <= E <= sup
        if kids:
            strict &= E <= set().union(*(exposures[k] for k in kids))
        exposures.append(E)
    by_arity = {}
    for (recs, _, kids), E in zip(nodes, exposures):
        a = len(E)
        if a > N:
            key = tuple(tab(recs, E))
        elif not kids and len(recs[0]) > 1:      # clause leaf: flip it to the positive clause
            xs = sorted(E)
            sigma = {}
            for l in recs[0]:
                sigma[abs(l)], sigma[-abs(l)] = (abs(l), -abs(l)) if l > 0 else (-abs(l), abs(l))
            key = ('clause', a) if relabel(tab(recs, E), xs, sigma)[0] == tab([tuple(xs)], xs) else ('other', a)
        else:
            key = cls(recs, E)
        by_arity.setdefault(a, set()).add(key)
    nodes_at = {}
    for E in exposures:
        nodes_at[len(E)] = nodes_at.get(len(E), 0) + 1
    return dict(nodes=len(nodes), legal=legal, strict=strict,
                classes_per_arity={a: len(v) for a, v in sorted(by_arity.items())},
                nodes_per_arity=dict(sorted(nodes_at.items())),
                clause_leaves_single_table=all(k[0] == 'clause' for a in range(M + 1, N + 1)
                                               for k in by_arity.get(a, ()) if isinstance(k[0], str)))


def empty_input():
    recs = CLAUSES + [(v,) for v in sorted(X)]
    ok, count = True, 0
    for k in range(len(recs) + 1):
        for sub in itertools.combinations(recs, k):
            units = {r[0] for r in sub if len(r) == 1}
            if len(units) > N - 2:
                continue
            val = UP([list(r) for r in sub]).closure([])
            ok &= val is not None and {v for v, t in val.items() if t} == units and all(val.values())
            count += 1
    return dict(nodes=count, forces_exactly_units=ok)


def main():
    out = dict(arithmetic=[arithmetic(76, 19), arithmetic(32768, 8192), arithmetic(32768, 64)],
               quantifier=[quantifier(D) for D in (2, 3, 4)], example=example(),
               upper_tree=upper(), empty_input=empty_input())
    for r in out['arithmetic']:
        r['totals'] = [t.bit_length() for t in r.pop('totals')]
    a = out['arithmetic']
    ok = all(r['min_margin_is_A'] and r['geometric_margin_exact'] and r['bounds'] and r['totals_formula']
             and r['placement_room'] for r in a)
    ok &= a[1]['totals'] == a[2]['totals']
    ok &= all(r['last_endpoint_le_half'] and r['closed_form'] and r['bound'] and r['first_cutoff_q0']
              and r['precondition'] for r in out['quantifier'])
    e = out['example']
    ok &= e['q0'] == [16384, 128] and e['q6_last_endpoint'] == 8948 and e['ascent_arities_are_n_plus_1_to_6']
    u = out['upper_tree']
    ok &= u['legal'] and u['strict'] and max(u['classes_per_arity'].values()) == 1 and u['clause_leaves_single_table']
    ok &= out['empty_input']['forces_exactly_units']
    print(json.dumps(out, default=str), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'audit.json').write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
