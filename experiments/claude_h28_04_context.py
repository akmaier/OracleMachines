"""H28-04: the G27-01 context theorem for existing RUP prefixes, with names, suffixes and terminal status.

A piece is (F, P): premises F and a prefix P of lemmas, each RUP in order (a valid prefix). It is terminal when
P contains the empty clause. A context is (E, S): premises E over the interface X and fresh variables, and a
suffix S. The observation is check_rup(F + E, P + S), the unchanged verifier.

  small      exhaustive over pieces of at most two clauses of width <= 2 over X = {1, 2} and a hidden 4,
             including the empty clause, with prefixes [] and [empty] when valid; contexts with E of at most two
             clauses of width <= 2 over {1, 2} and a fresh 3, and S from a fixed pool with and without the empty
             clause. Checks: (table, terminal) determines every observation; the table alone determines every
             observation whose suffix contains the empty clause; different tables are separated by the G27-01
             context (units of the first differing entry, and (-l | z), (-l | -z) with z fresh) and suffix [empty].
  cases      the transported-name case (x) / (-x), contradictory units, the empty premise clause, empty premises.
  tracked    the tracked dec16-noon refutation of random3__164_15: the full proof and the same proof without its
             final empty clause have identical tables on the G27-01 interface and differ only under suffix [].

Writes experiments/results/h28-04-context/context.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize
from experiments.claude_g27_01_types import UP, table, norm, relabel, load, context

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/h28-04-context'
X, HIDDEN, FRESH = [1, 2], 4, 3


def obs(F, P, E, S):
    return check_rup(normalize([list(c) for c in F] + [list(c) for c in E]), [list(c) for c in P] + [list(c) for c in S])[0]


def tab(F, P, xs):
    return norm(table(UP([list(c) for c in F] + [list(c) for c in P]), xs))


def valid(F, P):
    up = UP([list(c) for c in F])
    for c in P:
        if up.closure([-l for l in c]) is not None:
            return False
        up.add(list(c))
    return True


def clauses(vs, wmax):
    out = []
    for k in range(1, wmax + 1):
        for sub in itertools.combinations(vs, k):
            for signs in itertools.product((1, -1), repeat=k):
                out.append(tuple(s * v for s, v in zip(signs, sub)))
    return out


SUFFIXES = [(), ((),), ((1,),), ((FRESH,),), ((1,), ()), ((-FRESH,), ())]


def small():
    pool = [()] + clauses(X + [HIDDEN], 2)
    pieces = []
    for r in range(0, 3):
        for F in itertools.combinations(pool, r):
            for P in ((), ((),)):
                if valid(F, P):
                    pieces.append((F, P))
    epool = clauses(X + [FRESH], 2)
    contexts = [(E, S) for r in range(0, 3) for E in itertools.combinations(epool, r) for S in SUFFIXES]
    with_empty = [i for i, (E, S) in enumerate(contexts) if () in S]
    vec, key = [], []
    for F, P in pieces:
        vec.append(tuple(obs(F, P, E, S) for E, S in contexts))
        key.append((json.dumps(tab(F, P, X)), () in P))
    by_key, by_tab = {}, {}
    for v, k in zip(vec, key):
        by_key.setdefault(k, set()).add(v)
        by_tab.setdefault(k[0], set()).add(tuple(v[i] for i in with_empty))
    tabs = sorted(by_tab)
    pool_unsep = sum(by_tab[a] == by_tab[b] for a, b in itertools.combinations(tabs, 2))
    # the G27-01 construction: units of the first differing entry, plus (-l | z), (-l | -z) with z fresh
    rep = {}
    for (F, P), k in zip(pieces, key):
        rep.setdefault(k[0], (F, P))
    sep = True
    for a, b in itertools.combinations(tabs, 2):
        (Fa, Pa), (Fb, Pb) = rep[a], rep[b]
        ta, tb = json.loads(a), json.loads(b)
        ta = [None if v is None else tuple(v) for v in ta]
        tb = [None if v is None else tuple(v) for v in tb]
        ctx = context(X, ta, tb, FRESH)
        first, second = (Fa, Pa), (Fb, Pb)
        if ctx is None:
            ctx = context(X, tb, ta, FRESH)
            first, second = second, first
        if ctx is None:
            sep = False
            continue
        E = [tuple(c) for c in ctx['premises']]
        if not (obs(*first, E, [()]) and not obs(*second, E, [()])):
            sep = False
    mixed = [t for t in tabs if (t, True) in by_key and (t, False) in by_key]
    empty_suffix = [i for i, (E, S) in enumerate(contexts) if S == ()]
    sep_by_empty = all(
        next(iter(by_key[(t, True)])) [i] != next(iter(by_key[(t, False)]))[i] for t in mixed for i in empty_suffix[:1])
    return dict(pieces=len(pieces), terminal_pieces=sum(k[1] for k in key), contexts=len(contexts),
                contexts_with_empty=len(with_empty), tables=len(tabs),
                key_determines_observation=all(len(s) == 1 for s in by_key.values()),
                table_determines_observation_with_empty=all(len(s) == 1 for s in by_tab.values()),
                different_tables_separated_with_empty=sep, table_pairs_not_separated_by_pool=pool_unsep,
                tables_with_both_terminal_statuses=len(mixed), separated_by_empty_suffix=sep_by_empty)


def cases():
    out = {}
    # names: (x) and (-x) are related by the flip of 1
    sigma = {1: -1, -1: 1}
    ta, tb = tab([(1,)], [], [1]), tab([(-1,)], [], [1])
    out['names'] = dict(tables=[ta, tb], equal_as_labelled=ta == tb,
                        equal_after_transport=relabel(ta, [1], sigma)[0] == tb,
                        fixed_context=[obs([(1,)], [], [(-1,)], [()]), obs([(-1,)], [], [(-1,)], [()])],
                        transported_context=[obs([(1,)], [], [(-1,)], [()]), obs([(-1,)], [], [(1,)], [()])])
    # contradictory units: same table, different terminal status
    F = [(1,), (-1,)]
    out['opposite_units'] = dict(tables_equal=tab(F, [], [1]) == tab(F, [()], [1]),
                                 suffix_empty=[obs(F, [], [], []), obs(F, [()], [], [])],
                                 suffix_unit=[obs(F, [], [], [(1,)]), obs(F, [()], [], [(1,)])],
                                 suffix_with_empty=[obs(F, [], [], [()]), obs(F, [()], [], [()])])
    # the empty clause as a premise: conflicting table, yet not terminal
    F = [()]
    out['empty_premise'] = dict(table=tab(F, [], []), suffix_empty=[obs(F, [], [], []), obs(F, [()], [], [])],
                                suffix_with_empty=[obs(F, [], [], [()]), obs(F, [()], [], [()])])
    # empty premises: no conflict; a context with opposite units over X accepts every piece
    out['empty_premises'] = dict(table=tab([], [], [1]), plain=obs([], [], [], [()]),
                                 opposite_unit_context=[obs([], [], [(1,), (-1,)], [()]),
                                                        obs([(1,)], [], [(1,), (-1,)], [()])])
    return out


def tracked():
    formula, proof, row = load('random3__164_15')
    xs = [30, 42, 84, 164]  # the G27-01 interface
    full, cut = proof, proof[:-1]
    t_full = norm(table(UP(list(formula) + [list(c) for c in full]), xs))
    t_cut = norm(table(UP(list(formula) + [list(c) for c in cut]), xs))
    return dict(id=row['id'], proof_sha256=row['proof_sha256'], lemmas=len(proof), interface=xs,
                tables_equal=t_full == t_cut, all_conflict=all(v is None for v in t_full),
                suffix_empty=[check_rup(formula, full)[0], check_rup(formula, cut)[0]],
                suffix_with_empty=[check_rup(formula, full + [[]])[0], check_rup(formula, cut + [[]])[0]])


def main():
    res = dict(cases=cases(), small=small())
    print('cases', json.dumps(res['cases']), flush=True)
    print('small', json.dumps(res['small']), flush=True)
    res['tracked'] = tracked()
    print('tracked', json.dumps(res['tracked']), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'context.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    c, s, t = res['cases'], res['small'], res['tracked']
    ok = (not c['names']['equal_as_labelled'] and c['names']['equal_after_transport']
          and c['names']['fixed_context'] == [True, False] and c['names']['transported_context'] == [True, True]
          and c['opposite_units']['tables_equal'] and c['opposite_units']['suffix_empty'] == [False, True]
          and c['opposite_units']['suffix_with_empty'] == [True, True]
          and c['empty_premise']['suffix_empty'] == [False, True] and c['empty_premise']['suffix_with_empty'] == [True, True]
          and s['key_determines_observation'] and s['table_determines_observation_with_empty']
          and s['different_tables_separated_with_empty'] and s['separated_by_empty_suffix']
          and t['tables_equal'] and t['suffix_empty'] == [True, False] and t['suffix_with_empty'] == [True, True])
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
