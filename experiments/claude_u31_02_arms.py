"""U31-02: can any alignment defeat the four-arm proof? (December 31 noon review, Sections 2-3.)

Rebuilt from the normalized nonunits: x = 1; arm i = 0..3 has pairs Q_i = (b, b+1), R_i = (b+2, b+3) and markers
u_i = b+4, v_i = b+5 with b = 2 + 6i (25 positions). Nonunits: the global clause (x v all Q), the four arm clauses
(Q_i v R_i v u_i v -v_i), exactly-one on u and on v (one positive clause and six negative binary clauses each), and
(-u_i v -v_i). Pins: the first position of every pair positive, Q_1's second negative, R_2's second positive (arms
1, 2 = indices 0, 1); F additionally pins u_3, v_3 (index 2) negative. x free.

  * models of G and F at both signs, by enumeration of the free bits;
  * types, independently of the review's key: an explicit relabelling (arms ordered U, V, then blanks by (q, r);
    true positions first in each pair) shows that equal keys give identical record sets, over every model of the
    nonunits with all pair counts in {1, 2} (the 160-key universe); a Weisfeiler-Leman colour refinement of the
    unit-oriented record sets (each private unit positive, so a signed renaming is a plain permutation) separates
    every two keys, so different keys are non-isomorphic;
  * fibres of G and F per sign, and the extra types G \\ F;
  * transfers with all signed alignments: eligible positions P are read off the unit-oriented nonunits; every
    reversal set T within P whose result has the target key is a placement; the criterion holds iff no matching of
    nonunits to P hits every inclusion-minimal placement (minimal hitting sets with a bipartite matching test);
  * for each extra type: a collective transfer to F, no single transfer to any member of F, and a single transfer
    from some member of F (upper comparison);
  * minimal types of F and G (28 and 30 per the review), common maximal types, and C, D closures of F and G in the
    160-key universe (148 each per the review).

Writes experiments/results/u31-02-arms/arms.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u31-02-arms'
ARMS = range(4)


def pos(i):
    b = 2 + 6 * i
    return dict(Q=(b, b + 1), R=(b + 2, b + 3), u=b + 4, v=b + 5)


PRIV = [p for i in ARMS for p in (pos(i)['Q'] + pos(i)['R'] + (pos(i)['u'], pos(i)['v']))]


def nonunits():
    cl = [tuple([1] + [q for i in ARMS for q in pos(i)['Q']])]
    for i in ARMS:
        P = pos(i)
        cl.append(tuple(list(P['Q']) + list(P['R']) + [P['u'], -P['v']]))
    for m in ('u', 'v'):
        col = [pos(i)[m] for i in ARMS]
        cl.append(tuple(col))
        cl += [(-a, -b) for a, b in itertools.combinations(col, 2)]
    cl += [(-pos(i)['u'], -pos(i)['v']) for i in ARMS]
    return [tuple(sorted(c, key=abs)) for c in cl]


NU = nonunits()


def satisfies(val, beta):
    return all(any((l == beta) if abs(l) == 1 else (val[abs(l)] * (1 if l > 0 else -1) > 0) for l in c) for c in NU)


def qr(val, i):
    P = pos(i)
    return (sum(val[p] > 0 for p in P['Q']), sum(val[p] > 0 for p in P['R']))


def key(val):
    U = next(i for i in ARMS if val[pos(i)['u']] > 0)
    V = next(i for i in ARMS if val[pos(i)['v']] > 0)
    blanks = sorted(qr(val, i) for i in ARMS if i not in (U, V))
    return (qr(val, U), qr(val, V), tuple(blanks))


def records(val, beta):
    return sorted(set(NU + [(beta,)] + [((p,) if val[p] > 0 else (-p,)) for p in PRIV]))


def relabel(val, beta):
    """Explicit symmetry: arms in order U, V, blanks by (q, r); true positions first inside each pair."""
    U = next(i for i in ARMS if val[pos(i)['u']] > 0)
    V = next(i for i in ARMS if val[pos(i)['v']] > 0)
    blanks = sorted((i for i in ARMS if i not in (U, V)), key=lambda i: qr(val, i))
    order = [U, V] + blanks
    sig = {}
    for slot, i in enumerate(order):
        P, S = pos(i), pos(slot)
        for g in ('Q', 'R'):
            src = sorted(P[g], key=lambda p: -val[p])
            for a, b in zip(src, S[g]):
                sig[a] = b
        sig[P['u']], sig[P['v']] = S['u'], S['v']
    out = []
    for c in records(val, beta):
        out.append(tuple(sorted((l if abs(l) == 1 else (sig[abs(l)] if l > 0 else -sig[abs(l)]) for l in c), key=abs)))
    return tuple(sorted(set(out)))


def oriented(val, beta):
    """Unit-oriented record set: every private unit positive."""
    s = {p: (1 if val[p] > 0 else -1) for p in PRIV}
    return [tuple(l if abs(l) == 1 else l * s[abs(l)] for l in c) for c in records(val, beta)]


def wl(recs, rounds=4):
    vs = sorted({abs(l) for c in recs for l in c})
    col = {v: ('x' if v == 1 else 'p') for v in vs}
    for _ in range(rounds):
        ccol = [tuple(sorted((col[abs(l)], l > 0) for l in c)) for c in recs]
        new = {}
        for v in vs:
            new[v] = (col[v], tuple(sorted((ccol[k], next(l > 0 for l in c if abs(l) == v))
                                           for k, c in enumerate(recs) if any(abs(l) == v for l in c))))
        names = {s: str(i) for i, s in enumerate(sorted(set(new.values()), key=repr))}
        col = {v: names[new[v]] for v in vs}
    return tuple(sorted(tuple(sorted((col[abs(l)], l > 0) for l in c)) for c in recs))


def universe(beta):
    """Every model of the nonunits with all pair counts in {1, 2}."""
    states = [(1, 1), (1, -1), (-1, 1)]
    out = []
    for U, V in itertools.permutations(ARMS, 2):
        for pick in itertools.product(states, repeat=8):
            val = {}
            for i in ARMS:
                P = pos(i)
                val[P['Q'][0]], val[P['Q'][1]] = pick[2 * i]
                val[P['R'][0]], val[P['R'][1]] = pick[2 * i + 1]
                val[P['u']] = 1 if i == U else -1
                val[P['v']] = 1 if i == V else -1
            if satisfies(val, beta):
                out.append(val)
    return out


def original_models(name, beta):
    pins = {}
    for i in ARMS:
        P = pos(i)
        pins[P['Q'][0]] = pins[P['R'][0]] = 1
    pins[pos(0)['Q'][1]] = -1
    pins[pos(1)['R'][1]] = 1
    if name == 'F':
        pins[pos(2)['u']] = pins[pos(2)['v']] = -1
    free = [p for p in PRIV if p not in pins]
    out = []
    for bits in itertools.product((1, -1), repeat=len(free)):
        val = dict(pins)
        val.update(zip(free, bits))
        if satisfies(val, beta):
            out.append(val)
    return out


def eligible(val):
    """Private positions all of whose occurrences in the unit-oriented nonunits are positive."""
    s = {p: (1 if val[p] > 0 else -1) for p in PRIV}
    return [p for p in PRIV if all(l * s[p] > 0 for c in NU for l in c if abs(l) == p)]


def edges(val, P):
    s = {p: (1 if val[p] > 0 else -1) for p in PRIV}
    out = []
    for c in NU:
        out.append([abs(l) for l in c if abs(l) in P and l * s[abs(l)] > 0])
    return out


def matchable(H, E):
    match = {}

    def aug(p, seen):
        for k, ps in enumerate(E):
            if p in ps and k not in seen:
                seen.add(k)
                if k not in match or aug(match[k], seen):
                    match[k] = p
                    return True
        return False
    return all(aug(p, set()) for p in sorted(H))


PLACE = {}


def placements(val):
    """For the source model val: target key -> inclusion-minimal reversal sets T within P.

    A reversal within P only turns true pair positions false (markers are ineligible), so it is described by how many
    true positions of each pair are reversed; nested decrease vectors give nested sets, and keeping the minimal
    vectors per key keeps exactly the minimal placements."""
    vk = tuple(sorted(val.items()))
    if vk in PLACE:
        return PLACE[vk]
    P = set(eligible(val))
    groups = []
    for i in ARMS:
        for g in ('Q', 'R'):
            groups.append([p for p in pos(i)[g] if p in P])
    byk = {}
    for dec in itertools.product(*[range(len(gr)) for gr in groups]):     # keep every count >= 1
        if not any(dec):
            continue
        w = dict(val)
        for gr, d in zip(groups, dec):
            for p in gr[:d]:
                w[p] = -w[p]
        byk.setdefault(key(w), []).append(dec)
    out = {}
    for k, decs in byk.items():
        mins = [d for d in decs if not any(e != d and all(x <= y for x, y in zip(e, d)) for e in decs)]
        Ts = set()
        for d in mins:
            for choice in itertools.product(*[itertools.combinations(gr, x) for gr, x in zip(groups, d)]):
                Ts.add(tuple(sorted(p for c in choice for p in c)))
        out[k] = sorted(Ts)
    PLACE[vk] = (out, edges(val, P))
    return PLACE[vk]


def transfers(val, targets):
    """Criterion for the source model val to the set of target keys, over every placement T within P."""
    if key(val) in targets:
        return True
    pl, E = placements(val)
    F = sorted({T for k in targets for T in pl.get(k, [])})
    F = [T for T in F if not any(set(U) < set(T) for U in F)]
    if not F:
        return False

    def hit(i, H):
        if not matchable(H, E):
            return False
        if i == len(F):
            return True
        if set(F[i]) & H:
            return hit(i + 1, H)
        return any(hit(i + 1, H | {p}) for p in F[i])
    return not hit(0, frozenset())


def main():
    data, ok = {}, True
    for beta in (1, -1):
        uni = universe(beta)
        rep, canon = {}, {}
        for v in uni:
            k = key(v)
            rep.setdefault(k, v)
            canon.setdefault(k, set()).add(relabel(v, beta))
        keys = sorted(rep)
        explicit_ok = all(len(c) == 1 for c in canon.values())
        hashes = {wl(oriented(rep[k], beta)) for k in keys}
        sep_ok = len(hashes) == len(keys)
        pairpos = {p for i in ARMS for g in ('Q', 'R') for p in pos(i)[g]}
        markers_ineligible = all(set(eligible(rep[k])) <= pairpos for k in keys)
        fib = {}
        counts = {}
        for name in ('G', 'F'):
            ms = original_models(name, beta)
            counts[name] = len(ms)
            fib[name] = {key(v) for v in ms}
        extra = sorted(fib['G'] - fib['F'])
        single = {(a, b): transfers(rep[a], {b}) for a in keys for b in keys if a != b}
        ext = []
        for t in extra:
            ext.append(dict(type=list(map(list, t[:2])) + [list(map(list, t[2]))],
                            collective_to_F=transfers(rep[t], fib['F']),
                            single_to_member_of_F=sum(single[(t, f)] for f in fib['F']),
                            reached_from_F=sum(single[(f, t)] for f in fib['F'])))

        def minimal(O):
            return {t for t in O if not any(single[(t, u)] for u in O if u != t)}

        def maximal(O):
            return {t for t in O if not any(single[(u, t)] for u in O if u != t)}
        C = {n: {t for t in keys if t in fib[n] or transfers(rep[t], fib[n])} for n in ('F', 'G')}
        D = {n: fib[n] | {t for t in keys if any(s != t and single[(s, t)] for s in fib[n])} for n in ('F', 'G')}
        r = dict(universe_models=len(uni), keys=len(keys), markers_ineligible=markers_ineligible, equal_keys_identical_after_relabelling=explicit_ok,
                 distinct_keys_separated_by_refinement=sep_ok, models=counts,
                 types={n: len(fib[n]) for n in fib}, F_within_G=fib['F'] <= fib['G'], extra=ext,
                 minimal={n: len(minimal(fib[n])) for n in fib},
                 minimal_added=len(minimal(fib['G']) - minimal(fib['F'])),
                 minimal_removed=len(minimal(fib['F']) - minimal(fib['G'])),
                 common_maximal=len(maximal(fib['F']) & maximal(fib['G'])),
                 maximal={n: len(maximal(fib[n])) for n in fib},
                 closures={f'C_{n}': len(C[n]) for n in C} | {f'D_{n}': len(D[n]) for n in D},
                 closures_equal=C['F'] == C['G'] and D['F'] == D['G'],
                 single_transfers=sum(single.values()))
        data[f'beta{beta}'] = r
        print(beta, r, flush=True)
        ok &= explicit_ok and sep_ok and markers_ineligible and counts == {'G': 768, 'F': 384} and r['types'] == {'G': 134, 'F': 130}
        ok &= len(ext) == 4 and all(e['collective_to_F'] and e['single_to_member_of_F'] == 0 and e['reached_from_F']
                                    for e in ext)
        ok &= r['minimal'] == {'F': 28, 'G': 30} and r['closures_equal'] and r['common_maximal'] == 8
        ok &= len(keys) == 160 and all(v == 148 for v in r['closures'].values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'arms.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
