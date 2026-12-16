"""AF11: AE7's totalizer route below 4 s. AE7's tree recovery rescanned every current root's register list per round
(`all(h not in S['regs'] for S in roots)`: quadratic in the hole size); here the same recovery keeps a set of the
current roots' registers and a map first-register -> root, so each round is linear. Same rule, same output (asserted
equal to AE7.recover_tree on every hole). The rest is AE7's route unchanged (X60 holes, AD3 proof on hole 0, tree-
ordered signed references, v4). Host load recorded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af11_fast_tree X253WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task AF11.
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

OUT = Path('experiments/results/af11-fast-tree')
K = 3


def recover_tree(lits, local, k):
    bins = defaultdict(set)
    tern = {}
    for c in local:
        if len(c) == 2:
            a, b = c
            bins[-a].add(b)
            bins[-b].add(a)
        elif len(c) == 3:
            for i in range(3):
                key = frozenset((-c[i], -c[(i + 1) % 3]))
                tern.setdefault(key, set()).add(c[(i + 2) % 3])
    roots = [dict(leaf=l, regs=[l], size=1) for l in lits]
    regset = set(lits)
    while len(roots) > 1:
        by_parent = defaultdict(list)
        for i, R in enumerate(roots):
            hs = [h for h in bins.get(R['regs'][0], ()) if h not in regset]
            if len(hs) == 1:
                by_parent[hs[0]].append(i)
        pairs = [v for v in by_parent.values() if len(v) == 2]
        if not pairs:
            return None
        used, new = set(), []
        for i, j in pairs:
            A, B = roots[i], roots[j]
            if A['size'] > B['size']:
                A, B = B, A
            a, b = A['regs'], B['regs']
            regs = []
            for t in range(1, min(len(a) + len(b), k + 1) + 1):
                if t <= len(a):
                    cand = bins.get(a[t - 1], set())
                    if t <= len(b):
                        cand = cand & bins.get(b[t - 1], set())
                elif t <= len(b):
                    cand = bins.get(b[t - 1], set())
                else:
                    cand = tern.get(frozenset((a[len(a) - 1], b[t - len(a) - 1])), set())
                if len(cand) != 1:
                    return None
                regs.append(next(iter(cand)))
            new.append(dict(A=A, B=B, regs=regs, size=A['size'] + B['size']))
            used |= {i, j}
        for i in used:
            regset -= set(roots[i]['regs'])
        for N in new:
            regset |= set(N['regs'])
        roots = [R for i, R in enumerate(roots) if i not in used] + new
    root = roots[0]
    order = []
    stack = [root]
    while stack:
        N = stack.pop()
        if 'leaf' in N:
            order.append(N['leaf'])
        else:
            stack.append(N['B'])
            stack.append(N['A'])
    return root, order


def main(x253work, work):
    import experiments.claude_ad3_totalizer_tree as AD3
    import experiments.claude_ae7_totalizer_route as AE7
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
    trees = [recover_tree(list(h['lits']), [tuple(c) for c in h['local']], K) for h in holes]
    st['trees'] = round(time.process_time() - t, 3)
    st['trees_recovered'] = sum(x is not None and AE7.balanced_ok(x[0]) for x in trees)
    t = time.process_time()
    root0, order0 = trees[0]
    loc0 = [list(c) for c in AE7.tree_order(root0, holes[0]['local'])]
    top0 = max([abs(l) for c in loc0 for l in c] + [abs(l) for l in order0])
    pf, _ = AD3.proof(order0, root0, K, top0)
    out = [dict(lits=order0, c=K, local=loc0, counter='tree', proof=pf)]
    for (root, order), h in zip(trees[1:], holes[1:]):
        out.append(dict(lits=order, c=K, local=[list(c) for c in AE7.tree_order(root, h['local'])], counter='tree', ref=0, signed=True))
    st['proof'] = round(time.process_time() - t, 3)
    st['route_cpu'] = round(st['parse'] + st['holes'] + st['trees'] + st['proof'], 3)
    t = time.process_time()                         # equivalence with AE7's recovery (outside the route's CPU)
    st['same_as_ae7'] = all((AE7.recover_tree(list(h['lits']), [tuple(c) for c in h['local']], K) or (None, None))[1] == tr[1]
                            for h, tr in zip(holes, trees))
    st['equivalence_check_cpu'] = round(time.process_time() - t, 3)
    nm = 'wphp__totalizer_3_116'
    (d / f'{nm}.cnf').write_bytes(raw)
    cp = d / f'{nm}.cert.json'
    cp.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                  pigeons=[list(x) for x in fam], holes=out)))
    t = time.process_time()
    ok, why = V4.verify(cp)
    st['verify'] = round(time.process_time() - t, 3)
    st['v4'] = 'ok' if ok else f'rejected {why}'
    for f in d.glob(f'{nm}.*'):
        f.unlink()
    st['load'] = [load0, os.getloadavg()]
    (OUT / 'run.json').write_text(json.dumps(st, indent=1))
    print(json.dumps(st, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
