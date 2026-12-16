"""AC8: is a two-variable row rename identifiable after projecting away the variables internal to a row?

Family (AA3-style chains, exhausted over small rows): each row j has variables a_j, x_j, y_j; its row clause set R is a
subset of the 12 binary clauses over {a, x, y} (the same R in every row); every row variable must occur in R. Chains of
r = 2 and r = 3 rows, two interface kinds:
  F1  boundary {a}:     unit (a_0) and (-a_j v a_{j+1})                          internal {x, y}
  F2  boundary {a, x}:  units (a_0), (x_0) and (-a_j v a_{j+1}), (-x_j v x_{j+1})   internal {y}
A valid bijection template -> presentation is a signed variable bijection whose image of the complete clause multiset
equals the presentation's (every original clause's image is checked). The bijections are grouped by their induced
boundary map (restriction to the boundary variables of every row, signed). Per (family, r, R):
  aut          number of automorphisms of the chain (capped at CAP)
  boundary     number of distinct induced boundary maps; completions = automorphisms per boundary map
  class        rigid (|Aut| = 1), unique_projection (one boundary map, several completions), ambiguous_projection (several)
  projected    (r = 2 only) automorphisms of the projected chain (exists internal variables: the Boolean function on the
               boundary variables, brute force over signed boundary permutations) and how many of them are not the
               restriction of a full automorphism (ambiguity introduced by the projection itself)
Presentations: the template with one two-variable rename in the last row (a<->x, a<->y, x<->y), then AA3's signed global
shuffle (AB13.shuffle_with_map, seed 'ac8:<fam>:<r>:<R>:<kind>'). The rename is 'invisible' when it is an automorphism.
For each visible rename, all valid bijections template -> presentation are enumerated; the rename is identifiable after
projection when they all induce the planted boundary map; the planted map must be among them.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac8_projected_rename
Written by Opus (Claude Opus 5.5) for todo.md task AC8.
"""
from collections import Counter, defaultdict
from itertools import permutations, product
import json
from pathlib import Path

import experiments.claude_ab13_map_identifiability as AB13

OUT = Path('experiments/results/ac8-projected-rename')
CAP = 4096
ROLES = 'axy'
CLAUSES = [((s1, u), (s2, v)) for u, v in (('a', 'x'), ('a', 'y'), ('x', 'y')) for s1 in (1, -1) for s2 in (1, -1)]
BOUND = {'F1': 'a', 'F2': 'ax'}
KINDS = {'a<->x': ('a', 'x'), 'a<->y': ('a', 'y'), 'x<->y': ('x', 'y')}


def var(role, j):
    return 3 * j + ROLES.index(role) + 1


def template(fam, r, R):
    cl = [tuple(s * var(u, j) for s, u in c) for j in range(r) for c in R]
    for b in BOUND[fam]:
        cl.append((var(b, 0),))
        cl += [(-var(b, j), var(b, j + 1)) for j in range(r - 1)]
    return cl


def sig(cnf):
    """Per signed literal: the multiset of (clause length, sorted occurrence profile) -- a cheap invariant."""
    occ = defaultdict(Counter)
    for c in cnf:
        for l in c:
            occ[l][len(c)] += 1
    vs = {abs(l) for c in cnf for l in c}
    return {l: (tuple(sorted(occ[l].items())), tuple(sorted(occ[-l].items()))) for v in vs for l in (v, -v)}


def isomorphisms(src, dst, cap=CAP):
    """All signed bijections src -> dst with the clause multiset mapped exactly onto dst's (backtracking)."""
    sv = sorted({abs(l) for c in src for l in c})
    dv = sorted({abs(l) for c in dst for l in c})
    if len(sv) != len(dv) or len(src) != len(dst):
        return []
    ss, ds = sig(src), sig(dst)
    dset = Counter(frozenset(c) for c in dst)
    by_var = defaultdict(list)
    for c in src:
        by_var[max(sv.index(abs(l)) for l in c)].append(c)
    out = []
    mp = {}
    used = set()

    def img(l):
        return mp[abs(l)] * (1 if l > 0 else -1)

    def rec(i):
        if len(out) >= cap:
            return
        if i == len(sv):
            if Counter(frozenset(img(l) for l in c) for c in src) == dset:
                out.append(dict(mp))
            return
        v = sv[i]
        for w in dv:
            if w in used:
                continue
            for t in (w, -w):
                if ss[v] != ds[t]:
                    continue
                mp[v] = t
                if all(frozenset(img(l) for l in c) in dset for c in by_var[i]):
                    used.add(w)
                    rec(i + 1)
                    used.discard(w)
                del mp[v]
    rec(0)
    return out


def boundary_vars(fam, r):
    return [var(b, j) for j in range(r) for b in BOUND[fam]]


def restrict(m, bv):
    return tuple(m[v] for v in bv)


def projected_auts(fam, R, r):
    """Signed permutations of the boundary variables preserving exists-internal(chain) as a Boolean function."""
    cnf = template(fam, r, R)
    bv = boundary_vars(fam, r)
    allv = sorted({abs(l) for c in cnf for l in c})
    iv = [v for v in allv if v not in bv]
    sat = set()
    for bits in product((False, True), repeat=len(bv)):
        A = dict(zip(bv, bits))
        for ib in product((False, True), repeat=len(iv)):
            A.update(zip(iv, ib))
            if all(any(A[abs(l)] == (l > 0) for l in c) for c in cnf):
                sat.add(bits)
                break
    res = []
    for perm in permutations(range(len(bv))):
        for signs in product((1, -1), repeat=len(bv)):
            # boundary var i -> signed boundary var perm[i]; f(image) == f(x) for all x
            ok = True
            for bits in product((False, True), repeat=len(bv)):
                y = [None] * len(bv)
                for i, b in enumerate(bits):
                    y[perm[i]] = b if signs[i] > 0 else not b
                if (bits in sat) != (tuple(y) in sat):
                    ok = False
                    break
            if ok:
                res.append(tuple(signs[i] * bv[perm[i]] for i in range(len(bv))))
    return res, len(sat)


def verify(src, dst, m):
    return Counter(frozenset((1 if l > 0 else -1) * m[abs(l)] for l in c) for c in src) == Counter(frozenset(c) for c in dst) \
        and len({abs(v) for v in m.values()}) == len(m)


def analyse(fam, r, R):
    tm = template(fam, r, R)
    bv = boundary_vars(fam, r)
    auts = isomorphisms(tm, tm)
    groups = Counter(restrict(m, bv) for m in auts)
    cls = 'rigid' if len(auts) == 1 else ('unique_projection' if len(groups) == 1 else 'ambiguous_projection')
    row = dict(fam=fam, r=r, R=[[f'{"-" if s < 0 else ""}{u}' for s, u in c] for c in R], aut=len(auts), capped=len(auts) >= CAP,
               boundary_maps=len(groups), completions=sorted(set(groups.values())), cls=cls)
    if r == 2:
        pa, nsat = projected_auts(fam, R, r)
        row['projected_auts'] = len(pa)
        row['projected_extra'] = len(set(pa) - set(groups))
        row['projected_models'] = nsat
    pres = {}
    j = r - 1
    for kind, (u, v) in KINDS.items():
        tr = {var(u, j): var(v, j), var(v, j): var(u, j)}
        renamed = [tuple((1 if l > 0 else -1) * tr.get(abs(l), abs(l)) for l in c) for c in tm]
        invisible = Counter(map(frozenset, renamed)) == Counter(map(frozenset, tm))
        seed = f'ac8:{fam}:{r}:{CLAUSES.index(R[0]) if R else -1}:{len(R)}:{kind}'
        cnf, ren = AB13.shuffle_with_map(renamed, seed)
        planted = {x: ren[tr.get(x, x)] for x in sorted({abs(l) for c in tm for l in c})}
        isos = isomorphisms(tm, cnf)
        bmaps = {restrict(m, bv) for m in isos}
        pres[kind] = dict(invisible=invisible, isos=len(isos), planted_found=planted in isos, all_verified=all(verify(tm, cnf, m) for m in isos),
                          planted_verified=verify(tm, cnf, planted), boundary_maps=len(bmaps),
                          identifiable_after_projection=bmaps == {restrict(planted, bv)},
                          boundary_moved=restrict(planted, bv) != restrict(ren, bv))
    row['presentations'] = pres
    return row


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for fam in ('F1', 'F2'):
        for r in (2, 3):
            for mask in range(1, 1 << len(CLAUSES)):
                R = [CLAUSES[i] for i in range(len(CLAUSES)) if mask >> i & 1]
                if {u for c in R for _, u in c} != set(ROLES):
                    continue
                row = analyse(fam, r, R)
                row['mask'] = mask
                rows.append(row)
        print(fam, len(rows), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    s = {}
    for fam in ('F1', 'F2'):
        for r in (2, 3):
            rs = [x for x in rows if x['fam'] == fam and x['r'] == r]
            p = [(x, k, v) for x in rs for k, v in x['presentations'].items() if not v['invisible']]
            s[f'{fam}:r{r}'] = dict(
                rows=len(rs), classes=dict(Counter(x['cls'] for x in rs)), capped=sum(x['capped'] for x in rs),
                visible_renames=len(p), invisible_renames=sum(v['invisible'] for x in rs for v in x['presentations'].values()),
                planted_found=sum(v['planted_found'] for _, _, v in p), all_verified=sum(v['all_verified'] and v['planted_verified'] for _, _, v in p),
                isos_equal_aut=sum(v['isos'] == x['aut'] for x, _, v in p),
                identifiable_after_projection=sum(v['identifiable_after_projection'] for _, _, v in p),
                identifiable_by_class=dict(Counter((x['cls'], v['identifiable_after_projection']) for x, _, v in p).items()) and
                {f'{c}/{i}': n for (c, i), n in Counter((x['cls'], v['identifiable_after_projection']) for x, _, v in p).items()},
                projected_extra=(sum(x.get('projected_extra', 0) > 0 for x in rs) if r == 2 else None))

    def wit(cls, fam):
        c = [x for x in rows if x['cls'] == cls and x['fam'] == fam and x['r'] == 3 and not x['capped']
             and any(not v['invisible'] for v in x['presentations'].values())]
        c.sort(key=lambda x: (len(x['R']), x['aut']))
        if not c:
            return None
        x = c[0]
        return dict(R=x['R'], fam=fam, r=3, aut=x['aut'], boundary_maps=x['boundary_maps'], completions=x['completions'],
                    presentations={k: v for k, v in x['presentations'].items() if not v['invisible']})
    s['witness_unique_projection'] = {f: wit('unique_projection', f) for f in ('F1', 'F2')}
    s['witness_ambiguous_projection'] = {f: wit('ambiguous_projection', f) for f in ('F1', 'F2')}
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
