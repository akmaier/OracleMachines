"""N29-09: is BI interchangeable with IP under local exposure at (L, D) = (1, 2)?

Fragments (morning notation, x = 1 the boundary, y = 2 private, all model units positive):
  BI = (x), (y), (x | y), (x | -y)     IP = (x), (y), (x | -y), (-x | y).
By the pinning lemma it suffices to compare b on single completed contexts K (positive units on their variables).

  * an exact decision of b = 1 (one class per arity, singleton leaves, binary joins, every local exposure), with
    classes identified by an explicit signed-bijection search instead of canonical forms; validated against the
    K28-03 search at cap 1 on 240 completed records (the first 40 N29-01 contexts with the six fragments of classes A
    and C), and on the separator K below;
  * the morning tests X, Z, A, M, Q, S, R under local exposure: BI and IP agree, with the published local values
    X 2, Z 1, Q 1, R 1;
  * witness trees with one class per arity for BI and IP on Q, recorded with all exposures;
  * the noon separator K (positive units on 1, 3, 4, 5; records (3,5), (3,4), (1,-4), (1,-5), (1,3,4,5)), checked
    independently: BI + K admits no tree with one class per arity under local exposure (this decision procedure and
    the K28-03 search both), hence none under strict visibility; IP + K admits one: the noon certificate tree is
    re-verified here (coverage, exposure contains the exterior-shared variables and lies in the support, strict
    visibility, one class per arity by signed-bijection search), and a local witness is found independently. The glued
    originals have unique models, so their spectra are {2} and {1}.

Writes experiments/results/n29-09-biip/biip.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_k28_01_single import options
from experiments.claude_k28_03_caps import dpc
from experiments.claude_l28_05_glue import models
from experiments.claude_n29_01_families import contexts, CLS, UNITS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'experiments/results/n29-09-biip'


def k28_one(R):
    """The K28-03 exact search at cap 1: is there a tree with one class per arity? (b <= 2 always holds.)"""
    R = sorted(set(map(tuple, R)))
    return bool(dpc(R, 1, options(R), 1, 2))
NOON = ROOT / 'experiments/results/cnf-opus-dec29-noon-review/counts.json'
K = [(3, 5), (3, 4), (1, -4), (1, -5), (1, 3, 4, 5)]
BI = [(1,), (2,), (1, 2), (1, -2)]
IP = [(1,), (2,), (1, -2), (-1, 2)]
MORNING = {'X': [], 'Z': [(1, 3)], 'A': [(1, 3, 4)], 'M': [(-1, 3, 4)], 'Q': [(1, 3, 4, 5, 6)],
           'S': [(1, 3, 4, 5), (1, -6)], 'R': [(1, -3, -4, -5), (-1, 6)]}
IDX = {}
def inputs(k):
    if k not in IDX:
        IDX[k] = list(itertools.product((-1, 0, 1), repeat=k))
    return IDX[k]

def equiv(t1, xs1, t2, xs2):
    k = len(xs1)
    if k != len(xs2): return False
    if k == 0: return t1 == t2
    pos2 = {a: i for i, a in enumerate(inputs(k))}
    ins = inputs(k)
    def img(a, perm, sg):
        b = [0] * k
        for i, s in enumerate(a):
            if s: b[perm[i]] = s * sg[i]
        return tuple(b)
    def lit(l, perm, sg):
        i = xs1.index(abs(l)); v = xs2[perm[i]]
        return (1 if l > 0 else -1) * sg[i] * v
    def ok(perm, sg, d):
        for a, out in zip(ins, t1):
            if any(a[i] for i in range(d, k)): continue
            o2 = t2[pos2[img(a, perm, sg)]]
            if (out is None) != (o2 is None): return False
            if out is None: continue
            if len(out) != len(o2): return False
            m = [l for l in out if xs1.index(abs(l)) < d]
            if not set(lit(l, perm, sg) for l in m) <= set(o2): return False
        return True
    def go(d, perm, sg, used):
        if d == k: return ok(perm, sg, k)
        for j in range(k):
            if j in used: continue
            for s in (1, -1):
                p2, s2 = perm + [j], sg + [s]
                if ok(p2 + [0] * (k - d - 1), s2 + [1] * (k - d - 1), d + 1) and go(d + 1, p2, s2, used | {j}):
                    return True
        return False
    return go(0, [], [], frozenset())

REG = {}
def cid(t, xs):
    k = len(xs)
    key = (k, sum(o is None for o in t), tuple(sorted(len(o) for o in t if o is not None)))
    reps = REG.setdefault(key, [])
    for i, (t2, xs2) in enumerate(reps):
        if equiv(t, xs, t2, xs2): return (key, i)
    reps.append((t, xs)); return (key, len(reps) - 1)

def one_table(R):
    R = sorted(set(map(tuple, R))); n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    opt = {}
    for mask in range(1, 1 << n):
        ins = [i for i in range(n) if mask >> i & 1]
        sup = frozenset().union(*(V[i] for i in ins))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        sh, extra = sup & out, sorted(sup - out)
        s = set()
        for k in range(len(extra) + 1):
            for add in itertools.combinations(extra, k):
                xs = sorted(sh | set(add))
                s.add((len(xs), cid(tab([R[i] for i in ins], xs), xs)))
        opt[mask] = s
    res = {}
    def okst(st):
        d = {}
        for a, c in st:
            if d.setdefault(a, c) != c: return False
        return True
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        if mask & (mask - 1) == 0:
            res[mask] = {frozenset([c]) for c in opt[mask]}; continue
        low, sub, cand = mask & -mask, (mask - 1) & mask, set()
        while sub:
            if sub & low:
                for a in res[sub]:
                    for b in res[mask ^ sub]:
                        u = a | b
                        if okst(u):
                            for c in opt[mask]:
                                if okst(u | {c}): cand.add(u | {c})
            sub = (sub - 1) & mask
        mn = []
        for s in sorted(cand, key=len):
            if not any(t <= s for t in mn): mn.append(s)
        res[mask] = set(mn)
    return bool(res[full])

def witness(R):
    """One tree with one class per arity: nested (records, exposure, children)."""
    R = sorted(set(map(tuple, R))); n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    opt = {}
    for mask in range(1, 1 << n):
        ins = [i for i in range(n) if mask >> i & 1]
        sup = frozenset().union(*(V[i] for i in ins))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        sh, extra = sup & out, sorted(sup - out)
        s = {}
        for k in range(len(extra) + 1):
            for add in itertools.combinations(extra, k):
                xs = sorted(sh | set(add))
                s.setdefault((len(xs), cid(tab([R[i] for i in ins], xs), xs)), xs)
        opt[mask] = s
    def okst(st):
        d = {}
        for a, c in st:
            if d.setdefault(a, c) != c: return False
        return True
    res, back = {}, {}
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        if mask & (mask - 1) == 0:
            res[mask] = set()
            for c in opt[mask]:
                st = frozenset([c]); res[mask].add(st); back[mask, st] = (None, None, None, c)
            continue
        low, sub, cand = mask & -mask, (mask - 1) & mask, {}
        while sub:
            if sub & low:
                for a in res[sub]:
                    for b in res[mask ^ sub]:
                        u = a | b
                        if okst(u):
                            for c in opt[mask]:
                                if okst(u | {c}): cand.setdefault(u | {c}, (sub, a, b, c))
            sub = (sub - 1) & mask
        mn = []
        for s in sorted(cand, key=len):
            if not any(t <= s for t in mn): mn.append(s)
        res[mask] = set(mn)
        for s in mn: back[mask, s] = cand[s]
    if not res[full]: return None
    def build(mask, st):
        sub, a, b, c = back[mask, st]
        E = opt[mask][c]
        if sub is None: return (R[mask.bit_length() - 1], E)
        return (build(sub, a), build(mask ^ sub, b), E)
    return build(full, next(iter(res[full])))


def completed_context(G):
    vs = sorted({abs(l) for c in G for l in c} | {1})
    return [(v,) for v in vs] + list(G)


def tree_rows(t, out, d=0):
    if len(t) == 2:
        out.append(dict(depth=d, leaf=list(t[0]), exposed=list(t[1])))
    else:
        out.append(dict(depth=d, exposed=list(t[2])))
        tree_rows(t[0], out, d + 1)
        tree_rows(t[1], out, d + 1)
    return out


def verify_cert(rows, tree):
    """Independent check of a nested certificate [left, right, exposure] with 1-based record indices at leaves."""
    rows = [tuple(r) for r in rows]
    var = lambda rs: {abs(l) for c in rs for l in c}
    used, nodes = [], []

    def visit(t):
        if isinstance(t, int):
            r = rows[t - 1]
            used.append(r)
            E = sorted(var([r]))
            nodes.append(([r], E, []))
            return [r], E
        (ra, ea), (rb, eb) = visit(t[0]), visit(t[1])
        E = sorted(int(ch) for ch in t[2])
        nodes.append((ra + rb, E, [ea, eb]))
        return ra + rb, E
    visit(tree)
    legal = strict = True
    classes = {}
    for recs, E, kids in nodes:
        rest = [r for r in rows if r not in recs]
        legal &= var(recs) & var(rest) <= set(E) <= var(recs)
        if kids:
            strict &= set(E) <= set(kids[0]) | set(kids[1])
        c = cid(tab(recs, E), E)
        classes.setdefault(len(E), set()).add(c)
    return dict(nodes=len(nodes), covers=sorted(used) == sorted(rows), legal=legal, strict=strict,
                one_class_per_arity=all(len(v) == 1 for v in classes.values()))


def separator():
    H = completed_context(K)
    bi, ip = H + BI, H + IP
    cert = json.loads(NOON.read_text())['IP']
    rows = [tuple(r) for r in cert['rows']]
    ver = verify_cert(rows, cert['upper']['tree'])
    ver['rows_match'] = sorted(rows) == sorted(set(ip))
    frag_bi = [(1,), (2,), (1, 2), (1, -2)]
    frag_ip = [(1,), (2,), (1, -2), (-1, 2)]
    ctx = [(v,) for v in (3, 4, 5)] + K
    out = dict(BI_local_one_table=one_table(bi), BI_k28_one=k28_one(bi), IP_local_one_table=one_table(ip), IP_k28_one=k28_one(ip),
               noon_tree=ver, IP_local_witness=tree_rows(witness(ip), []),
               glued_models=dict(BI=len(list(models(frag_bi + ctx))), IP=len(list(models(frag_ip + ctx)))))
    out['ok'] = (not out['BI_local_one_table'] and not out['BI_k28_one'] and out['IP_local_one_table']
                 and out['IP_k28_one'] and all(ver.values()) and out['glued_models'] == dict(BI=1, IP=1))
    return out


def main():
    cases = mism = 0
    for G in contexts()[:40]:
        for R in list(CLS['A'].values()) + list(CLS['C'].values()):
            rec = R + UNITS + G
            cases += 1
            mism += one_table(rec) != k28_one(rec)
    morning = {}
    for k, G in MORNING.items():
        H = completed_context(G)
        r = [one_table(H + BI), one_table(H + IP)]
        morning[k] = dict(BI=1 if r[0] else 2, IP=1 if r[1] else 2)
    H = completed_context(MORNING['Q'])
    wit = {'BI': tree_rows(witness(H + BI), []), 'IP': tree_rows(witness(H + IP), [])}
    sep = separator()
    out = dict(validation=dict(cases=cases, mismatches=mism), morning=morning, witnesses_Q=wit,
               separator_K=sep)
    print(json.dumps(dict(validation=out['validation'], morning=morning,
                          K={k: v for k, v in sep.items() if k != 'IP_local_witness'})), flush=True)
    published = {'X': 2, 'Z': 1, 'Q': 1, 'R': 1}
    ok = mism == 0 and all(v['BI'] == v['IP'] for v in morning.values())
    ok &= all(morning[k]['BI'] == morning[k]['IP'] == v for k, v in published.items())
    ok &= sep['ok']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'biip.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
