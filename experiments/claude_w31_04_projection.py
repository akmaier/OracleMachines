"""W31-04: is the finite test sufficient? (December 31 evening review, Section 3, sufficiency.)

Finite test (as stated): for every rooted binary tree with the individual core slots as leaves, some support-preserving
placement from the target family makes the full-support propagation tables at every node, root included, agree up
to a signed bijection fixing x with its sign. Implemented here by a dynamic programme over core blocks with
full-support exposures (K28 `tab`; rooted classes by brute force over signed bijections fixing x positively).
The enlarged transfer => is decided exhaustively over attached layouts by the W31-01 programme (imported unchanged:
`placements`, `killed_sets`), with every exposure, leaves of at most L records, both visibility rules.

  * domain: boundary x = 1 at sign +1, private positions 2, 3, 4, every tenth core of exactly two nonunits in the
    T31-01 `cores` order (up to permutation of the private positions), source = all private units positive, targets = every other completed
    model type of the same core (a single type each);
  * sufficiency: whenever the finite test holds, => must hold for L = 1, 2 under local and strict visibility, with no
    attachment and with the attachment (-x v z), (z) sharing only x (projection of attached trees, propagation across
    the boundary, hidden positions);
  * composition: for every chain s -> t -> u where the finite test holds on both steps, it holds for s -> {u};
  * model units: the same comparison with one private unit removed from source and target (records that are not
    completed models); cases where the finite test holds but => fails isolate the hidden-position step, which needs a
    unit inside every node that hides a position.

Writes experiments/results/w31-04-projection/projection.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_t31_01_matching import cores
from experiments.claude_w31_01_trade import placements, killed_sets

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/w31-04-projection'
PRIV = (2, 3, 4)
ATT = [(-1, 6), (6,)]
RC = {}


def rooted(block):
    key = tuple(sorted(set(block)))
    if key not in RC:
        xs = sorted({abs(l) for c in key for l in c})
        rest = [v for v in xs if v != 1]
        best = None
        for perm in itertools.permutations(rest):
            for sg in itertools.product((1, -1), repeat=len(rest)):
                sig = {v: s * w for v, w, s in zip(rest, perm, sg)}
                b = [tuple(sorted((l if abs(l) == 1 else (sig[abs(l)] if l > 0 else -sig[abs(l)])) for l in c))
                     for c in key]
                ys = sorted({abs(l) for c in b for l in c})
                t = (tuple(ys), tab(b, ys))
                best = t if best is None or repr(t) < repr(best) else best
        RC[key] = (len(xs), best)
    return RC[key]


def finite_test(src, places):
    """True iff every rooted binary tree over the slots admits one placement agreeing at every node."""
    n = len(src)
    full = (1 << n) - 1
    bad = {}
    for mask in range(1, full + 1):
        ins = [i for i in range(n) if mask >> i & 1]
        r0 = rooted([src[i] for i in ins])
        bad[mask] = sum(1 << j for j, (slots, _) in enumerate(places) if rooted([slots[i] for i in ins]) != r0)
    res = {}
    for mask in sorted(range(1, full + 1), key=lambda m: bin(m).count('1')):
        if mask & (mask - 1) == 0:
            res[mask] = {bad[mask]}
            continue
        st, low, sub = set(), mask & -mask, (mask - 1) & mask
        while sub:
            if sub & low:
                for a in res[sub]:
                    for b in res[mask ^ sub]:
                        st.add(a | b | bad[mask])
            sub = (sub - 1) & mask
        keep = []
        for v in sorted(st, key=lambda v: -bin(v).count('1')):
            if not any(v | w == w for w in keep):
                keep.append(v)
        res[mask] = set(keep)
    return (1 << len(places)) - 1 not in res[full]


def models(core, beta=1):
    out = []
    for v in itertools.product((1, -1), repeat=3):
        val = dict(zip(PRIV, v))
        if all(any((l == beta) if abs(l) == 1 else val[abs(l)] * (1 if l > 0 else -1) > 0 for l in c) for c in core):
            out.append(val)
    return out


def recs(core, val, drop=None, att=()):
    r = [tuple(sorted(c, key=abs)) for c in core] + [(1,)] + [((p,) if val[p] > 0 else (-p,)) for p in PRIV if p != drop]
    return r + list(att)


def relaxed(src_core, sval, tval, drop, att, L, strict):
    src = recs(src_core, sval, drop, att)
    tgt = recs(src_core, tval, drop, att)
    privs = sorted({abs(l) for c in src for l in c} - {1, 6})
    pl = placements(src, privs, tgt)
    if not pl:
        return False
    return (1 << len(pl)) - 1 not in killed_sets(src, pl, L, strict)


def main():
    cs = [c for c in cores(1) if len(c) == 2][::10]          # every tenth two-nonunit core (cost)
    stats = dict(pairs=0, finite_holds=0, sufficiency_checks=0, sufficiency_failures=[], no_unit_pairs=0,
                 no_unit_finite_holds=0, no_unit_failures=[], compositions=0, composition_failures=0)
    for core in cs:
        ms = models(core)
        if len(ms) < 2:
            continue
        src_val = {p: 1 for p in PRIV}
        if src_val not in ms:
            continue
        ft = {}
        for tval in ms:
            if tval == src_val:
                continue
            stats['pairs'] += 1
            src = recs(core, src_val)
            tgt = recs(core, tval)
            pl = placements(src, list(PRIV), tgt)
            holds = bool(pl) and finite_test(src, pl)
            ft[tuple(tval.values())] = holds
            if not holds:
                continue
            stats['finite_holds'] += 1
            for att, L, strict in itertools.product(((), tuple(ATT)), (1, 2), (False, True)):
                if att and L == 2:
                    continue
                stats['sufficiency_checks'] += 1
                if not relaxed(core, src_val, tval, None, att, L, strict):
                    stats['sufficiency_failures'].append(dict(core=[list(c) for c in core], target=list(tval.values()),
                                                              attachment=bool(att), L=L, strict=strict))
        # composition through an intermediate target (source re-oriented to the intermediate's units)
        for t1, t2 in itertools.permutations([m for m in ms if m != src_val], 2):
            if ft.get(tuple(t1.values())):
                s1 = recs(core, t1)
                pl12 = placements(s1, list(PRIV), recs(core, t2))
                if pl12 and finite_test(s1, pl12):
                    stats['compositions'] += 1
                    stats['composition_failures'] += not ft.get(tuple(t2.values()), False)
        # without one private unit
        for drop in PRIV:
            for tval in ms:
                if tval == src_val or tval[drop] != src_val[drop]:
                    continue
                stats['no_unit_pairs'] += 1
                src = recs(core, src_val, drop)
                pl = placements(src, [p for p in PRIV], recs(core, tval, drop))
                if not (pl and finite_test(src, pl)):
                    continue
                stats['no_unit_finite_holds'] += 1
                if not relaxed(core, src_val, tval, drop, (), 1, False):
                    stats['no_unit_failures'].append(dict(core=[list(c) for c in core], target=list(tval.values()),
                                                          dropped=drop))
    stats['sufficiency_failure_count'] = len(stats['sufficiency_failures'])
    stats['no_unit_failure_count'] = len(stats['no_unit_failures'])
    stats['sufficiency_failures'] = stats['sufficiency_failures'][:5]
    stats['no_unit_failures'] = stats['no_unit_failures'][:5]
    print({k: v for k, v in stats.items() if not k.endswith('failures')}, flush=True)
    ok = stats['sufficiency_failure_count'] == 0 and stats['composition_failures'] == 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'projection.json').write_text(json.dumps(dict(cores=len(cs), **stats), indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
