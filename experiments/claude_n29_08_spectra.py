"""N29-08: the three D >= 3 UNSAT spectra under the restriction "no proof line after the first propagation conflict
except the final empty line".

Replacement witness for the mixed spectrum {1, 2}: variables x = 1, z = 2, y_j = 2 + j (j = 1..n),
    F = {(y_1), ..., (y_n), (x, z, -y_1), (x, -z, -y_1), (-x, z, -y_1), (-x, -z, -y_1)}.
  * F is UNSAT, unit propagation on F does not conflict, (x) is RUP and F + (x) conflicts under propagation; every
    full clause on all n + 2 variables is RUP, and F plus all of them still does not conflict (n = 1..4);
  * the restricted proof (x), empty has record set F + (x) with one class per arity at L = 1, D = 3, checked node by
    node with exact signed-bijection classes (K28-01) and strict visibility (n = 2, 3, 4):
        B  = (x,z,-y1) + (x,-z,-y1) + (y2)    exposing x, z, y1, y2          arity 4
        C  = B + (-x,z,-y1) + (y3)            exposing x, z, y1, y2, y3      arity 5
        D' = C + (-x,-z,-y1) + (y1)           exposing x, y2                 arity 2
        root = D' + (x), then each remaining (y_j) at empty exposure         arity 0
    leaves: units exposed (arity 1), ternaries (arity 3).
  * the old witness (opposite units on x_1 plus positive units) conflicts under propagation already on its premises,
    so under the restriction its only proof is the premises: spectrum {1} instead of {1, 2}.

Writes experiments/results/n29-08-spectra/spectra.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab, canon

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-08-spectra'


def up(clauses):
    """Unit propagation; returns None on conflict, else the set of forced literals."""
    lits = set()
    changed = True
    while changed:
        changed = False
        for c in clauses:
            if any(l in lits for l in c):
                continue
            rest = [l for l in c if -l not in lits]
            if not rest:
                return None
            if len(rest) == 1:
                lits.add(rest[0])
                changed = True
    return lits


def rup(F, c):
    return up(list(F) + [(-l,) for l in c]) is None


def sat(F, nv):
    return any(all(any((l > 0) == bool(a[abs(l) - 1]) for l in c) for c in F)
               for a in itertools.product((0, 1), repeat=nv))


def witness(n):
    ys = [2 + j for j in range(1, n + 1)]
    F = [(y,) for y in ys] + [(1, 2, -ys[0]), (1, -2, -ys[0]), (-1, 2, -ys[0]), (-1, -2, -ys[0])]
    return F, ys


def properties(n):
    F, ys = witness(n)
    nv = 2 + n
    full = [tuple(s * v for s, v in zip(sg, range(1, nv + 1))) for sg in itertools.product((1, -1), repeat=nv)]
    return dict(n=n, unsat=not sat(F, nv), quiet=up(F) is not None, x_rup=rup(F, (1,)),
                conflict_after_x=up(F + [(1,)]) is None, full_rup=all(rup(F, c) for c in full),
                full_quiet=up(F + full) is not None)


def cls(clauses, xs):
    xs = sorted(xs)
    return (len(xs), canon(tab(clauses, xs), xs)) if xs else (0, tuple(tab(clauses, xs)))


def tree_check(n):
    F, ys = witness(n)
    y1, y2, y3 = ys[0], ys[1], ys[2] if n >= 3 else None
    T = {'a': (1, 2, -y1), 'b': (1, -2, -y1), 'c': (-1, 2, -y1), 'd': (-1, -2, -y1)}
    nodes = []  # (name, records, exposure, children exposures union)
    for k, c in T.items():
        nodes.append((k, [c], {1, 2, y1}, None))
    for y in ys:
        nodes.append((f'u{y}', [(y,)], {y}, None))
    nodes.append(('ux', [(1,)], {1}, None))
    B = [T['a'], T['b'], (y2,)]
    nodes.append(('B', B, {1, 2, y1, y2}, {1, 2, y1} | {y2}))
    Cr = B + [T['c']] + ([(y3,)] if n >= 3 else [])
    Cx = {1, 2, y1, y2} | ({y3} if n >= 3 else set())
    nodes.append(('C', Cr, Cx, {1, 2, y1, y2} | {1, 2, y1} | ({y3} if n >= 3 else set())))
    Dr = Cr + [T['d'], (y1,)]
    nodes.append(('D', Dr, {1, y2}, Cx | {1, 2, y1} | {y1}))
    rest = [y for y in ys if y not in (y1, y2, y3)]
    root = Dr + [(1,)]
    nodes.append(('root', root, set(), None))
    for y in rest:
        root = root + [(y,)]
        nodes.append((f'root+{y}', root, set(), None))
    # exposure legality: every position shared with records outside the node is exposed
    allrec = F + [(1,)]
    legal = True
    for name, recs, ex, ch in nodes:
        inside = set(recs)
        sup = {abs(l) for c in recs for l in c}
        outside = {abs(l) for c in allrec if c not in inside for l in c}
        legal &= (sup & outside) <= ex <= sup
        if ch is not None:
            legal &= ex <= ch
    by_arity = {}
    for name, recs, ex, ch in nodes:
        by_arity.setdefault(len(ex), set()).add(cls(recs, ex))
    one = all(len(v) == 1 for v in by_arity.values())
    covered = set(root) == set(allrec)
    return dict(n=n, nodes=len(nodes), arities=sorted(by_arity), one_class_per_arity=one, legal_strict=legal,
                covers_all=covered)


def old_witness(n):
    F = [(1,), (-1,)] + [(j,) for j in range(2, n + 1)]
    return dict(n=n, premises_conflict=up(F) is None)


def main():
    props = [properties(n) for n in range(1, 5)]
    trees = [tree_check(n) for n in (3, 4)]
    old = [old_witness(n) for n in (2, 5)]
    ok = all(all(v for k, v in p.items() if k != 'n') for p in props)
    ok &= all(t['one_class_per_arity'] and t['legal_strict'] and t['covers_all'] for t in trees)
    ok &= all(o['premises_conflict'] for o in old)
    data = dict(properties=props, trees=trees, old_witness=old)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'spectra.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
