"""J01-03: do both profile closures really differ? (January 1 midnight review, Sections 3-4.)

Rebuilt from the 22 nonunits: x = 1; arm i = 0, 1, 2 has a marker w and two groups g = 1, 2 of four private
positions (centre h, spokes a, b, c); group rows R_s = (h v other two spokes v w), with x appended in group 2;
exactly one marker (positive triple, three negative pairs). 28 positions. Pins: in every group h, a, b positive;
arm 1 also c of group 1 positive; arm 2 c of group 2 negative (G); F adds -w_3. x free.

  * models of G and F per sign, labelled multiplicities per key, individual projections (which originals contain
    each key);
  * keys (marked state and unordered pair of blank states; a state counts positive spokes per group, 2 or 3) are
    exact types: an explicit relabelling (arms marked first, blanks sorted; negative spoke moved to c) gives
    identical record sets for equal keys over the 40-key universe; colour refinement of unit-oriented record sets
    separates all 40 keys;
  * the simultaneous obstruction, with counts from actual propagation: pair each spoke unit with a distinct incident
    row (cyclically) in all six groups and each marker unit with a distinct incident negative pair; a support-
    preserving unsigned alignment (arm permutation and spoke permutations per group) must reproduce the number of
    successful total inputs of every such subtree; for every ordered pair of distinct keys no alignment does;
  * endpoints: for each extra t, marked states 33 and 22 with the same blanks lie in F;
  * the four extras agree with the W31-02 extras of the 22-position box after adding one to every digit;
  * products k = 1..3: models, keys, unions, intersections, incidences and pair intersections.

Writes experiments/results/j01-03-box/box.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j01-03-box'
W02 = Path(__file__).resolve().parent.parent / 'experiments/results/w31-02-arms/arms.json'
ARMS = range(3)


def pos(i):
    b = 2 + 9 * i
    return dict(w=b, g={1: dict(h=b + 1, a=b + 2, b=b + 3, c=b + 4), 2: dict(h=b + 5, a=b + 6, b=b + 7, c=b + 8)})


PRIV = [p for i in ARMS for p in [pos(i)['w']] + [pos(i)['g'][g][k] for g in (1, 2) for k in 'habc']]


def nonunits():
    cl = []
    for i in ARMS:
        P = pos(i)
        for g in (1, 2):
            G = P['g'][g]
            for s in 'abc':
                others = [G[t] for t in 'abc' if t != s]
                cl.append(tuple(sorted([G['h']] + others + [P['w']] + ([1] if g == 2 else []))))
    ws = [pos(i)['w'] for i in ARMS]
    cl.append(tuple(ws))
    cl += [(-u, -v) for u, v in itertools.combinations(ws, 2)]
    return [tuple(sorted(c, key=abs)) for c in cl]


NU = nonunits()


def sat(val, beta, clauses=NU):
    return all(any((l == beta) if abs(l) == 1 else val[abs(l)] * (1 if l > 0 else -1) > 0 for l in c) for c in clauses)


def state(val, i):
    return tuple(sum(val[pos(i)['g'][g][s]] > 0 for s in 'abc') for g in (1, 2))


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
        sig[P['w']] = S['w']
        for g in (1, 2):
            sig[P['g'][g]['h']] = S['g'][g]['h']
            src = sorted('abc', key=lambda s: -val[P['g'][g][s]])          # true spokes first, negative last
            for s_, t_ in zip(src, 'abc'):
                sig[P['g'][g][s_]] = S['g'][g][t_]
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
    neg_choices = [None, 'a', 'b', 'c']                                    # which spoke is negative (None: all positive)
    out = []
    for m in ARMS:
        for pick in itertools.product(neg_choices, repeat=6):
            val = {}
            for i in ARMS:
                P = pos(i)
                val[P['w']] = 1 if i == m else -1
                for g in (1, 2):
                    n = pick[2 * i + g - 1]
                    for s in 'habc':
                        val[P['g'][g][s]] = -1 if s == n else 1
            if sat(val, beta):
                out.append(val)
    return out


def original_models(name, beta):
    pins = {}
    for i in ARMS:
        for g in (1, 2):
            for s in 'hab':
                pins[pos(i)['g'][g][s]] = 1
    pins[pos(0)['g'][1]['c']] = 1
    pins[pos(1)['g'][2]['c']] = -1
    if name == 'F':
        pins[pos(2)['w']] = -1
    free = [p for p in PRIV if p not in pins]
    out = []
    for bits in itertools.product((1, -1), repeat=len(free)):
        val = dict(pins)
        val.update(zip(free, bits))
        if sat(val, beta):
            out.append(val)
    return out


def successes(block, xs):
    def prop(lits):
        lits = set(lits)
        while True:
            ch = False
            for c in block:
                if any(l in lits for l in c):
                    continue
                rest = [l for l in c if -l not in lits]
                if not rest:
                    return False
                if len(rest) == 1:
                    lits.add(rest[0])
                    ch = True
            if not ch:
                return True
    return sum(prop([s * v for s, v in zip(a, xs)]) for a in itertools.product((1, -1), repeat=len(xs)))


def subtree_counts(val, beta):
    """Success counts of the obstruction subtrees: per arm the marker pair count, per group the three spoke-row pairs."""
    out = {}
    ws = [pos(i)['w'] for i in ARMS]
    pairs = [(ws[0], ws[1]), (ws[1], ws[2]), (ws[2], ws[0])]
    for i in ARMS:
        u = ws[i]
        edge = next((-a, -b) for a, b in pairs if a == u)
        e = tuple(sorted(edge, key=abs))
        unit = (u,) if val[u] > 0 else (-u,)
        blk = [e, unit]
        out[('w', i)] = successes(blk, sorted({abs(l) for c in blk for l in c}))
        for g in (1, 2):
            G = pos(i)['g'][g]
            for s, r in (('a', 'b'), ('b', 'c'), ('c', 'a')):                # unit of s with the row R_r (contains s)
                row = next(c for c in NU if abs(c[0]) and G['h'] in c and G[s] in c and G[r] not in c)
                unit = (G[s],) if val[G[s]] > 0 else (-G[s],)
                blk = [row, unit]
                out[(g, i, s)] = successes(blk, sorted({abs(l) for c in blk for l in c}))
    return out


def alignment_exists(cs, ct):
    """Some arm permutation and spoke permutations per group carry the counts of s onto those of t."""
    for perm in itertools.permutations(ARMS):
        if any(cs[('w', i)] != ct[('w', perm[i])] for i in ARMS):
            continue
        good = True
        for i in ARMS:
            for g in (1, 2):
                if not any(all(cs[(g, i, s)] == ct[(g, perm[i], q)] for s, q in zip('abc', sp))
                           for sp in itertools.permutations('abc')):
                    good = False
        if good:
            return True
    return False


def main():
    data, ok = {}, True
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
        fam, mult, nm = {}, {}, {}
        for n in ('G', 'F'):
            ms = original_models(n, beta)
            nm[n] = len(ms)
            fam[n] = sorted({key(v) for v in ms})
            mult[n] = sorted({sum(key(v) == k for v in ms) for k in fam[n]})
        extra = sorted(set(fam['G']) - set(fam['F']))
        cnt = {k: subtree_counts(rep[k], beta) for k in keys}
        obstruct = sum(alignment_exists(cnt[s], cnt[t]) for s in keys for t in keys if s != t)
        control = all(alignment_exists(cnt[s], cnt[s]) for s in keys)          # the identity alignment always works
        ends = all(((3, 3), t[1]) in fam['F'] and ((2, 2), t[1]) in fam['F'] for t in extra)
        proj = {str(k): [n for n in ('F', 'G') if k in fam[n]] for k in keys}
        r = dict(universe_keys=len(keys), equal_keys_identical=explicit, keys_separated=separated, models=nm,
                 keys_per_original={n: len(fam[n]) for n in fam}, multiplicities=mult,
                 extras=[[list(t[0]), [list(s) for s in t[1]]] for t in extra], endpoints_in_F=ends,
                 alignments_between_distinct_keys=obstruct, identity_control=control,
                 projections={'F_and_G': sum(v == ['F', 'G'] for v in proj.values()),
                              'G_only': sum(v == ['G'] for v in proj.values()),
                              'neither': sum(v == [] for v in proj.values())})
        data[f'beta{beta}'] = r
        print(beta, r, flush=True)
        ok &= explicit and separated and len(keys) == 40 and nm == {'G': 48, 'F': 32}
        ok &= r['keys_per_original'] == {'G': 27, 'F': 23} and ends and obstruct == 0 and control
        ok &= r['extras'] == [[[2, 3], [[2, 2], [3, 2]]], [[2, 3], [[2, 2], [3, 3]]], [[2, 3], [[3, 2], [3, 2]]],
                              [[2, 3], [[3, 2], [3, 3]]]]
        if beta == 1:
            fF, fG = set(fam['F']), set(fam['G'])
    w02 = json.loads(W02.read_text())['per']['beta1']['extras']
    shifted = sorted([[[a + 1 for a in t[0]], sorted([[a + 1 for a in s] for s in t[1]])] for t in w02])
    data['w31_02_extras_plus_one'] = shifted
    ok &= shifted == data['beta1']['extras']
    prods = {}
    for k in (1, 2, 3):
        ch = list(itertools.product('FG', repeat=k))
        ts = {c: set(itertools.product(*[sorted(fF if x == 'F' else fG) for x in c])) for c in ch}
        u, i_ = set().union(*ts.values()), set.intersection(*ts.values())
        r = dict(union=len(u), intersection=len(i_), incidences=sum(len(v) for v in ts.values()),
                 models_all_G=48 ** k, models_all_F=32 ** k)
        ok &= r['union'] == 27 ** k and r['intersection'] == 23 ** k and r['incidences'] == 50 ** k
        for a, b in itertools.combinations(ch, 2):
            s = sum(p == q == 'G' for p, q in zip(a, b))
            ok &= len(ts[a] & ts[b]) == 27 ** s * 23 ** (k - s)
        prods[f'k{k}'] = r
    data['products'] = prods
    print('products', prods, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'box.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
