"""T31-03: can a collective transfer hide a new extremum on original CNFs?

A signed structure is a set of nonunits on the boundary x = 1 and private positions 2..5. An original is the
structure plus pins (units) on x and on any private positions; x is pinned to beta, so each original has one fibre.
Its fibre is the set of completed types (nonunits, (beta), model units) of its models, up to signed private
renaming fixing x.

Transfers use the matching criterion of the morning review (audited exhaustively on small cores in T31-01): from a
type A to a set X of types, orient A's units positive and take every nonempty unit-reversal set T with A reversed on
T in X; the transfer holds iff for every matching M of nonunits to incident positions of P some T is within P and
avoids the matched positions. A single transfer A -> B gives b_B <= b_A for every compatible pinned attachment; a
collective transfer A -> X gives b_A >= min over X.

Search: for two originals O1, O2 on one structure at one sign with different fibres, equal sets of minima under all
attachments are certified when every type t in one fibre but not the other has
  * a lower argument: a collective transfer from t to the set of types that reach the other fibre by single
    transfers (so b_t >= the other fibre's minimum), and
  * an upper argument: some type of the other fibre reaches t by single transfers (so b_t <= its maximum);
with minima in {1, 2} this forces equal sets. A witness of the task additionally has a type t in O1 \\ O2 that is
minimal in O1 for single transfers, reaches no type of O2 by a single transfer, but transfers collectively.

  * structures: the Section 1 example (x v a v b), (a v b v c v d), (-x v c v d); its symmetric variant with
    (x v c v d); and every structure of at most three nonunits whose private literals are positive (x positive,
    negative or absent), up to permutations of the private positions;
  * every structure of at most two nonunits with mixed signs, up to signed renaming of the private positions;
  * pins: every choice of +, - or free on each private position; both signs;
  * the subcube obstruction: if a fibre contains placements A^T1 and A^T2 of a source A with T1, T2 disjoint, every
    pin choice allowing both also allows A. Counted for each collective transfer whose minimal covering families
    consist of pairwise disjoint sets.

Writes experiments/results/t31-03-collective/collective.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/t31-03-collective'
PRIV = (2, 3, 4, 5)
SIGS = [dict((p, s * q) for p, q, s in zip(PRIV, perm, sg))
        for perm in itertools.permutations(PRIV) for sg in itertools.product((1, -1), repeat=4)]
EXAMPLE = [(1, 2, 3), (2, 3, 4, 5), (-1, 4, 5)]
SYMMETRIC = [(1, 2, 3), (2, 3, 4, 5), (1, 4, 5)]


def ren(recs, sig):
    out = []
    for c in recs:
        d = [l if abs(l) == 1 else (sig[abs(l)] if l > 0 else -sig[abs(l)]) for l in c]
        out.append(tuple(sorted(d, key=lambda l: (abs(l), l))))
    return tuple(sorted(set(out)))


def canon(recs):
    return min(ren(recs, s) for s in SIGS)


def sat(core, beta, val):
    return all(any((l == beta) if abs(l) == 1 else (val[abs(l)] * (1 if l > 0 else -1) > 0) for l in c) for c in core)


def records(core, beta, val):
    return list(core) + [(beta,)] + [((p,) if val[p] > 0 else (-p,)) for p in PRIV]


def P_of(core):
    return frozenset(p for p in PRIV if all(l > 0 for c in core for l in c if abs(l) == p))


def matchings(core, P):
    edges = [[abs(l) for l in c if abs(l) in P] for c in core]
    out = set()

    def go(i, used):
        if i == len(core):
            out.add(frozenset(used))
            return
        go(i + 1, used)
        for p in edges[i]:
            if p not in used:
                go(i + 1, used | {p})
    go(0, frozenset())
    return out


class Structure:
    def __init__(self, core, beta):
        self.core, self.beta = [tuple(c) for c in core], beta
        # all labeled models carry the same nonunits, so isomorphic completed types differ by a signed automorphism
        # of the nonunit set (fixing x); apply those to assignments
        key = ren(self.core, {p: p for p in PRIV})
        auts = [sg for sg in SIGS if ren(self.core, sg) == key]
        self.models = []
        for bits in itertools.product((1, -1), repeat=4):
            val = dict(zip(PRIV, bits))
            if sat(self.core, beta, val):
                self.models.append(val)

        def image(val, sg):
            out = {}
            for p in PRIV:
                q = sg[p]
                out[abs(q)] = val[p] * (1 if q > 0 else -1)
            return tuple(out[p] for p in PRIV)
        self.type_of = [min(image(v, sg) for sg in auts) for v in self.models]
        self.types = sorted(set(self.type_of))
        self.idx = {t: i for i, t in enumerate(self.types)}
        tid = {tuple(v[p] for p in PRIV): self.idx[t] for v, t in zip(self.models, self.type_of)}
        self.place = {}
        for t in self.types:
            v = dict(zip(PRIV, t))
            sig = {p: (p if v[p] > 0 else -p) for p in PRIV}
            ocore = [c for c in ren(self.core, sig) if len(c) > 1]
            pl = {}
            for k in range(1, 5):
                for T in itertools.combinations(PRIV, k):
                    w = tuple(-v[p] if p in T else v[p] for p in PRIV)
                    if w in tid:
                        pl.setdefault(tid[w], []).append(frozenset(T))
            self.place[self.idx[t]] = (ocore, pl)
        n = len(self.types)
        self.single = [[i != j and self.transfers(i, {j}) for j in range(n)] for i in range(n)]
        # reflexive-transitive closure: down[i][j] when i reaches j by single transfers (b_j <= b_i)
        self.down = [[i == j or self.single[i][j] for j in range(n)] for i in range(n)]
        for k in range(n):
            for i in range(n):
                if self.down[i][k]:
                    for j in range(n):
                        if self.down[k][j]:
                            self.down[i][j] = True

    def transfers(self, i, X):
        ocore, pl = self.place[i]
        if i in X:
            return True
        F = [T for j in X for T in pl.get(j, [])]
        if not F:
            return False
        P = P_of(ocore)
        return all(any(T <= P and not (T & M) for T in F) for M in matchings(ocore, P))

    def disjoint_obstruction(self, i, X):
        """Every minimal covering pair of placements in X is disjoint (single sets are excluded upstream)."""
        ocore, pl = self.place[i]
        F = [T for j in X for T in pl.get(j, [])]
        return all(not (a & b) for a, b in itertools.combinations(F, 2))

    def fibres(self):
        out = {}
        for pins in itertools.product((1, -1, 0), repeat=4):
            fib = frozenset(self.idx[t] for v, t in zip(self.models, self.type_of)
                            if all(p == 0 or v[q] == p for q, p in zip(PRIV, pins)))
            if fib:
                out.setdefault(fib, pins)
        return out


def certify(st, A, B):
    """Every t in A - B has lower and upper arguments against B; returns the lower-argument kinds."""
    n = len(st.types)
    above_B = {y for y in range(n) if any(st.down[y][b] for b in B)}
    kinds = []
    for t in sorted(A - B):
        if t in above_B:
            kinds.append('single')
            lower = True
        else:
            lower = st.transfers(t, above_B)
            kinds.append('collective')
        upper = any(st.down[u][t] for u in B)
        if not (lower and upper):
            return None
    return kinds


def search(core, beta):
    st = Structure(core, beta)
    fib = st.fibres()
    keys = sorted(fib, key=lambda f: (len(f), sorted(f)))
    res = dict(types=len(st.types), fibres=len(keys), certified_pairs=0, witnesses=[], collective_transfers=0,
               collective_disjoint=0, collective_avoidable_by_pins=0, avoidable_with_upper=0,
               avoidable_disjoint=0, single_transfers=sum(map(sum, st.single)))
    n = len(st.types)
    # collective transfers to pairs of types, none single
    for i in range(n):
        for a, b in itertools.combinations(range(n), 2):
            if i in (a, b) or st.single[i][a] or st.single[i][b]:
                continue
            if st.transfers(i, {a, b}):
                res['collective_transfers'] += 1
                res['collective_disjoint'] += st.disjoint_obstruction(i, {a, b})
                avoid = [f for f in keys if a in f and b in f and i not in f]
                res['collective_avoidable_by_pins'] += bool(avoid)
                res['avoidable_disjoint'] += bool(avoid) and st.disjoint_obstruction(i, {a, b})
                res['avoidable_with_upper'] += any(any(st.down[u][i] for u in f) for f in avoid)
    for A, B in itertools.combinations(keys, 2):
        ka, kb = certify(st, A, B), certify(st, B, A)
        if ka is None or kb is None:
            continue
        res['certified_pairs'] += 1
        for O1, O2 in ((A, B), (B, A)):
            for t in sorted(O1 - O2):
                minimal = not any(st.single[t][u] for u in O1 if u != t)
                if minimal and not any(st.down[t][u] for u in O2) and certify(st, frozenset([t]), O2) == ['collective']:
                    res['witnesses'].append(dict(O1_pins=list(fib[O1]), O2_pins=list(fib[O2]), t=t,
                                                 O1=sorted(O1), O2=sorted(O2)))
    return res


def structures(mixed=False):
    lits = []
    for k in (1, 2, 3, 4):
        for S in itertools.combinations(PRIV, k):
            for sg in (itertools.product((1, -1), repeat=k) if mixed else [(1,) * k]):
                for xs in (1, -1, 0):
                    c = ((xs,) if xs else ()) + tuple(s * v for s, v in zip(sg, S))
                    if len(c) >= 2:
                        lits.append(c)
    seen, out = set(), []
    perms = SIGS if mixed else [{p: q for p, q in zip(PRIV, perm)} for perm in itertools.permutations(PRIV)]
    for m in ((1, 2) if mixed else (1, 2, 3)):
        for G in itertools.combinations(lits, m):
            key = min(ren(G, sg) for sg in perms)
            if key not in seen:
                seen.add(key)
                out.append([list(c) for c in key])
    return out


def main():
    data = {}
    for name, core in (('example', EXAMPLE), ('symmetric', SYMMETRIC)):
        for beta in (1, -1):
            r = search(core, beta)
            data[f'{name}_beta{beta}'] = r
            print(name, beta, {k: (v if k != 'witnesses' else len(v)) for k, v in r.items()}, flush=True)
    keys = ('certified_pairs', 'collective_transfers', 'collective_disjoint', 'collective_avoidable_by_pins',
            'avoidable_disjoint', 'avoidable_with_upper', 'single_transfers')
    for label, mixed in (('positive_private_structures', False), ('mixed_sign_two_nonunit_structures', True)):
        allst = structures(mixed)
        tot = dict(structures=len(allst), witnesses=[], **{k: 0 for k in keys})
        for beta in (1, -1):
            for core in allst:
                r = search(core, beta)
                for k in keys:
                    tot[k] += r[k]
                for w in r['witnesses']:
                    tot['witnesses'].append(dict(core=core, beta=beta, **w))
        data[label] = tot
        print(label, {k: (v if k != 'witnesses' else len(v)) for k, v in tot.items()}, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'collective.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
