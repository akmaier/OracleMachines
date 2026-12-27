"""G27-04: where the G27-01 interface types stop being exhaustive, disjoint or compositional.

Each restriction of the positive result gets a smallest checked failing case:
  shared     gluing two pieces that share an internal variable: equal part types, different glued types;
  deletion   contexts that may delete clauses: equal tables before, different tables after one deletion;
  fresh_2    interface width 2: different tables, yet no context over the interface alone separates them
             (exhaustive over all 2^8 premise sets over the interface);
  fresh_3    interface width 3: equal conflict entries, yet a context over the interface alone separates
             them (search over premise sets of up to three clauses);
  width      the composite on a growing interface: m+1 types up to renaming (from G27-02);
  semantic   same projected relation, different UP type (from G27-02, depth 2);
  glue       three pieces, each propagation complete on its two variables, glued in an odd cycle:
             semantically UNSAT, but the fixed point of their tables has no conflict until a lemma is added.
Contexts that separate are run through the unchanged verifier.verify_certificate.check_rup.

Construction only; nothing archived is read. Writes experiments/results/g27-04-restrictions/cases.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize
from experiments.claude_g27_01_types import UP, table, norm

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/g27-04-restrictions'


def tab(D, xs):
    return norm(table(UP([list(c) for c in D]), xs))


def clauses(vs, wmin=1):
    out = []
    for k in range(wmin, len(vs) + 1):
        for sub in itertools.combinations(vs, k):
            for signs in itertools.product((1, -1), repeat=k):
                out.append(tuple(s * v for s, v in zip(signs, sub)))
    return out


def accepts(premises, lemmas):
    return check_rup(normalize([list(c) for c in premises]), [list(c) for c in lemmas])[0]


def shared():
    # X1 = {1}, X2 = {2}; hidden 3 is shared in the first gluing, renamed apart (4) in the second.
    d1, d2, d2r = [(1, 3)], [(-3, 2)], [(-4, 2)]
    parts = dict(d1=tab(d1, [1]), d2=tab(d2, [2]), d2_renamed=tab(d2r, [2]))
    glued, glued_r = tab(d1 + d2, [1, 2]), tab(d1 + d2r, [1, 2])
    ctx = [(-1,), (-2,)]
    return dict(pieces=dict(d1=d1, d2=d2, d2_renamed=d2r), part_types_equal=parts['d2'] == parts['d2_renamed'],
                glued_types_equal=glued == glued_r, glued=glued, glued_renamed=glued_r,
                context=dict(premises=ctx, lemmas=[[]]),
                accepted=[accepts(d1 + d2 + ctx, [()]), accepts(d1 + d2r + ctx, [()])])


def deletion():
    d, e = [(1,), (1, 2)], [(1,)]
    xs = [1, 2]
    before = (tab(d, xs) == tab(e, xs))
    after = (tab([(1, 2)], xs) == tab([], xs))
    return dict(pieces=dict(d=d, e=e), tables_equal_before=before, deleted=(1,),
                tables_equal_after_deleting=after,
                note='check_rup has no deletion; the tables after deletion are of the remaining clause sets')


def observe(D, xs, max_e=None):
    cx = clauses(xs)
    sizes = range(len(cx) + 1) if max_e is None else range(max_e + 1)
    out = []
    for r in sizes:
        for E in itertools.combinations(cx, r):
            out.append((E, UP([list(c) for c in D] + [list(c) for c in E]).closure([]) is None))
    return out


def fresh_2():
    xs = [1, 2]
    a, b = [(1, 2), (1, -2)], [(1, 3), (1, -3)]
    ta, tb = tab(a, xs), tab(b, xs)
    oa, ob = observe(a, xs), observe(b, xs)
    same = all(x[1] == y[1] for x, y in zip(oa, ob))
    z = 4
    ctx = [(-2,), (-1, z), (-1, -z)]
    return dict(pieces=dict(a=a, b=b), interface=xs, tables_equal=ta == tb, table_a=ta, table_b=tb,
                interface_contexts=len(oa), interface_contexts_separating=sum(x[1] != y[1] for x, y in zip(oa, ob)),
                fresh_context=dict(premises=ctx, lemmas=[[]], fresh=z),
                fresh_accepted=[accepts(a + ctx, [()]), accepts(b + ctx, [()])], all_interface_contexts_agree=same)


def fresh_3():
    xs = [1, 2, 3]
    pool = clauses([1, 2, 3, 4], 2)
    by_conf, found = {}, None
    for size in (1, 2):
        for D in itertools.combinations(pool, size):
            t = tab(D, xs)
            conf = tuple(v is None for v in t)
            o = observe(D, xs, 3)
            if conf in by_conf:
                D0, o0 = by_conf[conf]
                diff = next((x[0] for x, y in zip(o0, o) if x[1] != y[1]), None)
                if diff is not None:
                    found = (D0, D, diff)
                    break
            else:
                by_conf[conf] = (D, o)
        if found:
            break
    D0, D, E = found
    return dict(pieces=dict(first=D0, second=D), interface=xs,
                conflict_entries_equal=[v is None for v in tab(D0, xs)] == [v is None for v in tab(D, xs)],
                tables_equal=tab(D0, xs) == tab(D, xs), interface_context=dict(premises=E, lemmas=[[]]),
                accepted=[accepts(list(D0) + list(E), [()]), accepts(list(D) + list(E), [()])])


def glue():
    pieces = [[(1, 2), (-1, -2)], [(2, 3), (-2, -3)], [(3, 1), (-3, -1)]]
    complete = []
    for d in pieces:
        xs = sorted({abs(l) for c in d for l in c})
        sem = []
        for a in itertools.product((-1, 0, 1), repeat=2):
            ext = [m for m in itertools.product((False, True), repeat=2)
                   if all(any((m[xs.index(abs(l))]) == (l > 0) for l in c) for c in d)
                   and all(s == 0 or m[i] == (s > 0) for i, s in enumerate(a))]
            sem.append(None if not ext else tuple(sorted(
                (x if ext[0][i] else -x) for i, x in enumerate(xs) if a[i] == 0 and all(e[i] == ext[0][i] for e in ext))))
        complete.append(tab(d, xs) == sem)
    allc = [c for d in pieces for c in d]
    sat = any(all(any(m[abs(l) - 1] == (l > 0) for l in c) for c in allc)
              for m in itertools.product((False, True), repeat=3))
    return dict(pieces=pieces, each_propagation_complete=complete, glued_satisfiable=sat,
                glued_up_conflict_at_empty=UP([list(c) for c in allc]).closure([]) is None,
                empty_clause_alone_accepted=accepts(allc, [()]),
                with_one_lemma=dict(lemmas=[[1], []], accepted=accepts(allc, [(1,), ()])))


def main():
    res = dict(shared=shared(), deletion=deletion(), fresh_2=fresh_2(), fresh_3=fresh_3(), glue=glue(),
               width=dict(source='experiments/results/g27-02-counts/counts.json', renamed_types='m+1', interface_width='6+3m'),
               semantic=dict(source='experiments/results/g27-02-counts/counts.json', depth=2,
                             up_conflict_entries=368, semantic_conflict_entries=443))
    for k, v in res.items():
        print(k, json.dumps(v)[:400], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'cases.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    ok = (res['shared']['part_types_equal'] and not res['shared']['glued_types_equal']
          and res['shared']['accepted'] == [True, False]
          and res['deletion']['tables_equal_before'] and not res['deletion']['tables_equal_after_deleting']
          and not res['fresh_2']['tables_equal'] and res['fresh_2']['all_interface_contexts_agree']
          and res['fresh_2']['fresh_accepted'] == [True, False]
          and res['fresh_3']['conflict_entries_equal'] and sorted(res['fresh_3']['accepted']) == [False, True]
          and all(res['glue']['each_propagation_complete']) and not res['glue']['glued_satisfiable']
          and not res['glue']['glued_up_conflict_at_empty'] and not res['glue']['empty_clause_alone_accepted']
          and res['glue']['with_one_lemma']['accepted'])
    print('all cases as stated' if ok else 'a case differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
