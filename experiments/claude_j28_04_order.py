"""J28-04: ordered proof identity versus equality of unordered clause records.

The family G_m (m >= 2; at m = 1 a symmetry swaps x_1 with y1 and y2 with -y2) has variables x_1..x_m, a_1..a_m, y1, y2, b1, b2, c and the premises
  (x_i | a_i), (x_i | -a_i)            for each i,
  (y1 | b1), (y1 | -b1), (-y1 | y2 | b2), (-y1 | y2 | -b2),
  (-x_1 | ... | -x_m | -y2 | c), (-x_1 | ... | -x_m | -y2 | -c).
Each lemma line is needed: (y2) is RUP only after (y1), and the empty clause only after every (x_i) and (y2).
Its lemma records are (x_1), ..., (x_m), (y1), (y2) and the empty clause. Every ordering of these m + 3 records is
a sequence with one and the same normalized record set.

  counts     for m = 2..4: the signed automorphism group of G_m by backtracking; every ordering checked with the
             unchanged check_rup; orbits of accepted and of all orderings under simultaneous renaming.
  observer   contexts E from the pool of sets of positive units on x_1..x_m, y1, y2, plus opposite units on a fresh
             variable; Obs(s, E) = check_rup(G_m + E, s). Observational classes of orderings, named and up to
             symmetry, compared with the predicted state (missing x lemmas, status of y2).
  keys       m = 2..4: the observation key of an ordering under arbitrary contexts (see key()), counted named and up to
             the symmetric group on the x_i, against 2^(m+1) + 2*3^m and (m+1)(m+4).
  general    a richer pool: all sets of units on x_i, y1, y2 and binaries (-x_i | y1), (-y1 | x_i); for m = 2 also
             (b1), (b2), (-y2). The key determines every observation; for m = 2 the pool separates all keys.
  prefixes   valid orders of the same prefix set (the lines before the empty clause, each RUP in order) give the
             same observation under every pool context, with suffix [] and [empty] (H28-04 Theorem 1).

Writes experiments/results/j28-04-order/order.json.
"""
import itertools
import json
import sys
from math import comb, factorial
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j28-04-order'


def family(m):
    x = list(range(1, m + 1))
    a = [m + i for i in x]
    y1, y2, b1, b2, c = 2 * m + 1, 2 * m + 2, 2 * m + 3, 2 * m + 4, 2 * m + 5
    F = []
    for xi, ai in zip(x, a):
        F += [(xi, ai), (xi, -ai)]
    F += [(y1, b1), (y1, -b1), (-y1, y2, b2), (-y1, y2, -b2),
          tuple([-v for v in x] + [-y2, c]), tuple([-v for v in x] + [-y2, -c])]
    F = [tuple(sorted(c, key=abs)) for c in F]
    lemmas = [(v,) for v in x] + [(y1,), (y2,), ()]
    order = [v for xi, ai in zip(x, a) for v in (xi, ai)] + [y1, b1, y2, b2, c]
    return F, lemmas, order, dict(x=x, y1=y1, y2=y2)


def canon(c):
    return tuple(sorted(c, key=lambda l: (abs(l), l)))


def automorphisms(F, order):
    target = {frozenset(c) for c in F}
    nv = len(order)
    complete_at = {}
    pos = {v: i for i, v in enumerate(order)}
    for c in F:
        complete_at.setdefault(max(pos[abs(l)] for l in c), []).append(c)
    out = []

    def go(i, g, used):
        if i == nv:
            out.append(dict(g))
            return
        v = order[i]
        for w in order:
            if w in used:
                continue
            for s in (1, -1):
                g[v], g[-v] = s * w, -s * w
                if all(frozenset(g[l] for l in c) in target for c in complete_at.get(i, [])):
                    used.add(w)
                    go(i + 1, g, used)
                    used.discard(w)
                del g[v], g[-v]

    go(0, {}, set())
    return out


def act(g, seq):
    return tuple(canon(tuple(g[l] for l in c)) for c in seq)


def counts_and_observer(m):
    F, lemmas, order, names = family(m)
    G = automorphisms(F, order)
    seqs = list(itertools.permutations(lemmas))
    accepted = {s: check_rup([list(c) for c in F], [list(c) for c in s])[0] for s in seqs}
    orbit_of = {}
    for s in seqs:
        if s not in orbit_of:
            orb = frozenset(act(g, s) for g in G)
            for t in orb:
                orbit_of[t] = orb
    orbits = set(orbit_of.values())
    acc_orbits = [o for o in orbits if accepted[next(iter(o))]]
    # observer
    units = [(v,) for v in names['x']] + [(names['y1'],), (names['y2'],)]
    fresh = 2 * m + 6
    pool = [list(E) for r in range(len(units) + 1) for E in itertools.combinations(units, r)] + [[(fresh,), (-fresh,)]]
    vec = {s: tuple(check_rup([list(c) for c in F + E], [list(c) for c in s])[0] for E in pool) for s in seqs}
    named_classes = len(set(vec.values()))
    sym_classes = len({frozenset(vec[t] for t in o) for o in orbits})
    # predicted state: which x lemmas come after the empty clause, and the status of y2
    def state(s):
        k = s.index(())
        before = set(s[:k])
        missing_x = frozenset(c for c in s[k + 1:] if c and abs(c[0]) in names['x'])
        y1, y2 = (names['y1'],), (names['y2'],)
        if y2 not in before:
            status = 'missing'
        elif y1 in before and s.index(y1) < s.index(y2):
            status = 'supported'
        else:
            status = 'unsupported'
        return missing_x, status
    by_state = {}
    for s in seqs:
        by_state.setdefault(state(s), set()).add(vec[s])
    state_determines = all(len(v) == 1 for v in by_state.values())
    states_separated = len(by_state) == named_classes
    all_rescued = all(v[-1] for v in vec.values())
    # prefixes: valid orders of the same prefix set give the same observation under every pool context
    prefix_sets = {}
    for s in seqs:
        pre = s[:s.index(())]
        e, ok = [list(c) for c in F], True
        for c in pre:
            if not rup(e, c):
                ok = False
                break
            e.append(list(c))
        if ok:
            prefix_sets.setdefault(frozenset(pre), set()).add(pre)
    prefix_equal = True
    for orders in prefix_sets.values():
        obs = {tuple(check_rup([list(c) for c in F + E], [list(c) for c in p] + S)[0] for E in pool for S in ([], [[]]))
               for p in orders}
        prefix_equal &= len(obs) == 1
    return dict(m=m, automorphisms=len(G), predicted_automorphisms=factorial(m) * 2 ** (m + 3),
                orderings=len(seqs), accepted=sum(accepted.values()),
                accepted_orbits=len(acc_orbits), predicted_accepted_orbits=comb(m + 2, 2),
                orbits=len(orbits), predicted_orbits=(m + 3) * (m + 2) * (m + 1),
                unordered_classes=len({tuple(normalize([list(c) for c in s])) for s in seqs}),
                observational_classes_named=named_classes, predicted_named=3 * 2 ** m,
                observational_classes_up_to_symmetry=sym_classes, predicted_up_to_symmetry=3 * (m + 1),
                state_determines_observation=state_determines, pool_separates_states=states_separated,
                fresh_contradiction_accepts_every_ordering=all_rescued,
                valid_prefix_sets=len(prefix_sets), valid_prefix_orders=sum(len(v) for v in prefix_sets.values()),
                valid_prefix_orders_observed_equally=prefix_equal)


def rup(e, c):
    return not check_rup(e, [list(c)])[1].startswith('lemma not RUP')


def key(s, names):
    """Observation key under arbitrary contexts: the lines before the empty clause and, when y2 is among them
    without y1 before it, the lines before y2. Once every x_i and y2 precede the empty clause, y1 no longer matters."""
    y1, y2 = (names['y1'],), (names['y2'],)
    P = frozenset(s[:s.index(())])
    if y2 not in P:
        return P, None
    Q = frozenset(s[:s.index(y2)])
    if y1 in Q:
        return P, 'supported'
    if P >= {(v,) for v in names['x']} | {y2}:
        P = P - {y1}
    return P, Q


def keys(m):
    """Named and symmetric key counts against 2^(m+1) + 2*3^m and (m+1)(m+4)."""
    F, lemmas, order, names = family(m)
    ks = {key(s, names) for s in itertools.permutations(lemmas)}
    xs = names['x']
    def canon_key(k):
        best = None
        for perm in itertools.permutations(xs):
            g = dict(zip(xs, perm))
            mp = lambda S: tuple(sorted(((g.get(c[0], c[0]),) for c in S)))
            img = (mp(k[0]), k[1] if k[1] in (None, 'supported') else mp(k[1]))
            best = img if best is None or str(img) < str(best) else best
        return str(best)
    return dict(m=m, keys=len(ks), predicted_keys=2 ** (m + 1) + 2 * 3 ** m,
                keys_up_to_symmetry=len({canon_key(k) for k in ks}), predicted_up_to_symmetry=(m + 1) * (m + 4))


def general(m, wide):
    """A richer observer: any set of the atoms below. 'wide' adds (b1), (b2), (-y2)."""
    F, lemmas, order, names = family(m)
    y1, y2 = (names['y1'],), (names['y2'],)
    atoms = [(v,) for v in names['x']] + [y1, y2] + [(-v, y1[0]) for v in names['x']] + [(-y1[0], v) for v in names['x']]
    if wide:
        atoms += [(2 * m + 3,), (2 * m + 4,), (-y2[0],)]
    pool = [list(E) for r in range(len(atoms) + 1) for E in itertools.combinations(atoms, r)]
    seqs = list(itertools.permutations(lemmas))
    vec = {s: tuple(check_rup([list(c) for c in F + E], [list(c) for c in s])[0] for E in pool) for s in seqs}
    by_key = {}
    for s in seqs:
        by_key.setdefault(key(s, names), set()).add(vec[s])
    # two orderings with the same unit-pool state, separated by one binary context
    x1 = (names['x'][0],)
    s1 = (x1, y2) + tuple((v,) for v in names['x'][1:]) + (y1, ())
    s2 = (y2, x1) + tuple((v,) for v in names['x'][1:]) + (y1, ())
    E = [[-x1[0], y1[0]]]
    witness = [check_rup([list(c) for c in F] + E, [list(c) for c in t])[0] for t in (s1, s2)]
    return dict(m=m, wide=wide, contexts=len(pool), keys=len(by_key), classes=len(set(vec.values())),
                key_determines_observation=all(len(v) == 1 for v in by_key.values()),
                witness_same_unit_state=[list(map(list, s1)), list(map(list, s2))], witness_context=E,
                witness_observations=witness)


def main():
    rows = []
    for m in range(2, 5):
        r = counts_and_observer(m)
        print(json.dumps(r), flush=True)
        rows.append(r)
    kc = [keys(m) for m in range(2, 5)]
    print(json.dumps(kc), flush=True)
    gen = []
    for m, wide in ((2, True), (3, False)):
        r = general(m, wide)
        print(json.dumps(r), flush=True)
        gen.append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'order.json').write_text(json.dumps(dict(rows=rows, keys=kc, general=gen), indent=1, sort_keys=True) + '\n')
    ok = all(r['automorphisms'] == r['predicted_automorphisms'] and r['accepted_orbits'] == r['predicted_accepted_orbits']
             and r['orbits'] == r['predicted_orbits'] and r['unordered_classes'] == 1
             and r['observational_classes_named'] == r['predicted_named']
             and r['observational_classes_up_to_symmetry'] == r['predicted_up_to_symmetry']
             and r['state_determines_observation'] and r['pool_separates_states']
             and r['fresh_contradiction_accepts_every_ordering'] and r['valid_prefix_orders_observed_equally']
             for r in rows) and all(
        g['key_determines_observation'] and g['witness_observations'] == [True, False] for g in gen) and all(
        k['keys'] == k['predicted_keys'] and k['keys_up_to_symmetry'] == k['predicted_up_to_symmetry'] for k in kc) and (
        gen[0]['classes'] == gen[0]['keys'])
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
