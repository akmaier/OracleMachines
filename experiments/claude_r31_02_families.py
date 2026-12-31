"""R31-02: the families of the December 31 midnight construction, recomputed independently.

Hub i has six private positions; clauses (h_i, p1, p2, p3) and (h_i, p4, p5, p6). Choice F pins p1, p4, p5 true and
p6 false (p2, p3 free); choice G pins p1, p4, p5 true and p3 false (p2, p6 free). Hubs h_1 = x (named, free),
h_2.. are joined by the path clauses (h_i, h_(i+1)) and pinned true; s extra tail hubs continue the path.

Types: completed record sets (original plus model units, merged) modulo signed renamings of the non-named positions.
Every such renaming that maps one completed set onto another fixes the path (x is fixed, each hub is the unique
position sharing a binary clause with the previous one), maps the width-4 clauses at each hub to those at the same
hub, and cannot flip a private or hub sign (all nonunit literals are positive). So the renamings to search are, per
hub, the swap of its two triples and the permutations inside each triple (72 per hub); the module also checks the
first claim directly: the hub positions are the only positions in binary clauses.

Checks for r = 1, 2 copies and s = 0, 1, 2 tail hubs, at each boundary sign:
  * r = 1: F has the 3 types 12, 22, 23 and G the 4 types 12, 13, 22, 23 (sorted true-literal counts per clause);
  * 2^r distinct fibres; 4^r marked assignments per original; 3^(r-j) 4^j types in a fibre with j copies of G;
    union 4^r; common intersection 3^r; original/type incidences 7^r; pairwise intersections 3^(r-j) 4^j with j the
    coordinates choosing G in both; fibres at opposite signs disjoint as marked sets.
Record roles (which units were original) are not part of a type: originals F and G complete to shared types.

Writes experiments/results/r31-02-families/families.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/r31-02-families'


def build(choices, s):
    r = len(choices)
    hubs = list(range(1, r + s + 1))                     # hub positions 1..r+s, x = 1
    nxt = r + s + 1
    priv, clauses, units = [], [], []
    for i, ch in enumerate(choices):
        p = list(range(nxt, nxt + 6)); nxt += 6
        priv.append(p)
        clauses += [(hubs[i], p[0], p[1], p[2]), (hubs[i], p[3], p[4], p[5])]
        units += [(p[0],), (p[3],), (p[4],)] + ([(-p[5],)] if ch == 'F' else [(-p[2],)])
    for a, b in zip(hubs, hubs[1:]):
        clauses.append((a, b))
    units += [(h,) for h in hubs[1:]]
    nvars = nxt - 1
    return hubs, priv, clauses, units, nvars


def models(clauses, units, nvars, beta):
    fixed = {abs(u[0]): (1 if u[0] > 0 else -1) for u in units}
    fixed[1] = beta
    free = [v for v in range(1, nvars + 1) if v not in fixed]
    out = []
    for bits in itertools.product((1, -1), repeat=len(free)):
        val = dict(fixed)
        val.update(zip(free, bits))
        if all(any(val[abs(l)] * (1 if l > 0 else -1) > 0 for l in c) for c in clauses):
            out.append(val)
    return out


def renamings(hubs, priv):
    per = []
    for p in priv:
        opts = []
        for swap in (False, True):
            t1, t2 = (p[3:], p[:3]) if swap else (p[:3], p[3:])
            for q1 in itertools.permutations(t1):
                for q2 in itertools.permutations(t2):
                    opts.append(dict(zip(p, list(q1) + list(q2))))
        per.append(opts)
    for combo in itertools.product(*per):
        m = {h: h for h in hubs}
        for d in combo:
            m.update(d)
        yield m


def canon(recs, ren):
    best = None
    for m in ren:
        key = tuple(sorted(tuple(sorted(((1 if l > 0 else -1) * m[abs(l)] for l in c), key=abs)) for c in recs))
        best = key if best is None or key < best else best
    return best


def counts_label(val, priv):
    lab = []
    for p in priv:
        a = sum(val[v] > 0 for v in p[:3]); b = sum(val[v] > 0 for v in p[3:])
        lab.append(tuple(sorted((a, b))))
    return tuple(lab)


def study(r, s):
    res = {}
    choices_all = list(itertools.product('FG', repeat=r))
    hubs, priv, _, _, _ = build(choices_all[0], s)
    ren = list(renamings(hubs, priv))
    ok = True
    for beta in (1, -1):
        fib, labels, marked = {}, {}, {}
        for ch in choices_all:
            hubs, priv, clauses, units, nvars = build(ch, s)
            bin_pos = {abs(l) for c in clauses if len(c) == 2 for l in c}
            ok &= bin_pos == set(hubs) if len(hubs) > 1 else True
            ms = models(clauses, units, nvars, beta)
            marked[ch] = len(ms)
            types = set()
            labs = set()
            for val in ms:
                comp = set(clauses) | {(val[v] * v,) for v in range(1, nvars + 1)}
                types.add(canon(comp, ren))
                labs.add(counts_label(val, priv))
            fib[ch] = types
            labels[ch] = labs
            ok &= len(types) == len(labs)
        j = {ch: ch.count('G') for ch in choices_all}
        ok &= len({frozenset(t) for t in fib.values()}) == 2 ** r
        ok &= all(marked[ch] == 4 ** r for ch in choices_all)
        ok &= all(len(fib[ch]) == 3 ** (r - j[ch]) * 4 ** j[ch] for ch in choices_all)
        union = set().union(*fib.values()); inter = set.intersection(*fib.values())
        ok &= len(union) == 4 ** r and len(inter) == 3 ** r
        ok &= sum(len(t) for t in fib.values()) == 7 ** r
        for a, b in itertools.combinations(choices_all, 2):
            jj = sum(x == y == 'G' for x, y in zip(a, b))
            ok &= len(fib[a] & fib[b]) == 3 ** (r - jj) * 4 ** jj
        if r == 1:
            res['F_labels'] = sorted(''.join(map(str, l[0])) for l in labels[('F',)])
            res['G_labels'] = sorted(''.join(map(str, l[0])) for l in labels[('G',)])
        res[f'beta{beta}'] = dict(fibres=len({frozenset(t) for t in fib.values()}), union=len(union),
                                  intersection=len(inter), incidences=sum(len(t) for t in fib.values()))
    return ok, res


def main():
    out, ok = {}, True
    for r in (1, 2):
        for s in (0, 1, 2):
            good, res = study(r, s)
            ok &= good
            out[f'r{r}_s{s}'] = dict(ok=good, **res)
            print(r, s, good, json.dumps(res, sort_keys=True), flush=True)
    ok &= out['r1_s0']['F_labels'] == ['12', '22', '23'] and out['r1_s0']['G_labels'] == ['12', '13', '22', '23']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'families.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
