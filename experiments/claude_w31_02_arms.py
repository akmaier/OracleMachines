"""W31-02: are both old closures genuinely different? (December 31 evening review, Sections 2 and 5.)

Rebuilt from the 16 nonunits: x = 1; arm i = 0, 1, 2 has a, b, p, c, d, q, w at 2 + 7i .. 8 + 7i (22 positions);
rows (a, b, p, w), (a, b, -p), (c, d, q, w, x), (c, d, -q, x) per arm; exactly one w (three negative binaries, one
positive ternary). Pins: a, c, p, q positive in every arm, b_1 positive, d_2 negative (G); F adds -w_3. x free.

  * models of G and F per sign (enumerated from the pins), multiplicities of each type;
  * types without relying on the key: an explicit relabelling (arms ordered marked first, then blanks by state;
    true positions first in each common pair) shows that equal keys give identical record sets over the whole
    40-key universe (a, c, p, q true, one w); Weisfeiler-Leman refinement of the unit-oriented record sets separates
    all 40 keys; key = (marked (alpha, gamma), sorted blank states);
  * signed automorphisms of the 16 nonunits fixing x, by backtracking over signed images of the 21 private positions:
    expected the 6 arm permutations times the 2^6 swaps inside common pairs (384), with no sign changes;
  * fixed-slot transfers (matching criterion, every placement): for every key t of the universe and E in {F, G},
    t -> E iff t in E (both closures restricted to the box are the families), and the simultaneous matching (each
    true common unit to a distinct row of its group) blocks every reversal;
  * both endpoints for the four extras t: u (marked (2, 2), same blanks) and v (marked (1, 1)) lie in F, and each step
    reduces one common count of the marked arm on a row pair of the exchange-lemma shape (A = (a v b v p v w),
    B = (a v b v -p) and A = (c v d v q v w v x), B = (c v d v -q v x)), audited in W31-01;
  * products for k = 1..3 copies: models, types, union, intersection, incidences, pair intersections, and the number
    of originals on which two types jointly requiring G at r coordinates occur together (2^(k-r), checked for
    k <= 2).

Writes experiments/results/w31-02-arms/arms.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/w31-02-arms'
ARMS = range(3)


def pos(i):
    b = 2 + 7 * i
    return dict(a=b, b=b + 1, p=b + 2, c=b + 3, d=b + 4, q=b + 5, w=b + 6)


PRIV = [pos(i)[k] for i in ARMS for k in 'abpcdqw']


def nonunits():
    cl = []
    for i in ARMS:
        P = pos(i)
        cl += [(P['a'], P['b'], P['p'], P['w']), (P['a'], P['b'], -P['p']), (1, P['c'], P['d'], P['q'], P['w']),
               (1, P['c'], P['d'], -P['q'])]
    ws = [pos(i)['w'] for i in ARMS]
    cl.append(tuple(ws))
    cl += [(-u, -v) for u, v in itertools.combinations(ws, 2)]
    return [tuple(sorted(c, key=abs)) for c in cl]


NU = nonunits()


def satisfies(val, beta):
    return all(any((l == beta) if abs(l) == 1 else val[abs(l)] * (1 if l > 0 else -1) > 0 for l in c) for c in NU)


def state(val, i):
    P = pos(i)
    return (int(val[P['a']] > 0) + int(val[P['b']] > 0), int(val[P['c']] > 0) + int(val[P['d']] > 0))


def key(val):
    m = next(i for i in ARMS if val[pos(i)['w']] > 0)
    return (state(val, m), tuple(sorted(state(val, i) for i in ARMS if i != m)))


def records(val, beta):
    return sorted(set(NU + [(beta,)] + [((p,) if val[p] > 0 else (-p,)) for p in PRIV]))


def relabel(val, beta):
    m = next(i for i in ARMS if val[pos(i)['w']] > 0)
    order = [m] + sorted((i for i in ARMS if i != m), key=lambda i: state(val, i))
    sig = {}
    for slot, i in enumerate(order):
        P, S = pos(i), pos(slot)
        for g in (('a', 'b'), ('c', 'd')):
            src = sorted((P[k] for k in g), key=lambda v: -val[v])
            for s_, t_ in zip(src, (S[k] for k in g)):
                sig[s_] = t_
        for k in 'pqw':
            sig[P[k]] = S[k]
    return tuple(sorted(set(tuple(sorted((l if abs(l) == 1 else (sig[abs(l)] if l > 0 else -sig[abs(l)]) for l in c),
                                         key=abs)) for c in records(val, beta))))


def oriented(val, beta):
    return [tuple(l if abs(l) == 1 else l * (1 if val[abs(l)] > 0 else -1) for l in c) for c in records(val, beta)]


def wl(recs, rounds=4):
    vs = sorted({abs(l) for c in recs for l in c})
    col = {v: ('x' if v == 1 else 'p') for v in vs}
    for _ in range(rounds):
        cc = [tuple(sorted((col[abs(l)], l > 0) for l in c)) for c in recs]
        new = {v: (col[v], tuple(sorted((cc[k], next(l > 0 for l in c if abs(l) == v))
                                        for k, c in enumerate(recs) if any(abs(l) == v for l in c)))) for v in vs}
        names = {s: str(i) for i, s in enumerate(sorted(set(new.values()), key=repr))}
        col = {v: names[new[v]] for v in vs}
    return tuple(sorted(tuple(sorted((col[abs(l)], l > 0) for l in c)) for c in recs))


def universe(beta):
    states = [(1, 1), (1, -1), (-1, 1)]
    out = []
    for m in ARMS:
        for pick in itertools.product(states, repeat=6):
            val = {}
            for i in ARMS:
                P = pos(i)
                val[P['a']], val[P['b']] = pick[2 * i]
                val[P['c']], val[P['d']] = pick[2 * i + 1]
                val[P['p']] = val[P['q']] = 1
                val[P['w']] = 1 if i == m else -1
            if satisfies(val, beta):
                out.append(val)
    return out


def original_models(name, beta):
    pins = {}
    for i in ARMS:
        P = pos(i)
        for k in 'acpq':
            pins[P[k]] = 1
    pins[pos(0)['b']] = 1
    pins[pos(1)['d']] = -1
    if name == 'F':
        pins[pos(2)['w']] = -1
    free = [p for p in PRIV if p not in pins]
    out = []
    for bits in itertools.product((1, -1), repeat=len(free)):
        val = dict(pins)
        val.update(zip(free, bits))
        if satisfies(val, beta):
            out.append(val)
    return out


def automorphisms():
    """Signed images of the private positions preserving the nonunit set (x fixed), by backtracking."""
    target = set(NU)
    occ = {p: [c for c in NU if any(abs(l) == p for l in c)] for p in PRIV}
    profile = {p: tuple(sorted((len(c), any(abs(l) == 1 for l in c), next(l > 0 for l in c if abs(l) == p))
                               for c in occ[p])) for p in PRIV}
    found = []

    def consistent(sig):
        for c in NU:
            if all(abs(l) == 1 or abs(l) in sig for l in c):
                img = tuple(sorted((l if abs(l) == 1 else (sig[abs(l)] if l > 0 else -sig[abs(l)]) for l in c), key=abs))
                if img not in target:
                    return False
        return True

    def go(k, sig, used):
        if k == len(PRIV):
            found.append(dict(sig))
            return
        p = PRIV[k]
        for q in PRIV:
            if q in used:
                continue
            for s in (1, -1):
                prof = tuple(sorted((a, b, c if s > 0 else not c) for a, b, c in profile[p]))
                if prof != profile[q]:
                    continue
                sig[p] = s * q
                if consistent(sig):
                    go(k + 1, sig, used | {q})
                del sig[p]
    go(0, {}, frozenset())
    return found


def eligible(val):
    return [p for p in PRIV if all(l * (1 if val[p] > 0 else -1) > 0 for c in NU for l in c if abs(l) == p)]


def transfers(val, targets):
    """Fixed-slot criterion to the set of target keys: every reversal set within P (eligible units)."""
    if key(val) in targets:
        return True
    P = eligible(val)
    F = []
    for k in range(1, len(P) + 1):
        for T in itertools.combinations(P, k):
            if any(set(t) <= set(T) for t in F):
                continue
            w = dict(val)
            for p in T:
                w[p] = -w[p]
            if any(min(state(w, i)) == 0 for i in ARMS):
                continue
            if key(w) in targets:
                F.append(T)
    if not F:
        return False
    s = {p: (1 if val[p] > 0 else -1) for p in PRIV}
    E = [[abs(l) for l in c if abs(l) in P and l * s[abs(l)] > 0] for c in NU]

    def matchable(H):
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

    def hit(H):
        if not matchable(H):
            return False
        T = next((T for T in F if not (set(T) & H)), None)
        return True if T is None else any(hit(H | {p}) for p in T)
    return not hit(frozenset())


def main():
    data, ok = {}, True
    autos = automorphisms()
    signed = sum(any(v < 0 for v in a.values()) for a in autos)
    data['automorphisms'] = dict(count=len(autos), with_sign_changes=signed)
    ok &= len(autos) == 384 and signed == 0
    print('automorphisms', data['automorphisms'], flush=True)
    per = {}
    for beta in (1, -1):
        uni = universe(beta)
        rep, can = {}, {}
        for v in uni:
            k = key(v)
            rep.setdefault(k, v)
            can.setdefault(k, set()).add(relabel(v, beta))
        keys = sorted(rep)
        explicit = all(len(c) == 1 for c in can.values())
        separated = len({wl(oriented(rep[k], beta)) for k in keys}) == len(keys)
        fam, mult, nmod = {}, {}, {}
        for name in ('G', 'F'):
            ms = original_models(name, beta)
            nmod[name] = len(ms)
            fam[name] = sorted({key(v) for v in ms})
            mult[name] = sorted({k: sum(key(v) == k for v in ms) for k in fam[name]}.items())
        extra = sorted(set(fam['G']) - set(fam['F']))
        Cbox = {n: sorted(k for k in keys if transfers(rep[k], set(fam[n]))) for n in fam}
        single = {(a, b): transfers(rep[a], {b}) for a in keys for b in keys if a != b}
        Dbox = {n: sorted(set(fam[n]) | {b for a in fam[n] for b in keys if a != b and single[(a, b)]}) for n in fam}
        ends = []
        for t in extra:
            u = ((2, 2), t[1])
            v = ((1, 1), t[1])
            ends.append(dict(extra=[list(t[0]), [list(s) for s in t[1]]], u_in_F=u in fam['F'], v_in_F=v in fam['F']))
        r = dict(universe_keys=len(keys), equal_keys_identical=explicit, keys_separated=separated, models=nmod,
                 types={n: len(fam[n]) for n in fam}, extras=[[list(t[0]), [list(s) for s in t[1]]] for t in extra],
                 multiplicities={n: sorted(set(c for _, c in mult[n])) for n in mult},
                 C_box_is_family={n: Cbox[n] == fam[n] for n in fam}, D_box_is_family={n: Dbox[n] == fam[n] for n in fam},
                 single_transfers_in_box=sum(single.values()), endpoints=ends)
        per[f'beta{beta}'] = r
        print(beta, {k: v for k, v in r.items() if k != 'endpoints'}, flush=True)
        ok &= explicit and separated and len(keys) == 40 and nmod == {'G': 48, 'F': 32}
        ok &= r['types'] == {'G': 27, 'F': 23} and len(extra) == 4 and all(e['u_in_F'] and e['v_in_F'] for e in ends)
        ok &= all(r['C_box_is_family'].values()) and all(r['D_box_is_family'].values()) and single_transfers_ok(single)
        if beta == 1:
            famF, famG = set(fam['F']), set(fam['G'])
    prods = {}
    for k in (1, 2, 3):
        choices = list(itertools.product('FG', repeat=k))
        tsets = {ch: set(itertools.product(*[sorted(famF if c == 'F' else famG) for c in ch])) for ch in choices}
        union, inter = set().union(*tsets.values()), set.intersection(*tsets.values())
        r = dict(union=len(union), intersection=len(inter), incidences=sum(len(v) for v in tsets.values()))
        ok &= r == dict(union=27 ** k, intersection=23 ** k, incidences=50 ** k)
        for a, b in itertools.combinations(choices, 2):
            h = sum(x == y == 'G' for x, y in zip(a, b))
            ok &= len(tsets[a] & tsets[b]) == 23 ** (k - h) * 27 ** h
        joint = True
        extra = famG - famF
        for s, t in (itertools.combinations(sorted(union), 2) if k <= 2 else []):
            need = sum(1 for x, y in zip(s, t) if x in extra or y in extra)
            joint &= sum(1 for ch in choices if s in tsets[ch] and t in tsets[ch]) == 2 ** (k - need)
        r['joint_occurrence_2^(k-r)'] = joint
        ok &= joint
        prods[f'k{k}'] = r
    data.update(per=per, products=prods)
    print('products', prods, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'arms.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


def single_transfers_ok(single):
    """In the box no single fixed-slot transfer to a different key exists (simultaneous matching)."""
    return not any(single.values())


if __name__ == '__main__':
    sys.exit(main())
