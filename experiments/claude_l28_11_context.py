"""L28-11: independent checks of the context review's fixed-interface separation (local exposure) and its strict
comparison, at the smallest context C_8 (D = 2, q = 0).

C_n: positive units on x1..xn and one positive clause on each support S_j, 2 <= j <= n; S_{n-w} = X \\ P_w with
P_w = {x_{w+1}, ..., x_{2w}} for 2 <= w <= n/2, otherwise the first j variables. U_p: the unit x1 and p private
positive units. Leaves hold one record, joins are binary.

Relaxed observer (sound for 'no tree'): inv = (arity, conflict on empty input, conflicting total inputs, forced
exposed literals), each a function of the signed table class.

Checks:
  A. supports: one clause per width 2..n, P_w pairwise incomparable (n = 8, 12, 16); windows for q = 0..4, D = 2..4;
  B. U_0 + C_8 under local exposure: no one-class tree (relaxed, exhaustive);
  C. U_7 + C_8 under local exposure: the review's tree (private units on x1 exposing only x1, core units with
     n + 1 - i private variables exposed, then the clauses at arity n + 1) is legal, has one node kind per arity, and
     violates strict visibility exactly at the step adding x2 (reintroduction of private variables);
  D. U_1 + C_8 and U_2 + C_8 under strict visibility: no one-class tree (relaxed, exhaustive), consistent with the
     review's claim that strict binary trees need two for every p.

Writes experiments/results/l28-11-context/context.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import capok, minimize
from experiments.claude_k28_03_caps import dpc
from experiments.claude_l28_07_binary import inv, options_inv

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-11-context'


def context(n):
    X = list(range(1, n + 1))
    cl = {}
    for w in range(2, n // 2 + 1):
        P = set(range(w + 1, 2 * w + 1))
        cl[n - w] = tuple(x for x in X if x not in P)
    for j in range(2, n + 1):
        cl.setdefault(j, tuple(X[:j]))
    return [(x,) for x in X], [cl[j] for j in range(2, n + 1)]


def part_a():
    rows = []
    for n in (8, 12, 16):
        u, cl = context(n)
        Ps = [set(range(w + 1, 2 * w + 1)) for w in range(2, n // 2 + 1)]
        rows.append(dict(n=n, widths=sorted(len(c) for c in cl) == list(range(2, n + 1)),
                         antichain=all(not (a <= b or b <= a) for i, a in enumerate(Ps) for b in Ps[i + 1:])))
    win = []
    for D in (2, 3, 4):
        for q in range(5):
            a, ws = 2, []
            for _ in range(q + 2):
                h = D * (a - 1)
                ws.append([a, h])
                a = h + q + 1
            n = 2 * ws[-1][1]
            win.append(dict(D=D, q=q, windows=ws, n=n,
                            ok=all(ws[i + 1][0] - ws[i][1] > q for i in range(q + 1)) and ws[-1][1] <= n // 2))
    return rows, win


def records(n, p):
    u, cl = context(n)
    return u + cl + [(n + 1 + i,) for i in range(p)]


def part_b():
    R = records(8, 0)
    return dict(records=len(R), relaxed_one_class_tree=bool(dpc(R, 1, options_inv(R), 1, 2)))


def part_c(n=8):
    p = n - 1
    u, cl = context(n)
    priv = [(n + 1 + i,) for i in range(p)]
    R = u + cl + priv
    allr = set(R)
    var = lambda recs: set(abs(l) for c in recs for l in c)
    nodes = []

    def add(recs, exp, kids, kind):
        ext = allr - set(recs)
        sh = var(recs) & var(ext)
        nodes.append(dict(arity=len(exp), kind=kind, legal=sh <= set(exp) <= var(recs),
                          strict=(not kids) or set(exp) <= set().union(*kids)))
        return set(exp)

    cur = [u[0]]
    e = add(cur, {1}, [], 'unit leaf')
    for c in priv:
        ec = add([c], var([c]), [], 'unit leaf')
        cur = cur + [c]
        e = add(cur, {1}, [e, ec], 'forced, x1 only')
    for i in range(2, n + 1):
        ec = add([u[i - 1]], {i}, [], 'unit leaf')
        cur = cur + [u[i - 1]]
        exp = set(range(1, i + 1)) | {n + 1 + k for k in range(n + 1 - i)}
        e = add(cur, exp, [e, ec], 'forced, arity n+1')
    for j, c in enumerate(cl):
        ec = add([c], var([c]), [], 'clause leaf')
        cur = cur + [c]
        last = j == len(cl) - 1
        exp = set() if last else set(range(1, n + 1)) | {n + 1}
        e = add(cur, exp, [e, ec], 'root' if last else 'forced, arity n+1')
    by = {}
    for nd in nodes:
        by.setdefault(nd['arity'], set()).add(nd['kind'])
    strict_fail = [k for k, nd in enumerate(nodes) if not nd['strict']]
    first_fail = nodes[strict_fail[0]] if strict_fail else None
    return dict(n=n, p=p, nodes=len(nodes), legal=all(nd['legal'] for nd in nodes),
                kinds_per_arity={a: sorted(k) for a, k in sorted(by.items())},
                strict_failures=len(strict_fail), first_strict_failure_kind=first_fail and first_fail['kind'],
                first_strict_failure_arity=first_fail and first_fail['arity'])


def strict_relaxed_feasible(R, cap):
    """Strict-visibility binary singleton-leaf trees with at most cap invariant values per arity."""
    n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    sup, sh = {}, {}
    for m in range(1, 1 << n):
        s = frozenset().union(*(V[i] for i in range(n) if m >> i & 1))
        o = frozenset().union(*(V[i] for i in range(n) if not m >> i & 1)) if m != full else frozenset()
        sup[m], sh[m] = s, s & o
    caps = {None: cap}
    lab = {}

    def L(m, E):
        if (m, E) not in lab:
            lab[(m, E)] = inv([R[i] for i in range(n) if m >> i & 1], sorted(E))
        return lab[(m, E)]

    st = {}
    for m in sorted(range(1, 1 << n), key=lambda x: bin(x).count('1')):
        out = {}
        if m & (m - 1) == 0:
            extra = sorted(sup[m] - sh[m])
            for k in range(len(extra) + 1):
                for a in itertools.combinations(extra, k):
                    E = sh[m] | frozenset(a)
                    out.setdefault(E, []).append(frozenset([L(m, E)]))
        else:
            low, sub = m & -m, (m - 1) & m
            while sub:
                if sub & low:
                    for E1, S1 in st[sub].items():
                        for E2, S2 in st[m ^ sub].items():
                            vis = (E1 | E2) & sup[m]
                            if not sh[m] <= vis:
                                continue
                            pairs = [a | b for a in S1 for b in S2 if capok(a | b, caps)]
                            if not pairs:
                                continue
                            extra = sorted(vis - sh[m])
                            for k in range(len(extra) + 1):
                                for x in itertools.combinations(extra, k):
                                    E = sh[m] | frozenset(x)
                                    c = L(m, E)
                                    for u in pairs:
                                        if capok(u | {c}, caps):
                                            out.setdefault(E, []).append(u | {c})
                sub = (sub - 1) & m
        st[m] = {E: minimize(v) for E, v in out.items()}
    return bool(st[full])


def part_d():
    return [dict(p=p, records=len(records(8, p)), strict_relaxed_one_class_tree=strict_relaxed_feasible(records(8, p), 1))
            for p in (1, 2)]


def main():
    a, win = part_a()
    print(a, [w for w in win if w['D'] == 2 and w['q'] == 0], flush=True)
    b = part_b()
    print(b, flush=True)
    c = part_c()
    print(c, flush=True)
    d = part_d()
    print(d, flush=True)
    out = dict(supports=a, windows=win, local_U0=b, local_U7_tree=c, strict_U1_U2=d)
    ok = all(r['widths'] and r['antichain'] for r in a) and all(w['ok'] for w in win)
    ok &= [w for w in win if w['D'] == 2 and w['q'] == 0][0]['n'] == 8
    ok &= not b['relaxed_one_class_tree'] and c['legal'] and c['first_strict_failure_kind'] == 'forced, arity n+1'
    ok &= all(len(k) == 1 or set(k) <= {'unit leaf', 'forced, x1 only'} or set(k) <= {'root'}
              for k in c['kinds_per_arity'].values())
    ok &= all(not r['strict_relaxed_one_class_tree'] for r in d)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'context.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
