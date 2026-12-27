"""E27-04: how far the first-entry counts depend on list order, without changing a record.
D27-04's loader and classifier (load, classify, counts, locate) are imported unchanged. For each of the 215 timed
originals, every entry of its qualifying list and its strongest list is located among the 480 positions and given
a class: the selected call, another call on the digest, or not a call row. Under any reordering of a list, its first
entry can be of exactly the classes present in the list, and the lists of different originals reorder independently.
So for each first-entry count, by verdict:
  minimum = originals whose list has only entries of the counted class (forced),
  maximum = originals whose list has at least one entry of the counted class,
and every value between them is attained (each original changes the count by at most one). The membership counts
(is the selected call in the list; the class set of the strongest list) do not depend on order.
Explicit orders: for each count and endpoint, one reordering of the saved lists (a permutation of indices per
original, only where it moves an entry) is built and fed to D27-04's classifier; the resulting count must equal the
endpoint and the membership counts must be unchanged.
Controls distinguish a reordering from a lost member by comparing each list with the saved one as a multiset: same
multiset -> reorder; a strict sub-multiset -> lost member; anything else -> other change. The first-entry and
membership counts are reported beside each verdict, to show which changes the counts alone can and cannot reveal.
Outputs: experiments/results/e27-04-orders/{lists.csv, ranges.json, orders.json, controls.json}
Run from the repository root:  python3 -B -m experiments.claude_e27_04_orders      (about 2 s)
Exit 0 when every endpoint is attained by its explicit order with membership unchanged and every control is
classified as expected; else 1; 2 if an input is missing.
Written by Opus (Claude Opus 5.5) for todo.md task E27-04.
"""
from collections import Counter
import copy
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

MODULES = {'experiments/claude_d27_04_lists.py': '8766d789d35dea7069f036e8b92010d454d557f794b7596084bd160bc701e3cf'}
R = Path('experiments/results')
OUT = R / 'e27-04-orders'
SEL, OTHER, NONE = 'selected call', 'another call on the digest', 'not a call row'
# first-entry count: (list field, D27-04 counts key, the class counted, counted when the first entry IS / IS NOT it)
COUNTS = {
    'first_qualifying_elsewhere': ('qualifying_records', SEL, 'not'),
    'strongest_another_call': ('strongest_records', OTHER, 'is'),
    'strongest_not_a_call_row': ('strongest_records', NONE, 'is'),
}


def classes(a, field, pos, j, d4):
    sel = j[a['source']]['timing_call']
    return [SEL if p == sel else OTHER if p else NONE for p in (d4.locate(x, pos) for x in a[field])]


def counted(cls, target, mode):
    return (cls == target) if mode == 'is' else (cls != target)


def split(ids, verdict):
    c = Counter(verdict[i] for i in ids)
    return dict(total=len(ids), SAT=c['SAT'], UNSAT=c['UNSAT'], ids=sorted(ids))


def reorder(lst, cl, want):
    """Indices of lst with the first entry of a class satisfying want moved to the front, else the order unchanged."""
    k = next((i for i, c in enumerate(cl) if want(c)), None)
    if k is None or k == 0:
        return list(range(len(lst)))
    return [k] + [i for i in range(len(lst)) if i != k]


def group(rows, key):
    out = {}
    for r in rows:
        out.setdefault(json.dumps(sorted(json.loads(r[key]))), []).append(r['id'])
    return out


def multiset_change(before, after):
    cb, ca = Counter(before), Counter(after)
    if cb == ca:
        return 'reorder' if before != after else 'unchanged'
    if not (ca - cb) and sum(ca.values()) < sum(cb.values()):
        return 'lost member'
    return 'other change'


def main():
    from experiments import claude_d27_04_lists as d4
    bad = [p for p, h in MODULES.items() if sha256(Path(p).read_bytes()).hexdigest() != h]
    assert not bad, bad
    miss = [f for f in d4.INPUTS if not (R / f).is_file()]
    if miss:
        print('missing input:', ', '.join(miss))
        return 2
    u, pos, j = d4.load()
    base_rows, problems = d4.classify(u, pos, j)
    assert not problems and len(base_rows) == 215
    base = d4.counts(base_rows)
    timed = [a for a in u if a['timed']]
    verdict = {a['id']: a['verdict'] for a in timed}
    lists, ranges, orders = [], {}, {}
    for a in timed:
        q, s = classes(a, 'qualifying_records', pos, j, d4), classes(a, 'strongest_records', pos, j, d4)
        lists.append(dict(id=a['id'], verdict=a['verdict'], qualifying_length=len(q),
                          qualifying_classes=json.dumps(dict(sorted(Counter(q).items()))), qualifying_first=q[0],
                          strongest_length=len(s), strongest_classes=json.dumps(dict(sorted(Counter(s).items()))),
                          strongest_first=s[0], selected_in_qualifying=SEL in q, selected_in_strongest=SEL in s,
                          qualifying_order_dependent=len(set(q)) > 1, strongest_order_dependent=len(set(s)) > 1))
    ok = True
    for name, (field, target, mode) in COUNTS.items():
        cl = {a['id']: classes(a, field, pos, j, d4) for a in timed}
        forced = [i for i, c in cl.items() if all(counted(x, target, mode) for x in c)]
        possible = [i for i, c in cl.items() if any(counted(x, target, mode) for x in c)]
        saved = base['by_first_entry'][name]
        ranges[name] = dict(list=field, counted=f'first entry {"is" if mode == "is" else "is not"} {target}',
                            saved_order={k: saved[k] for k in ('total', 'SAT', 'UNSAT')},
                            minimum=split(forced, verdict), maximum=split(possible, verdict),
                            order_dependent=split(sorted(set(possible) - set(forced)), verdict),
                            every_value_between='each original changes the count by at most one, independently')
        # explicit orders attaining the endpoints, checked with D27-04's classifier
        for end, want in (('minimum', lambda c: not counted(c, target, mode)), ('maximum',
                                                                              lambda c: counted(c, target, mode))):
            uu = copy.deepcopy(u)
            perms = {}
            for a in uu:
                if not a['timed']:
                    continue
                c = cl[a['id']]
                p = reorder(a[field], c, want)
                if p != list(range(len(p))):
                    perms[a['id']] = p
                    a[field] = [a[field][i] for i in p]
            rows, pr = d4.classify(uu, pos, j)
            got = d4.counts(rows)
            attained = {k: got['by_first_entry'][name][k] for k in ('total', 'SAT', 'UNSAT')}
            expect = {k: ranges[name][end][k] for k in ('total', 'SAT', 'UNSAT')}
            member_same = got['by_membership'] == base['by_membership']
            multisets = all(multiset_change(next(x for x in u if x['id'] == i)[field],
                                            next(x for x in uu if x['id'] == i)[field]) == 'reorder' for i in perms)
            good = attained == expect and member_same and multisets and not pr
            ok &= good
            orders[f'{name} {end}'] = dict(
                count=name, endpoint=end, attained=attained, expected=expect, membership_unchanged=member_same,
                every_change_a_reorder=multisets, ok=good, originals_reordered=len(perms),
                permutations={i: dict(indices=p, reordered_list_sha256=sha256(json.dumps(
                    [next(x for x in u if x['id'] == i)[field][k] for k in p]).encode()).hexdigest()[:16])
                    for i, p in sorted(perms.items())})
            print(f"{name} {end}: attained {attained['total']} ({attained['SAT']} / {attained['UNSAT']}), "
                  f"expected {expect['total']} | {len(perms)} lists reordered | membership unchanged {member_same}"
                  f" | {'ok' if good else 'BAD'}")
    # controls: reorder versus lost member
    by = {a['id']: a for a in u}
    ctl = []

    def control(label, oid, field, fn, expect):
        uu = copy.deepcopy(u)
        a = next(x for x in uu if x['id'] == oid)
        before = list(a[field])
        a[field] = fn(a[field], classes(by[oid], field, pos, j, d4))
        rows, _ = d4.classify(uu, pos, j)
        got = d4.counts(rows)
        chg = sorted(f'{m}.{k}' for m in got for k in got[m] if got[m][k]['ids'] != base[m][k]['ids'])
        kind = multiset_change(before, a[field])
        ctl.append(dict(control=label, original=oid, list=field, length=[len(before), len(a[field])],
                        classified_as=kind, expected=expect, as_expected=kind == expect, counts_changed=chg))
        print(f"control {label}: {kind} (expected {expect}) | counts changed: {chg or 'none'}")
        return kind == expect

    q_dep = next(r['id'] for r in lists if r['qualifying_order_dependent'] and r['qualifying_first'] == SEL)
    s_dep = next(r['id'] for r in lists if r['strongest_order_dependent'] and r['strongest_first'] == SEL
                 and OTHER in json.loads(r['strongest_classes']))
    s_two_other = next((r['id'] for r in lists if json.loads(r['strongest_classes']).get(NONE, 0) > 1), None)
    ok &= control(f'qualifying reordered ({q_dep}: another record first)', q_dep, 'qualifying_records',
                  lambda L, c: [L[i] for i in reorder(L, c, lambda x: x != SEL)], 'reorder')
    ok &= control(f'qualifying member lost ({q_dep}: the selected call removed)', q_dep, 'qualifying_records',
                  lambda L, c: [x for x, k in zip(L, c) if k != SEL], 'lost member')
    ok &= control(f'qualifying member lost without a count change ({q_dep}: the last entry removed)', q_dep,
                  'qualifying_records', lambda L, c: L[:-1], 'lost member')
    ok &= control(f'strongest reordered ({s_dep}: a record of another call first)', s_dep, 'strongest_records',
                  lambda L, c: [L[i] for i in reorder(L, c, lambda x: x == OTHER)], 'reorder')
    ok &= control(f'strongest member lost ({s_dep}: the selected call removed)', s_dep, 'strongest_records',
                  lambda L, c: [x for x, k in zip(L, c) if k != SEL], 'lost member')
    ok &= control(f'strongest reordered and a member lost ({s_dep})', s_dep, 'strongest_records',
                  lambda L, c: [L[i] for i in reorder(L, c, lambda x: x == OTHER)][:-1], 'lost member')
    if s_two_other:
        ok &= control(f'strongest reordered within one class ({s_two_other}: two not-a-call-row entries swapped)',
                      s_two_other, 'strongest_records',
                      lambda L, c: (lambda ix: [L[ix[1]] if i == ix[0] else L[ix[0]] if i == ix[1] else x
                                                for i, x in enumerate(L)])([i for i, k in enumerate(c) if k == NONE]),
                      'reorder')
    ok &= control('member duplicated (02582: first strongest entry repeated)', '02582', 'strongest_records',
                  lambda L, c: L + L[:1], 'other change')
    OUT.mkdir(parents=True, exist_ok=True)
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=list(lists[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(lists)
    (OUT / 'lists.csv').write_text(b.getvalue())
    inv = {k: {f: v[f] for f in ('total', 'SAT', 'UNSAT', 'ids')} for k, v in base['by_membership'].items()}
    dep = {f: split([r['id'] for r in lists if r[f'{f}_order_dependent']], verdict) for f in ('qualifying', 'strongest')}
    for v in dep.values():
        v.pop('ids')
    (OUT / 'ranges.json').write_text(json.dumps(dict(
        task='E27-04', timed=len(lists), modules=MODULES, ranges=ranges, membership_counts_invariant=inv,
        lists_order_dependent=dep,
        # the first entry of one list falls in one class only, so counts over the same list trade off
        class_sets={f: {' + '.join(sorted(json.loads(k))): dict(total=len(v), SAT=sum(verdict[i] == 'SAT' for i in v),
                                                                UNSAT=sum(verdict[i] == 'UNSAT' for i in v))
                        for k, v in sorted(group(lists, f'{f}_classes').items())} for f in ('qualifying', 'strongest')},
        list_lengths={f: dict(sorted(Counter(r[f'{f}_length'] for r in lists).items())) for f in
                      ('qualifying', 'strongest')}), indent=1, sort_keys=True) + '\n')
    (OUT / 'orders.json').write_text(json.dumps(dict(task='E27-04', orders=orders), indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='E27-04', controls=ctl), indent=1, sort_keys=True) + '\n')
    for name, r in ranges.items():
        print(f"{name}: saved order {r['saved_order']['total']} | range {r['minimum']['total']} "
              f"({r['minimum']['SAT']} / {r['minimum']['UNSAT']}) to {r['maximum']['total']} "
              f"({r['maximum']['SAT']} / {r['maximum']['UNSAT']}) | membership "
              f"{inv[name]['total']} ({inv[name]['SAT']} / {inv[name]['UNSAT']})")
    print('order-dependent lists:', {k: v['total'] for k, v in dep.items()})
    print('exit', 0 if ok else 1)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
