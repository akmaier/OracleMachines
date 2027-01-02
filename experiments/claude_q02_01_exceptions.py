"""Q02-01: can the exception argument fail? (January 2 midnight review, Section 3.)

Checks the steps of Section 3 node by node on actual optimal trees in a small exact domain:

  * p = 1: guard x = 1 and private a = 2; all model units positive (renaming signs of any position is a signed
    bijection of rows, so this loses nothing); core rows any subset of the satisfied nonunits (x v a), (x v -a),
    (-x v a);
  * m = 3 fresh positions 3, 4, 5 (W = 4), one guarded row of every width 2..4, each containing the literal x and
    an arbitrary signed set of fresh positions, up to permutation of the fresh positions; fresh units positive;
  * exact local minimum (N29-09 `one_table`); every value 1 gets the N29-09 witness tree, re-checked by T31-05
    `check_tree`, and then on that tree:
      - path bound: at most 2p - 1 distinct t (fresh units of either sign) at high nodes on every upward path;
      - every low node in a sibling of the width-W path holding a fresh unit exposes just that position;
      - every mark is high and contains a core record touching a; marks use distinct core records;
      - exceptional positions (marks, charges, arrivals starting or ending high) number at most
        B = 2pR + 2 max(0, 2p - 1), R = core records touching a;
      - at every other arrival: the node before has arity at least two, exposes exactly x and the outstanding fresh
        positions, holds every exterior row on the incoming position, every active row spans the exposure, and the
        incoming literal is false in all of them; afterwards x is exposed and the incoming position hidden;
      - after substituting the exceptional units every surviving exterior row has, as fresh support, a suffix of
        the arrival order with all literals false;
  * the least number of fresh positions whose substitution leaves such a suffix structure, for comparison with B.

Writes experiments/results/q02-01-exceptions/exceptions.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness
from experiments.claude_t31_05_layout import check_tree

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/q02-01-exceptions'
P = 1
CORE = [(1, 2), (1, -2), (-1, 2)]
FRESH = (3, 4, 5)
W = len(FRESH) + 1


def exteriors():
    """One guarded row per width, canonical under permutations of the fresh positions."""
    per_width = []
    for k in range(1, len(FRESH) + 1):
        rows = []
        for sub in itertools.combinations(FRESH, k):
            for sg in itertools.product((1, -1), repeat=k):
                rows.append(tuple([1] + [v * s for v, s in zip(sub, sg)]))
        per_width.append(rows)
    seen, out = set(), []
    for choice in itertools.product(*per_width):
        key = min(tuple(sorted(tuple(sorted(l if abs(l) == 1 else (1 if l > 0 else -1) * perm[abs(l) - 3]
                                             for l in r)) for r in choice))
                  for perm in itertools.permutations(FRESH))
        if key not in seen:
            seen.add(key)
            out.append(list(key))
    return out


def suffix_ok(rows, order, removed):
    """Rows restricted to fresh positions not in removed: survivors have a false-literal suffix of order."""
    rest = [v for v in order if v not in removed]
    for r in rows:
        if any(l > 0 and l in removed for l in r):
            continue
        sup = [l for l in r if abs(l) in rest]
        if not sup:
            continue
        if any(l > 0 for l in sup):
            return False
        if sorted(abs(l) for l in sup) != sorted(rest[len(rest) - len(sup):]):
            return False
    return True


def least_deletion(rows):
    for k in range(len(FRESH) + 1):
        for removed in itertools.combinations(FRESH, k):
            rest = [v for v in FRESH if v not in removed]
            if any(suffix_ok(rows, list(removed) + list(o), set(removed)) for o in itertools.permutations(rest)):
                return k
    return None


def analyse(R, tree, ext, core):
    var = lambda rs: {abs(l) for c in rs for l in c}
    fresh, fails = set(FRESH), []
    info = {}

    def visit(n, parent):
        if len(n) == 2:
            recs, E = [tuple(n[0])], set(n[1])
        else:
            recs, E = [], set(n[2])
            for ch in n[:2]:
                recs += visit(ch, n)
        N = var(recs)
        t = sum(1 for r in recs if len(r) == 1 and abs(r[0]) in fresh)
        info[id(n)] = dict(node=n, parent=parent, recs=recs, E=E, N=N, t=t, high=len(E) > W)
        return recs

    visit(tree, None)
    nodes = list(info.values())
    # path bound
    for d in nodes:
        up, q = [], d
        while q is not None:
            up.append(q)
            q = info[id(q['parent'])] if q['parent'] is not None else None
        if len({q['t'] for q in up if q['high']}) > max(0, 2 * P - 1):
            fails.append('path bound')
    widest = tuple(sorted(max(ext, key=len)))
    leaf = next(d for d in nodes if len(d['node']) == 2 and tuple(sorted(d['node'][0])) == widest)
    path = [leaf]
    while path[-1]['parent'] is not None:
        path.append(info[id(path[-1]['parent'])])
    sib = []
    for lower, upper in zip(path, path[1:]):
        kids = [info[id(c)] for c in upper['node'][:2]]
        sib.append(next(k for k in kids if k is not lower))
    below = lambda d: [q for q in nodes if all_recs_in(q, d)]

    def all_recs_in(q, d):
        return set(q['recs']) <= set(d['recs'])

    core_recs = [r for r in R if 2 in {abs(l) for l in r}]
    exceptional, marks_used = set(), []
    for s in sib:
        fu = [r[0] for r in s['recs'] if len(r) == 1 and abs(r[0]) in fresh]
        for q in below(s):
            qf = [r for r in q['recs'] if len(r) == 1 and abs(r[0]) in fresh]
            if qf and not q['high'] and len(q['E']) != 1:
                fails.append('low sibling node with a fresh unit exposes more than one position')
        if not fu or not s['high']:
            continue
        exceptional |= {abs(v) for v in fu}
        sub = below(s)
        if len(fu) == 1:
            marks = [s]
        else:
            two = [q for q in sub if sum(1 for r in q['recs'] if len(r) == 1 and abs(r[0]) in fresh) >= 2]
            marks = [q for q in two if not any(o is not q and all_recs_in(o, q) for o in two)]
        for mk in marks:
            if not mk['high']:
                fails.append('mark not high')
            cr = [r for r in mk['recs'] if r in core_recs]
            if not cr:
                fails.append('mark without a core record')
            marks_used.append(frozenset(cr))
    # arrivals from low siblings along the widest path
    order, steps = [], []
    for k, s in enumerate(sib):
        fu = [r[0] for r in s['recs'] if len(r) == 1 and abs(r[0]) in fresh]
        if len(fu) == 1 and not s['high']:
            before, after = path[k], path[k + 1]
            z = abs(fu[0])
            if before['high'] or after['high']:
                exceptional.add(z)
            else:
                steps.append((before, after, z, s))
        for v in fu:
            order.append(abs(v))
    Bbound = 2 * P * len(core_recs) + 2 * max(0, 2 * P - 1)
    if len(exceptional) > Bbound:
        fails.append('more exceptions than B')
    for before, after, z, s in steps:
        outstanding = {v for v in fresh if (v,) not in before['recs'] and (-v,) not in before['recs']}
        if len(before['E']) < 2:
            fails.append('arrival from arity below two')
        if before['E'] != {1} | outstanding:
            fails.append('exposure before an arrival is not x plus outstanding')
        if any(z in {abs(l) for l in r} and r not in before['recs'] for r in ext):
            fails.append('exterior row on the incoming position outside')
        hidden = before['N'] - before['E']
        active = [r for r in before['recs'] if not any(l > 0 and l in hidden for l in r)]
        for r in active:
            if {abs(l) for l in r} - hidden != before['E']:
                fails.append('active row does not span')
            if z not in {abs(l) for l in r} or (z in r):
                fails.append('incoming literal not false in an active row')
        if 1 not in after['E'] or z in after['E']:
            fails.append('after an arrival x hidden or incoming exposed')
    if not suffix_ok(ext, order, exceptional):
        fails.append('surviving rows not a false suffix')
    return sorted(set(fails)), len(exceptional), Bbound, len(marks_used)


def main():
    exts = exteriors()
    cores = [list(s) for k in range(len(CORE) + 1) for s in itertools.combinations(CORE, k)]
    table, ok = [], True
    for core in cores:
        for ext in exts:
            R = sorted(set([(1,), (2,)] + core + ext + [(v,) for v in FRESH]))
            one = one_table(R)
            e = dict(core=[list(r) for r in core], exterior=[list(r) for r in ext], local=1 if one else 2,
                     least_deletion=least_deletion(ext))
            if one:
                w = witness(R)
                e['tree_checked'] = bool(w) and check_tree(R, w)[0]
                e['failures'], e['exceptions'], e['B'], e['marks'] = analyse(R, w, ext, core)
                ok &= e['tree_checked'] and not e['failures']
            table.append(e)
            print(e, flush=True)
    ones = [e for e in table if e['local'] == 1]
    data = dict(exteriors=len(exts), decisions=len(table), score_one=len(ones),
                max_exceptions=max((e['exceptions'] for e in ones), default=None),
                max_least_deletion_score_one=max((e['least_deletion'] for e in ones), default=None),
                least_deletion_counts={str(k): sum(e['least_deletion'] == k for e in table) for k in range(4)},
                score_one_by_least_deletion={str(k): sum(e['least_deletion'] == k for e in ones) for k in range(4)},
                all_checks=ok, table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'exceptions.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: v for k, v in data.items() if k != 'table'}, flush=True)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
