"""W31-01: can the two private units always trade places as claimed? (December 31 evening review, Section 1.)

Unit exchange lemma: A = (a v b v p v R), B = (a v b v -p v S) with a, b, p = 2, 3, 4 private to the two rows and
arbitrary tails R, S. Source: all three units positive. Target type: one of a, b negative, p positive.

  * relaxed transfer t => {target}, exhaustively over layouts (written here): a placement is a genuine target
    completion (any signed renaming of the target record set fixing x) put into the source slots under one
    unsigned bijection pi of the private positions fixing x, with every slot keeping its unsigned support up to pi;
    a node is bad for a placement when the signed table class (N29-09 `cid` of the K28 `tab`) of the source block on
    its exposure differs from that of the target block on the pi-image; a dynamic programme over all trees (binary
    joins, leaves of at most L records, every permitted exposure, local and strict) collects sets of killed
    placements; the transfer holds iff no tree kills them all;
  * fixed-slot transfer t -> {target} (pi the identity, nonunits unchanged, only unit reversals): must fail;
  * tails (R, S): (-, -), (x, x), (-x, -x), (x, -x), (-, x), (q, q), (q, -q), (x q, q), (-q, -) with a tail private
    q = 5 (positive unit); attachments none, and (-x v z), (z) or (x v z), (z) (z = 6, shared only through x) for the
    tails (-, -) and (-x, -x); both signs where the source satisfies the rows; L = 1 and both visibility rules
    everywhere, L = 2 without q and attachments;
  * reverse separation after minimizing: tails -x on both rows, x pinned positive, attachment (-x v z), (z): the high
    (source) type scores 2 and the low type 1 for L = 1, d = 2, by N29-09 local, K28-03 cap 1 and N29-10 strict;
  * pin fibres of that core (x positive): 27 pin patterns on a, b, p; empty, low-only, high-only and mixed fibres;
    incidences; overlaps; pairs of satisfiable originals sharing a type; also at the negative boundary sign.

Writes experiments/results/w31-01-trade/trade.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid, one_table, k28_one
from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/w31-01-trade'
A_, B_, P_, Q_, Z_ = 2, 3, 4, 5, 6
TAILS = {'none': (), 'x': (1,), '-x': (-1,), 'q': (Q_,), '-q': (-Q_,), 'xq': (1, Q_)}
PAIRS = [('none', 'none'), ('x', 'x'), ('-x', '-x'), ('x', '-x'), ('none', 'x'), ('q', 'q'), ('q', '-q'),
         ('xq', 'q'), ('-q', 'none')]
ATTACH = {'none': [], 'negx': [(-1, Z_), (Z_,)], 'posx': [(1, Z_), (Z_,)]}


def norm(c):
    return tuple(sorted(set(c), key=lambda l: (abs(l), l)))


def records(R, S, beta, units, att):
    core = [norm((A_, B_, P_) + R), norm((A_, B_, -P_) + S)]
    privs = sorted({abs(l) for c in core for l in c} - {1})
    recs = core + [(beta,)] + [((p,) if units.get(p, 1) > 0 else (-p,)) for p in privs] + list(att)
    return recs, privs


def ren(recs, sig):
    return [norm(tuple(l if abs(l) not in sig else (sig[abs(l)] if l > 0 else -sig[abs(l)]) for l in c)) for c in recs]


def placements(src, privs, target):
    """Support-preserving placements: (records per slot, pi)."""
    out = set()
    supp = [frozenset(abs(l) for l in c) for c in src]
    for perm in itertools.permutations(privs):
        for sg in itertools.product((1, -1), repeat=len(privs)):
            T = ren(target, {p: s * q for p, q, s in zip(privs, perm, sg)})
            Tsupp = {}
            for r in T:
                Tsupp.setdefault(frozenset(abs(l) for l in r), []).append(r)
            for pi in itertools.permutations(privs):
                m = dict(zip(privs, pi))
                imgs = [frozenset(m.get(v, v) for v in s) for s in supp]
                groups = {}
                for i, img in enumerate(imgs):
                    groups.setdefault(img, []).append(i)
                if any(len(Tsupp.get(img, [])) != len(ix) for img, ix in groups.items()):
                    continue
                # every bijection of slots to records within equal supports
                per = [[(ix, perm2) for perm2 in itertools.permutations(Tsupp[img])] for img, ix in groups.items()]
                for choice in itertools.product(*per):
                    slots = [None] * len(src)
                    for ix, recs in choice:
                        for i, r in zip(ix, recs):
                            slots[i] = r
                    # pull back through pi: the table class is invariant under renaming, so the placement is
                    # determined by the signed records it puts on the source supports
                    inv = {v: k for k, v in m.items()}
                    pulled = tuple(norm(tuple(l if abs(l) not in inv else (inv[abs(l)] if l > 0 else -inv[abs(l)])
                                              for l in r)) for r in slots)
                    out.add((pulled, tuple((p, p) for p in privs)))
    return sorted(out)


def killed_sets(src, places, L, strict):
    n = len(src)
    V = [frozenset(abs(l) for l in c) for c in src]
    full = (1 << n) - 1
    bad = {}
    for mask in range(1, 1 << n):
        ins = [i for i in range(n) if mask >> i & 1]
        sup = frozenset().union(*(V[i] for i in ins))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        sh, extra = sup & out, sorted(sup - out)
        lst = []
        for k in range(len(extra) + 1):
            for add in itertools.combinations(extra, k):
                xs = sorted(sh | set(add))
                c0 = cid(tab([src[i] for i in ins], xs), xs)
                b = 0
                for j, (slots, pim) in enumerate(places):
                    m = dict(pim)
                    ys = sorted(m.get(v, v) for v in xs)
                    if cid(tab([slots[i] for i in ins], ys), ys) != c0:
                        b |= 1 << j
                lst.append((frozenset(xs), b))
        bad[mask] = lst

    def maximal(states):
        by = {}
        for e, k in states:
            by.setdefault(e, set()).add(k)
        res = set()
        for e, ks in by.items():
            keep = []
            for v in sorted(ks, key=lambda v: -bin(v).count('1')):
                if not any(v | w == w for w in keep):
                    keep.append(v)
            res |= {(e, v) for v in keep}
        return res

    res = {}
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        st = set()
        if bin(mask).count('1') <= L:
            st |= {(xs if strict else None, b) for xs, b in bad[mask]}
        if mask & (mask - 1):
            low, sub = mask & -mask, (mask - 1) & mask
            while sub:
                if sub & low:
                    for ea, ka in res[sub]:
                        for eb, kb in res[mask ^ sub]:
                            for xs, b in bad[mask]:
                                if strict and not xs <= (ea | eb):
                                    continue
                                st.add((xs if strict else None, ka | kb | b))
                sub = (sub - 1) & mask
        res[mask] = maximal(st)
    return {k for _, k in res[full]}


def lemma_checks():
    out, ok = {}, True
    for rn, sn in PAIRS:
        R, S = TAILS[rn], TAILS[sn]
        for beta in (1, -1):
            for an, att in ATTACH.items():
                if an != 'none' and (rn, sn) not in (('none', 'none'), ('-x', '-x')):
                    continue
                src, privs = records(R, S, beta, {}, att)
                # rows must be satisfied by the source model (x = beta, every private true)
                if not all(any(l > 1 or l == beta for l in c) for c in src[:2]):
                    continue
                target, _ = records(R, S, beta, {A_: -1}, att)
                relaxed = placements(src, privs, target)
                # fixed slots: same order of records as the source with the unit reversed in place
                fixed = []
                for u in (A_, B_):
                    slots = tuple(((-u,) if c == (u,) else c) for c in src)
                    fixed.append((slots, tuple((p, p) for p in privs)))
                for L in (1, 2):
                    if L == 2 and (an != 'none' or Q_ in privs):
                        continue
                    for strict in (False, True):
                        kr = killed_sets(src, relaxed, L, strict)
                        kf = killed_sets(src, fixed, L, strict)
                        rel_ok = (1 << len(relaxed)) - 1 not in kr
                        fix_fail = (1 << len(fixed)) - 1 in kf
                        key = f'R={rn}|S={sn}|beta{beta}|{an}|L{L}|{"strict" if strict else "local"}'
                        out[key] = dict(placements=len(relaxed), relaxed_holds=rel_ok, fixed_slot_fails=fix_fail)
                        ok &= rel_ok and fix_fail
    return ok, out


def reverse_separation():
    out, ok = {}, True
    for name, units in (('high', {}), ('low', {A_: -1})):
        recs, _ = records((-1,), (-1,), 1, units, ATTACH['negx'])
        R = sorted(set(recs))
        out[name] = dict(local=1 if one_table(R) else 2, k28=1 if k28_one(R) else 2,
                         strict=1 if one_table_strict(R) else 2)
    ok = out['high'] == dict(local=2, k28=2, strict=2) and out['low'] == dict(local=1, k28=1, strict=1)
    return ok, out


def fibres():
    out = {}
    for beta in (1, -1):
        rows = [(A_, B_, P_, -1), (A_, B_, -P_, -1)]
        lab = []
        for v in itertools.product((1, -1), repeat=3):
            val = dict(zip((A_, B_, P_), v))
            if all(any((l == beta) if abs(l) == 1 else val[abs(l)] * (1 if l > 0 else -1) > 0 for l in c) for c in rows):
                lab.append(val)
        typ = lambda val: 'high' if val[A_] > 0 and val[B_] > 0 else 'low'
        fib = []
        for pins in itertools.product((1, -1, 0), repeat=3):
            ms = [v for v in lab if all(q == 0 or v[p] == q for p, q in zip((A_, B_, P_), pins))]
            fib.append(frozenset(typ(v) for v in ms))
        sat = [f for f in fib if f]
        out[f'beta{beta}'] = dict(labelled_models=len(lab), patterns=len(fib), empty=sum(not f for f in fib),
                                  low_only=sum(f == {'low'} for f in fib), high_only=sum(f == {'high'} for f in fib),
                                  both=sum(f == {'low', 'high'} for f in fib),
                                  incidences=sum(len([v for v in lab if all(q == 0 or v[p] == q for p, q in
                                                      zip((A_, B_, P_), pins))]) for pins in
                                                 itertools.product((1, -1, 0), repeat=3)),
                                  sharing_pairs=sum(1 for f, g in itertools.combinations(sat, 2) if f & g),
                                  satisfiable_pairs=len(sat) * (len(sat) - 1) // 2)
    return out


def main():
    ok1, lem = lemma_checks()
    print('lemma cases', len(lem), 'all hold' if ok1 else 'FAIL', flush=True)
    ok2, rev = reverse_separation()
    print('reverse', rev, flush=True)
    fb = fibres()
    print('fibres', fb, flush=True)
    b = fb['beta1']
    ok3 = (b['labelled_models'], b['empty'], b['low_only'], b['high_only'], b['both'], b['sharing_pairs'],
           b['satisfiable_pairs']) == (6, 3, 12, 3, 9, 240, 276)
    data = dict(lemma=lem, reverse_separation=rev, fibres=fb)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'trade.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    flags = [ok1, ok2, ok3]
    print('all checks as stated' if all(flags) else f'a check differs {flags}', flush=True)
    return 0 if all(flags) else 1


if __name__ == '__main__':
    sys.exit(main())
