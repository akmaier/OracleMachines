"""AE7: AD3's tree proof inside the capacity route on X253's wphp__totalizer_3_116 (X75-transformed: variables
permuted, signs flipped, clauses shuffled), hole recovery included -- within 10 s?

Route:
  parse      verify_model.read_dimacs
  holes      X60.holes_of (pigeon family + per-hole literals and local clauses)
  trees      per hole, the totalizer tree recovered from its local clauses (signs unknown; meaning-literals tracked):
             a node's first register is the other literal of the unique binary clause (-x v h) of each child's first
             register x; two current roots with the same h are siblings; the parent's registers r_t come from the
             binary clauses (-a_t v h) / (-b_t v h) and, beyond both children's sizes, from the ternary clauses
             (-a_i v -b_j v h); children ordered smaller-first (the encoding's xs[:len // 2] split); the in-order leaves
             are the hole's literal order
  proof      AD3.proof on the recovered tree (counter 'tree' built by v4 from that literal order), carrier = hole 0;
             the other holes reference it (signed, v4's canon_signed) with their local clauses listed in recovered-tree
             order (canon_signed numbers auxiliaries by first occurrence, so the shuffled source order would differ per
             hole); if v4 rejects a reference, every hole gets its own proof
  check      verifier v4 on the original bytes (separately timed)
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae7_totalizer_route X253WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task AE7.
"""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/ae7-totalizer-route')
K = 3


def recover_tree(lits, local, k):
    bins = defaultdict(set)                      # literal x -> {h : (-x v h) in local}
    tern = {}
    for c in local:
        if len(c) == 2:
            a, b = c
            bins[-a].add(b)
            bins[-b].add(a)
        elif len(c) == 3:
            for i in range(3):
                x, y = -c[i], -c[(i + 1) % 3]
                tern[frozenset((x, y))] = tern.get(frozenset((x, y)), set()) | {c[(i + 2) % 3]}
    roots = [dict(leaf=l, regs=[l], size=1) for l in lits]
    while len(roots) > 1:
        by_parent = defaultdict(list)
        for i, R in enumerate(roots):
            hs = [h for h in bins.get(R['regs'][0], ()) if all(h not in S['regs'] for S in roots)]
            if len(hs) != 1:
                continue
            by_parent[hs[0]].append(i)
        pairs = [v for v in by_parent.values() if len(v) == 2]
        if not pairs:
            return None
        used = set()
        new = []
        for i, j in pairs:
            A, B = roots[i], roots[j]
            if A['size'] > B['size']:
                A, B = B, A
            a, b = A['regs'], B['regs']
            m = min(len(a) + len(b), k + 1)
            regs = []
            for t in range(1, m + 1):
                h = None
                if t <= len(a):
                    cand = bins.get(a[t - 1], set())
                    if t <= len(b):
                        cand = cand & bins.get(b[t - 1], set())
                    h = next(iter(cand)) if len(cand) == 1 else None
                elif t <= len(b):
                    cand = bins.get(b[t - 1], set())
                    h = next(iter(cand)) if len(cand) == 1 else None
                else:
                    cand = tern.get(frozenset((a[len(a) - 1], b[t - len(a) - 1])), set())
                    h = next(iter(cand)) if len(cand) == 1 else None
                if h is None:
                    return None
                regs.append(h)
            new.append(dict(A=A, B=B, regs=regs, size=A['size'] + B['size']))
            used |= {i, j}
        roots = [R for i, R in enumerate(roots) if i not in used] + new
    root = roots[0]
    order = []

    def walk(N):
        if 'leaf' in N:
            order.append(N['leaf'])
        else:
            walk(N['A'])
            walk(N['B'])
    walk(root)
    return root, order


def tree_order(root, local):
    """Local clauses (and the literals inside each) sorted by the recovered tree positions of their variables (leaf
    index or (post-order node, t)),
    so that holes with the same tree get the same canonical form under v4's canon_signed (which numbers auxiliaries
    by first occurrence in the listed order)."""
    pos = {}
    cnt = [0, 0]

    def walk(N):
        if 'leaf' in N:
            pos[abs(N['leaf'])] = (0, cnt[0], 0)
            cnt[0] += 1
            return
        walk(N['A'])
        walk(N['B'])
        for t, r in enumerate(N['regs']):
            pos[abs(r)] = (1, cnt[1], t)
        cnt[1] += 1
    walk(root)
    cl = [sorted(c, key=lambda l: pos[abs(l)]) for c in local]        # literal order inside a clause matters too
    return sorted(cl, key=lambda c: [pos[abs(l)] for l in c])


def balanced_ok(N):
    """The recovered tree splits as the encoding does: left size == size // 2 at every node."""
    if 'leaf' in N:
        return True
    return N['A']['size'] == N['size'] // 2 and balanced_ok(N['A']) and balanced_ok(N['B'])


def main(x253work, work):
    import experiments.claude_ad3_totalizer_tree as AD3
    import experiments.claude_x60_shape_classes as X60
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    p = Path(x253work) / 'src' / 'wphp__totalizer_3_116.cnf'
    st = {}
    load0 = os.getloadavg()
    t0 = time.process_time()
    raw = p.read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    st['parse'] = round(time.process_time() - t0, 3)
    t = time.process_time()
    fam, holes = X60.holes_of(cnf)
    st['holes'] = round(time.process_time() - t, 3)
    t = time.process_time()
    trees = []
    for h in holes:
        r = recover_tree(list(h['lits']), [tuple(c) for c in h['local']], K)
        if r is None or not balanced_ok(r[0]):
            trees.append(None)
        else:
            trees.append(r)
    st['trees'] = round(time.process_time() - t, 3)
    st['trees_recovered'] = sum(x is not None for x in trees)
    if not all(trees):
        st['result'] = 'tree recovery failed'
    else:
        t = time.process_time()
        root0, order0 = trees[0]
        loc0 = [list(c) for c in tree_order(root0, holes[0]['local'])]
        top0 = max([abs(l) for c in loc0 for l in c] + [abs(l) for l in order0])
        pf, _ = AD3.proof(order0, root0, K, top0)
        out = [dict(lits=order0, c=K, local=loc0, counter='tree', proof=pf)]
        for (root, order), h in zip(trees[1:], holes[1:]):
            out.append(dict(lits=order, c=K, local=[list(c) for c in tree_order(root, h['local'])], counter='tree', ref=0, signed=True))
        st['proof'] = round(time.process_time() - t, 3)
        st['proof_lines'] = len(pf)
        st['route_cpu'] = round(st['parse'] + st['holes'] + st['trees'] + st['proof'], 3)
        nm = 'wphp__totalizer_3_116'
        (d / f'{nm}.cnf').write_bytes(raw)
        cp = d / f'{nm}.cert.json'
        cp.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                      pigeons=[list(x) for x in fam], holes=out)))
        t = time.process_time()
        ok, why = V4.verify(cp)
        st['verify'] = round(time.process_time() - t, 3)
        st['v4'] = 'ok' if ok else f'rejected {why}'
        if not ok:                                         # fall back: every hole its own proof
            t = time.process_time()
            for i, ((root, order), h) in enumerate(zip(trees, holes)):
                loc = [list(c) for c in h['local']]
                top = max([abs(l) for c in loc for l in c] + [abs(l) for l in order])
                out[i] = dict(lits=order, c=K, local=loc, counter='tree', proof=AD3.proof(order, root, K, top)[0])
            st['proof_all'] = round(time.process_time() - t, 3)
            cp.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                          pigeons=[list(x) for x in fam], holes=out)))
            t = time.process_time()
            ok, why = V4.verify(cp)
            st['verify_all'] = round(time.process_time() - t, 3)
            st['v4_all'] = 'ok' if ok else f'rejected {why}'
        for q in d.glob(f'{nm}.*'):
            q.unlink()
    st['load'] = [load0, os.getloadavg()]
    (OUT / 'run.json').write_text(json.dumps(st, indent=1))
    print(json.dumps(st, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
