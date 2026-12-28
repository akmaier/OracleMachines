"""J28-03: keeping the final empty line out of the record set.

R is the completed normalized record set (premises, lemmas and the final []); R- is R without the final [] (the
record set of the valid prefix). Tables are G27-01 tables.

  effect     exhaustive over every tree of R for the Horn chain H_2, H_3 and the opposite units U_2: for each node
             N, the table of N on its forced interface equals the table of N - {[]} iff [] is not in N or N - {[]}
             conflicts by unit propagation; the root never changes.
  chains     the review's bounded fan-in chain ([] first, then the records in sorted order), the same chain over R-,
             and the chain over R- in unit-propagation order, for H_n (n = 2..5) and U_n (n = 2..4): the largest
             number of tables at one arity up to signed renaming, and whether every join is all-conflict.
  order      the review's (x), [] versus [], (x) example has different prefix record sets; a second example has one
             prefix record set with an accepted and a rejected order.
  tracked    the tracked refutation random3__164_15: R and R- have the all-conflict table at the empty interface
             and at the G27-01 interface, and a unit-propagation core of R- found by reasons and shrunk by deletion.

Writes experiments/results/j28-03-final/final.json.
"""
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize
from experiments.claude_g27_01_types import UP, table, norm, iso, load
from experiments.claude_j28_01_orbits import trees

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j28-03-final'


def horn(n):
    return [(1,)] + [(-i, i + 1) for i in range(1, n)] + [(-n,)]


def units(n):
    return [(s * i,) for i in range(1, n + 1) for s in (1, -1)]


def tab(clauses, xs):
    return norm(table(UP([list(c) for c in clauses]), sorted(xs)))


def conflicts(clauses):
    return all(v is None for v in tab(clauses, []))


def vs(clauses):
    return {abs(l) for c in clauses for l in c}


def effect(F):
    R = normalize(F + [[]])
    idx = list(range(len(R)))
    box = R.index(())
    ok, nodes, changed = True, 0, 0
    for t in trees(frozenset(idx)):
        for N in t:
            inside = [R[i] for i in N]
            shared = vs(inside) & vs([R[i] for i in idx if i not in N])
            if box not in N:
                continue  # identical record sets
            rest = [R[i] for i in N if i != box]
            if not rest:
                continue  # the [] leaf itself disappears
            nodes += 1
            same = tab(inside, shared) == tab(rest, shared)
            changed += not same
            if same != conflicts(rest):
                ok = False
            if len(N) == len(R) and not same:
                ok = False
    return dict(records=len(R), trees=len(trees(frozenset(idx))), nodes_with_empty=nodes,
                changed=changed, rule_holds=ok)


def chain(records, order, exposure):
    """Join the records one by one in the given order. Leaves expose their support; non-root joins expose their
    full support ('full', as in the review) or only the variables shared with the rest ('shared'); the root
    exposes nothing."""
    leaves = [([records[i]], vs([records[i]])) for i in order]
    joins = []
    for k in range(2, len(order) + 1):
        cur = [records[i] for i in order[:k]]
        rest = [records[i] for i in order[k:]]
        xs = set() if k == len(order) else (vs(cur) if exposure == 'full' else vs(cur) & vs(rest))
        joins.append((cur, xs))
    return leaves, joins


def types(pieces):
    """Largest number of distinct tables at one arity, up to signed renaming."""
    by_arity = {}
    for cls, xs in pieces:
        xs = sorted(xs)
        t = tab(cls, xs)
        reps = by_arity.setdefault(len(xs), [])
        if not any(iso(t, xs, t2, x2) for t2, x2 in reps):
            reps.append((t, xs))
    return max(len(v) for v in by_arity.values())


def all_conflict(pieces):
    return all(all(v is None for v in tab(c, x)) for c, x in pieces)


def up_order(records):
    """Records in the order in which unit propagation from the empty assignment uses them."""
    val, used = {}, []
    changed = True
    while changed:
        changed = False
        for i, c in enumerate(records):
            if i in used:
                continue
            free = [l for l in c if abs(l) not in val]
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            if len(free) <= 1:
                used.append(i)
                if not free:
                    return used
                val[abs(free[0])] = free[0] > 0
                changed = True
    return None


def chains():
    rows = []
    for name, fam, sizes in (('horn', horn, range(2, 6)), ('units', units, range(2, 5))):
        for n in sizes:
            F = fam(n)
            assert check_rup([list(c) for c in F], [[]])[0]
            R = normalize(F + [[]])
            Rm = [c for c in R if c]
            box = R.index(())
            leaves, joins = chain(R, [box] + [i for i in range(len(R)) if i != box], 'full')
            row = dict(family=name, n=n, completed=dict(max_tables_at_one_arity=types(leaves + joins),
                                                         joins_all_conflict=all_conflict(joins)))
            core = up_order(Rm)
            orders = dict(sorted=list(range(len(Rm))), up_order=core + [i for i in range(len(Rm)) if i not in core])
            for oname, order in orders.items():
                for exposure in ('full', 'shared'):
                    leaves, joins = chain(Rm, order, exposure)
                    row['prefix_%s_%s' % (oname, exposure)] = dict(
                        max_tables_at_one_arity=types(leaves + joins), joins_all_conflict=all_conflict(joins),
                        joins_from_core_on_all_conflict=all_conflict(joins[len(core) - 2:]) if oname == 'up_order' else None)
            row['core'] = len(core)
            rows.append(row)
    return rows


def tracked():
    formula, proof, row = load('random3__164_15')
    R = normalize(formula + proof)
    Rm = [c for c in R if c]
    xs = [30, 42, 84, 164]
    core = up_order(Rm)
    small = [Rm[i] for i in core]
    assert conflicts(small)
    k = 0
    while k < len(small):  # deletion shrinking
        trial = small[:k] + small[k + 1:]
        if conflicts(trial):
            small = trial
        else:
            k += 1
    return dict(id=row['id'], records=len(R), prefix_records=len(Rm),
                root_empty_interface=[conflicts(R), conflicts(Rm)],
                root_g27_interface_equal=tab(R, xs) == tab(Rm, xs),
                up_core=len(core), shrunk_core=len(small),
                shrunk_core_widths=sorted(len(c) for c in small), shrunk_core_vars=len(vs(small)))


def order():
    """Separating the final line restores the review's (x), [] versus [], (x) example but not prefix order."""
    square = [[x, y] for x in (-1, 1) for y in (-2, 2)]
    review = dict(good=check_rup(square, [[1], []])[0], bad=check_rup(square, [[], [1]])[0],
                  prefix_sets_differ=normalize(square + [[1]]) != normalize(square))
    F = square + [[-1, 3, 4], [-1, 3, -4], [-3, -1]]
    a, b = [[1], [3], []], [[3], [1], []]
    inner = dict(first=check_rup(F, a)[0], second=check_rup(F, b)[0],
                 same_prefix_set=normalize(F + a[:-1]) == normalize(F + b[:-1]),
                 prefix_set_conflicts=conflicts(normalize(F + a[:-1])))
    return dict(review_example=review, prefix_order=inner)


def main():
    res = dict(order=order())
    print('order', json.dumps(res['order']), flush=True)
    res['effect'] = dict({'H2': effect(horn(2)), 'H3': effect(horn(3)), 'U2': effect(units(2))})
    print('effect', json.dumps(res['effect']), flush=True)
    res['chains'] = chains()
    for r in res['chains']:
        print('chain', json.dumps(r), flush=True)
    res['tracked'] = tracked()
    print('tracked', json.dumps(res['tracked']), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'final.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    t = res['tracked']
    o = res['order']
    ok = (o['review_example'] == dict(good=True, bad=False, prefix_sets_differ=True)
          and o['prefix_order'] == dict(first=True, second=False, same_prefix_set=True, prefix_set_conflicts=True)
          and all(e['rule_holds'] for e in res['effect'].values())
          and all(r['completed']['joins_all_conflict'] and r['completed']['max_tables_at_one_arity'] <= 2
                  and r['prefix_up_order_full']['joins_from_core_on_all_conflict'] for r in res['chains'])
          and t['root_empty_interface'] == [True, True] and t['root_g27_interface_equal'])
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
