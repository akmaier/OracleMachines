"""L28-12: independent checks of the evening proof's strict separation at one named variable (section 1).

Context C'_n: positive units on x1..xn and one positive clause of each width 3..n; width n - w has support
X \\ P_w with P_w = {x_{w+1}, ..., x_{2w}} for 3 <= w <= n/2, the first j variables otherwise. Fragment U_q: the unit
x1 and q private positive units.

Checks:
  A. the support family: one clause per width 3..n, all distinct, and the P_w (3 <= w <= n/2) pairwise incomparable
     with both endpoints strictly increasing; width two is absent;
  B. the interval parameters a_1 = 3, h_i = D(a_i - 1), a_{i+1} = h_i + q + 1, n = 2 h_{q+2} for D = 2..6,
     q = 1..6: q + 2 windows inside [3, n/2], consecutive windows separated by more than q; the case D = 2, q = 1 gives
     n = 44 and the threshold 4n - 8 = 168;
  C. the large-fragment tree for (n, p) = (44, 168) and (44, 200): built record set by record set; every exposure
     contains the variables shared with the exterior, lies in the support, and (strict visibility) lies in the union
     of the children's exposures; every positive arity above n is used by exactly one node, arity 2 only by joins of
     two private units, arities 3..n only by single-clause leaves (one per width), arity 1 only by unit leaves;
  D. the role of width two: with a width-two clause present, its leaf and a join of two private units are different
     signed classes at arity two (exact tables), so the two-unit pairs of step 1 would need a second class there.

Writes experiments/results/l28-12-strict/strict.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import cls

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-12-strict'


def context(n):
    X = list(range(1, n + 1))
    clauses = {}
    for w in range(3, n // 2 + 1):
        P = set(range(w + 1, 2 * w + 1))
        clauses[n - w] = tuple(x for x in X if x not in P)
    for j in range(3, n + 1):
        clauses.setdefault(j, tuple(X[:j]))
    return [(x,) for x in X], [clauses[j] for j in range(3, n + 1)]


def part_a(n):
    units, cl = context(n)
    widths = sorted(len(c) for c in cl)
    Ps = [set(range(w + 1, 2 * w + 1)) for w in range(3, n // 2 + 1)]
    anti = all(not (a <= b or b <= a) for i, a in enumerate(Ps) for b in Ps[i + 1:])
    return dict(n=n, widths_ok=widths == list(range(3, n + 1)), distinct=len(set(cl)) == len(cl), antichain=anti,
                width_two_absent=2 not in widths)


def windows(D, q):
    a = [3]
    h = []
    for i in range(q + 2):
        h.append(D * (a[-1] - 1))
        a.append(h[-1] + q + 1)
    a = a[:q + 2]
    n = 2 * h[-1]
    ok = a[0] >= 3 and h[-1] <= n // 2 and all(a[i + 1] - h[i] > q for i in range(q + 1))
    return dict(D=D, q=q, windows=[[x, y] for x, y in zip(a, h)], n=n, threshold=4 * n - 8, ok=ok)


def part_c(n, p):
    units, cl = context(n)
    priv = [(n + 1 + i,) for i in range(p)]
    R = units + cl + priv
    var = lambda recs: set(abs(l) for c in recs for l in c)
    allrecs = set(R)
    nodes = []  # (records, exposure, children exposures, kind)

    def node(recs, exp, kids, kind):
        recs = frozenset(recs)
        ext = allrecs - recs
        sh = var(recs) & var(ext)
        sup = var(recs)
        legal = sh <= set(exp) <= sup
        strict = (not kids) or set(exp) <= set().union(*kids)
        nodes.append(dict(size=len(recs), arity=len(exp), kind=kind, legal=legal, strict=strict))
        return recs, set(exp)

    leaf = lambda c, kind: node([c], var([c]), [], kind)
    wide = cl[-1]
    cur, cexp = leaf(wide, 'clause leaf')
    t = 2 * n - 4
    assert 2 * t <= p
    for k in range(t):
        a, ea = leaf(priv[2 * k], 'unit leaf')
        b, eb = leaf(priv[2 * k + 1], 'unit leaf')
        pr, ep = node(a | b, ea | eb, [ea, eb], 'two private units')
        cur, cexp = node(cur | pr, cexp | ep, [cexp, ep], 'growing')
    rest = cl[:-1] + units
    assert len(rest) == t + 1
    dropped = [priv[i][0] for i in range(2 * t)]
    drop_plan = [1] + [2] * (t - 1)
    di = 0
    for k, c in enumerate(rest):
        r, er = leaf(c, 'clause leaf' if len(c) > 1 else 'unit leaf')
        if k < t:
            gone = set(dropped[di:di + drop_plan[k]])
            di += drop_plan[k]
            exp = (cexp | er) - gone
        else:
            exp = set()
        cur, cexp = node(cur | r, exp, [cexp, er], 'shrinking' if k < t else 'core root')
    for c in priv[2 * t:]:
        r, er = leaf(c, 'unit leaf')
        cur, cexp = node(cur | r, set(), [cexp, er], 'leftover')
    assert cur == allrecs
    by = {}
    for nd in nodes:
        by.setdefault(nd['arity'], set()).add(nd['kind'])
    count = {}
    for nd in nodes:
        count[nd['arity']] = count.get(nd['arity'], 0) + 1
    above = all(count[a] == 1 for a in count if a > n)
    shape = (by.get(1) == {'unit leaf'} and by.get(2) == {'two private units'}
             and all(by.get(j) == {'clause leaf'} and count[j] == 1 for j in range(3, n + 1))
             and by.get(0) <= {'core root', 'leftover'})
    return dict(n=n, p=p, nodes=len(nodes), legal=all(x['legal'] for x in nodes), strict=all(x['strict'] for x in nodes),
                arities_above_n_once=above, arity_shape_ok=shape,
                max_arity=max(count), arities_above_n=sorted(a for a in count if a > n) == list(range(n + 1, n + 2 * t + 1)))


def part_d():
    pair = cls([(5,), (6,)], {5, 6})
    two = cls([(1, 2)], {1, 2})
    return dict(pair_class_equals_width_two_clause=pair == two)


def main():
    a = [part_a(n) for n in (8, 20, 44)]
    b = [windows(D, q) for D in range(2, 7) for q in range(1, 7)]
    c = [part_c(44, 168), part_c(44, 200)]
    d = part_d()
    print(a, flush=True)
    print([x for x in b if (x['D'], x['q']) == (2, 1)], flush=True)
    print(c, d, flush=True)
    out = dict(supports=a, windows=b, strict_tree=c, width_two=d)
    ok = all(x['widths_ok'] and x['distinct'] and x['antichain'] and x['width_two_absent'] for x in a)
    ok &= all(x['ok'] for x in b) and [x for x in b if (x['D'], x['q']) == (2, 1)][0]['n'] == 44
    ok &= all(x['legal'] and x['strict'] and x['arities_above_n_once'] and x['arity_shape_ok'] and x['arities_above_n'] for x in c)
    ok &= not d['pair_class_equals_width_two_clause']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'strict.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
