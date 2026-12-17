"""An independently written checker for oracle-cert-14 gf2_cover certificates (same acceptance as
verify_certificate_v14.check_cover; shares no code with it).

Rules (as v14 states them): every equation [vars, rhs] has 1..8 distinct positive variables and rhs 0 / 1, and each of
its violating assignments is excluded by a source clause (compared as literal sets); every derived equation is the
GF(2) sum of the listed equations (repeats cancel) and lies over X (1..64 distinct positive variables); the derived system
is either inconsistent (accept) or has at most 2^20 solutions over X, each falsifying a source clause over X (accept),
else reject.
Implementation (deliberately different from v14): equations as sorted variable tuples summed with a Counter of
multiplicities mod 2; the derived system as a list of 0/1 coefficient rows over X's positions, reduced column by column
(forward elimination, then back substitution); solutions enumerated recursively over the free columns; source clauses
over X kept as frozensets of literals and tested by evaluating each literal.
Written by Opus (Claude Opus 5.5) for todo.md task AL6.
"""
from collections import Counter
from itertools import product


def _isint(v):
    return type(v) is int


def check(clauses, cert):
    eqs, derived, X = cert.get('eqs'), cert.get('derived'), cert.get('X')
    if type(X) is not list or not 1 <= len(X) <= 64 or not all(_isint(v) and v > 0 for v in X) or len(set(X)) != len(X):
        return False, 'X'
    if type(eqs) is not list or type(derived) is not list:
        return False, 'lists'
    have = set(frozenset(c) for c in clauses)
    E = []
    for i, e in enumerate(eqs):
        if type(e) is not list or len(e) != 2 or type(e[0]) is not list or not _isint(e[1]) or e[1] not in (0, 1):
            return False, f'equation {i}'
        vs, rhs = e
        if not 1 <= len(vs) <= 8 or not all(_isint(v) and v > 0 for v in vs) or len(set(vs)) != len(vs):
            return False, f'equation {i} variables'
        for signs in product((False, True), repeat=len(vs)):          # True = variable set to 1
            if sum(signs) % 2 == rhs:
                continue
            if frozenset((-v if s else v) for v, s in zip(vs, signs)) not in have:
                return False, f'equation {i} not implied'
        E.append((tuple(sorted(vs)), rhs))
    col = {v: k for k, v in enumerate(X)}
    rows = []
    for i, d in enumerate(derived):
        if type(d) is not list or not all(_isint(k) and 0 <= k < len(E) for k in d):
            return False, f'derived {i}'
        cnt, rhs = Counter(), 0
        for k in d:
            for v in E[k][0]:
                cnt[v] += 1
            rhs += E[k][1]
        support = [v for v, c in cnt.items() if c % 2]
        if any(v not in col for v in support):
            return False, f'derived {i} outside X'
        row = [0] * len(X)
        for v in support:
            row[col[v]] = 1
        rows.append(row + [rhs % 2])
    # forward elimination
    w = len(X)
    pivots = []
    r = 0
    for c in range(w):
        p = next((i for i in range(r, len(rows)) if rows[i][c]), None)
        if p is None:
            continue
        rows[r], rows[p] = rows[p], rows[r]
        for i in range(len(rows)):
            if i != r and rows[i][c]:
                rows[i] = [a ^ b for a, b in zip(rows[i], rows[r])]
        pivots.append(c)
        r += 1
    for i in range(r, len(rows)):
        if rows[i][w]:
            return True, None                                     # 0 = 1
    free = [c for c in range(w) if c not in pivots]
    if len(free) > 20:
        return False, 'too many solutions'
    final = [frozenset(c) for c in clauses if all(abs(l) in col for l in c)]
    points = set()                       # full-width clauses: the single X point each excludes, as a 0/1 tuple
    partial = []
    for c in final:
        if len({abs(l) for l in c}) == w and len(c) == w:
            pt = [0] * w
            for l in c:
                pt[col[abs(l)]] = 0 if l > 0 else 1
            points.add(tuple(pt))
        else:
            partial.append(c)

    def falsified(val):
        if tuple(val) in points:
            return True
        return any(all(val[col[abs(l)]] != (l > 0) for l in c) for c in partial)

    def rec(i, val):
        if i == len(free):
            for k, c in enumerate(pivots):
                val[c] = rows[k][w] ^ (sum(rows[k][f] & val[f] for f in free) & 1)
            return falsified(val)
        for b in (0, 1):
            val[free[i]] = b
            if not rec(i + 1, val):
                return False
        return True
    if not rec(0, [0] * w):
        return False, 'uncovered solution'
    return True, None
