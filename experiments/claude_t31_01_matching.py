"""T31-01: independent audit of the fixed-layout matching theorem (December 31 morning review, Section 1).

Domain: boundary x = 1, private positions 2, 3, 4 with positive source units, the boundary unit (beta), and a core of at
most two signed nonunits of width >= 2 on {1, 2, 3, 4} (mixed signs allowed; each nonunit satisfied by x = beta and
the positive private units), up to permutations of the private positions. Positions not in the core are isolates.
A target placement reverses the units on a nonempty set T of private positions and keeps every other record.

  * layouts, exhaustively (written here, independent of the review's checkers): for every block of records, every
    permitted exposure and every T, the node is bad for T when the table classes (N29-09 `cid` of the K28 `tab`) of
    the source block and the reversed block differ. A dynamic programme over all trees (binary joins, leaves of at
    most L records) collects the sets of T killed somewhere in one tree; local exposure (shared positions plus any
    own ones) and strict visibility (additionally a parent's exposure lies in the union of its children's). For every
    family F of targets the quantified claim holds iff no tree kills all of F;
  * the criterion: P = private positions all of whose nonunit occurrences are positive (isolates included); the claim
    holds iff for every matching M between nonunits and incident positions of P some T in F has T within P and
    disjoint from the matched positions. Compared with the layouts for every family F (127 per core), at both signs,
    L = 1 and L = 2 (ties inside a leaf), both visibility rules, and with no attachment or an attachment
    (-x v z), (z) or (x v z), (z) sharing only x (attachments at L = 1 on the cores with at most one nonunit);
  * the single common obstruction: whenever the criterion fails, the review's binary branch layout (full support
    exposures in the branches, empty root, boundary unit and attachment outside) is built and every T in F must change
    the number of successful total inputs at some node (counted by a separate propagation written here);
  * transfers between types: a type is a core with positive units at sign +1; B is reachable from A when the family
    {T : A reversed on T is signed-isomorphic to B} satisfies the criterion. Mutual transfer must coincide with signed
    isomorphism, and every nontrivial transfer must strictly lower the number of nonunit literal occurrences agreeing
    with the units.

Writes experiments/results/t31-01-matching/matching.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/t31-01-matching'
PRIV = (2, 3, 4)
FLIPS = [frozenset(s) for k in (1, 2, 3) for s in itertools.combinations(PRIV, k)]
ATTACH = {'none': [], 'neg': [(-1, 5), (5,)], 'pos': [(1, 5), (5,)]}


def nonunits(beta):
    out = []
    for w in (2, 3, 4):
        for S in itertools.combinations((1, 2, 3, 4), w):
            for sg in itertools.product((1, -1), repeat=w):
                c = tuple(sorted((s * v for s, v in zip(sg, S)), key=abs))
                if any(l > 1 or l == beta for l in c):
                    out.append(c)
    return out


def rename(core, perm, signs=None):
    signs = signs or {}
    out = []
    for c in core:
        d = []
        for l in c:
            v = abs(l)
            if v == 1:
                d.append(l)
            else:
                d.append((1 if l > 0 else -1) * signs.get(v, 1) * perm[v])
        out.append(tuple(sorted(d, key=abs)))
    return tuple(sorted(out))


PERMS = [dict(zip(PRIV, p)) for p in itertools.permutations(PRIV)]


def cores(beta):
    nu = nonunits(beta)
    seen, out = set(), []
    for k in (0, 1, 2):
        for G in itertools.combinations(nu, k):
            key = min(rename(G, p) for p in PERMS)
            if key not in seen:
                seen.add(key)
                out.append(list(key))
    return out


def records(core, beta, att, T=frozenset()):
    return sorted(set(list(core) + [(beta,)] + [((-p,) if p in T else (p,)) for p in PRIV] + list(att)))


def unit_index(R):
    return {p: R.index((p,)) for p in PRIV}


def layouts(core, beta, att, L, strict):
    """Maximal sets (bitmasks over FLIPS) of targets killed in one tree on all records."""
    R = records(core, beta, att)
    n = len(R)
    ui = unit_index(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    slots = []
    for T in FLIPS:
        slots.append([((-c[0],) if len(c) == 1 and c[0] in T else c) for c in R])
    bad, sh_of = {}, {}
    for mask in range(1, 1 << n):
        ins = [i for i in range(n) if mask >> i & 1]
        sup = frozenset().union(*(V[i] for i in ins))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        sh, extra = sup & out, sorted(sup - out)
        sh_of[mask] = sh
        lst = []
        for k in range(len(extra) + 1):
            for add in itertools.combinations(extra, k):
                xs = sorted(sh | set(add))
                src = cid(tab([R[i] for i in ins], xs), xs)
                b = 0
                for j, T in enumerate(FLIPS):
                    if any(mask >> ui[p] & 1 for p in T):
                        if cid(tab([slots[j][i] for i in ins], xs), xs) != src:
                            b |= 1 << j
                lst.append((frozenset(xs), b))
        bad[mask] = lst

    def maximal(states):
        # states: set of (exposure or None, killed); keep maximal killed per exposure
        by = {}
        for e, k in states:
            by.setdefault(e, set()).add(k)
        res = set()
        for e, ks in by.items():
            ks = sorted(ks, key=lambda v: -bin(v).count('1'))
            keep = []
            for v in ks:
                if not any(v | w == w for w in keep):
                    keep.append(v)
            res |= {(e, v) for v in keep}
        return res

    res = {}
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        st = set()
        if bin(mask).count('1') <= L:
            for xs, b in bad[mask]:
                st.add((xs if strict else None, b))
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
    return sorted({k for _, k in res[full]})


def matchings(core, P):
    nus = [c for c in core]
    edges = [[abs(l) for l in c if abs(l) in P] for c in nus]
    out = set()

    def go(i, used):
        if i == len(nus):
            out.add(frozenset(used))
            return
        go(i + 1, used)
        for p in edges[i]:
            if p not in used:
                go(i + 1, used | {p})
    go(0, frozenset())
    return out


def P_of(core):
    return frozenset(p for p in PRIV if all(l > 0 for c in core for l in c if abs(l) == p))


def criterion(core, F):
    P = P_of(core)
    return all(any(T <= P and not (T & M) for T in F) for M in matchings(core, P))


def blocking_matching(core, F):
    P = P_of(core)
    nus = list(core)
    # a matching as clause -> position, meeting every T within P
    best = None

    def go(i, assign, used):
        nonlocal best
        if best is not None:
            return
        if i == len(nus):
            if not any(T <= P and not (T & used) for T in F):
                best = dict(assign)
            return
        go(i + 1, assign, used)
        for l in nus[i]:
            p = abs(l)
            if p in P and p not in used:
                assign[i] = p
                go(i + 1, assign, used | {p})
                del assign[i]
    go(0, {}, frozenset())
    return best


def propagate(clauses, lits):
    lits = set(lits)
    while True:
        ch = False
        for c in clauses:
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


def successes(block, xs):
    return sum(propagate(block, [s * v for s, v in zip(a, xs)]) for a in itertools.product((1, -1), repeat=len(xs)))


def branch_layout(core, beta, att, M):
    """Blocks (lists of records) of the review's layout, each with its exposure; source units positive."""
    nus = list(core)
    P = P_of(core)
    assigned = {i: [] for i in range(len(nus))}
    for p in PRIV:
        if p not in P:
            i = min(i for i, c in enumerate(nus) if -p in c)
            assigned[i].append(p)
    nodes, used = [], set()
    branches = []
    for i, c in enumerate(nus):
        blk = [c]
        nodes.append(list(blk))
        for p in assigned[i]:
            blk = blk + [(p,)]
            nodes.append(list(blk))
            used.add(p)
        if i in M:
            blk = blk + [(M[i],)]
            nodes.append(list(blk))
            used.add(M[i])
        branches.append(blk)
    top = []
    for b in branches:
        top = top + b
        nodes.append(list(top))
    for p in PRIV:
        if p not in used:
            top = top + [(p,)]
            nodes.append(list(top))
    for r in [(beta,)] + list(att):
        top = top + [r]
        nodes.append(list(top))
    out = []
    for i, blk in enumerate(nodes):
        root = i == len(nodes) - 1
        xs = [] if root else sorted({abs(l) for c in blk for l in c})
        out.append((blk, xs))
    return out


def obstruction_ok(core, beta, att, F):
    M = blocking_matching(core, F)
    lay = branch_layout(core, beta, att, M)
    for T in F:
        if not any(successes(blk, xs) != successes([((-c[0],) if len(c) == 1 and c[0] in T else c) for c in blk], xs)
                   for blk, xs in lay if xs):
            return False
    return True


def families():
    return [[FLIPS[j] for j in range(len(FLIPS)) if f >> j & 1] for f in range(1, 1 << len(FLIPS))]


def audit():
    fams = families()
    out, ok = {}, True
    for beta in (1, -1):
        allc = cores(beta)
        for L in (1, 2):
            for att in ('none', 'neg', 'pos'):
                if att != 'none' and L == 2:
                    continue
                cs = allc if att == 'none' else [c for c in allc if len(c) <= 1]
                for strict in (False, True):
                    agree = disagree = transfers = obstructions = obs_ok = 0
                    for core in cs:
                        killed = layouts(core, beta, ATTACH[att], L, strict)
                        for f, F in enumerate(fams, 1):
                            lay = not any((f & k) == f for k in killed)
                            cri = criterion(core, F)
                            agree += lay == cri
                            disagree += lay != cri
                            transfers += cri
                            if not cri:
                                obstructions += 1
                                if L == 1 and not strict:
                                    obs_ok += obstruction_ok(core, beta, ATTACH[att], F)
                    key = f'beta{beta}_L{L}_{att}_{"strict" if strict else "local"}'
                    out[key] = dict(cores=len(cs), comparisons=agree + disagree, agree=agree, transfers=transfers,
                                    obstructions=obstructions)
                    if L == 1 and not strict:
                        out[key]['single_layout_obstructions_checked'] = obs_ok
                        ok &= obs_ok == obstructions
                    ok &= disagree == 0
                    print(key, out[key], flush=True)
    return ok, out


def canon_type(R):
    best = None
    for perm in PERMS:
        for sg in itertools.product((1, -1), repeat=3):
            r = rename(R, perm, dict(zip(PRIV, sg)))
            best = r if best is None or r < best else best
    return best


def agreeing(core):
    return sum(1 for c in core for l in c if abs(l) > 1 and l > 0)


def mutual():
    beta = 1
    cs = cores(beta)
    types = {}
    for core in cs:
        R = records(core, beta, [])
        types.setdefault(canon_type(R), core)
    keys = sorted(types)
    reach = {}
    decrease_ok = True
    for a in keys:
        core = types[a]
        images = {}
        for T in FLIPS:
            images.setdefault(canon_type(records(core, beta, [], T)), []).append(T)
        for b in keys:
            if b == a:
                continue
            F = images.get(b, [])
            r = bool(F) and criterion(core, F)
            reach[(a, b)] = r
            if r:
                # target in positive orientation: count agreeing occurrences after orienting b's units positive
                decrease_ok &= agreeing(types[b]) < agreeing(core)
    mutual_pairs = sum(1 for a, b in itertools.combinations(keys, 2) if reach[(a, b)] and reach[(b, a)])
    return dict(types=len(keys), transfers=sum(reach.values()), mutual_nonisomorphic=mutual_pairs,
                strict_decrease=decrease_ok), mutual_pairs == 0 and decrease_ok


def main():
    ok, aud = audit()
    mut, mok = mutual()
    print(json.dumps(mut, sort_keys=True), flush=True)
    data = dict(layouts_vs_criterion=aud, transfers_between_types=mut)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'matching.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    ok &= mok
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
