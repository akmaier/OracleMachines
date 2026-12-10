"""W92: W89's adder certificates without solver calls (UP-guided resolution trees).

W89 derived each node lemma L(N, v, u) = (-R_N[v] v S_N != u) by CDCL on a
gadget. The derivation behind it: with R_N[v], S_N = u and child A's value
a fixed, unit propagation through the gates fixes B = u - a; the
totalizer clause of the split (a, v - 1 - a) and the children's lemmas
L(A, a + 1, a), L(B, v - a, u - a) then conflict. So a resolution tree over
A's bits (then B's, if needed) closes every branch by unit propagation.
Here that tree is built directly: for the target clause C and a partial
assignment sigma of the children's bits, emit C v not-sigma if it is
implied by unit propagation (the verifier's own RUP engine on the hole's
problem plus the lines so far); otherwise branch on the next bit, emit
both children, then C v not-sigma (RUP from the two). No solver call, no
search beyond unit propagation; branches close as early as UP allows.
The root: the empty clause, with the same branching over the root bits.
Compared with W89 (gadget CDCL): lines and build CPU; k = 1, 2, 3;
n = 8 .. 128; standalone verifier.

Run from the repository root: python3 -m experiments.claude_w92_adder_up_tree
Written by Opus (Claude Opus 5.5) for todo.md task W92.
"""
import json
from pathlib import Path
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w89_adder_tree_counter as W89

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w92-adder-up-tree')


class Emitter:
    def __init__(self, prob):
        self.e = VC.RUP(prob)
        self.lines = []

    def tree(self, target, bits):
        def rec(sigma):
            c = target + [-l for l in sigma]
            if self.e.implied(c):
                self.emit(c)
                return
            d = len(sigma)
            if d == len(bits):
                raise AssertionError(f'branch not closed by UP: {c[:10]}')
            rec(sigma + [bits[d]])
            rec(sigma + [-bits[d]])
            self.emit(c)
        rec([])

    def emit(self, c):
        assert self.e.implied(c), c[:10]
        self.e.add(c)
        self.lines.append(list(c))


def proof(vs, local, root, k):
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    prob = VC.normalize(local + VC.tree_at_least(list(vs), c, top))
    R = W89.tree_registers(list(vs), c, top)
    em = Emitter(prob)

    def walk(N, lo, hi):
        if 'leaf' in N:
            return
        mid = lo + (hi - lo) // 2
        walk(N['A'], lo, mid)
        walk(N['B'], mid, hi)
        S = N['out']
        bits = list(N['A']['out']) + list(N['B']['out'])
        r = R[(lo, hi)]
        for v in range(1, len(r) + 1):
            for u in range(min(v, 1 << len(S))):
                em.tree([-r[v - 1]] + [(-S[i] if (u >> i) & 1 else S[i]) for i in range(len(S))], bits)
    walk(root, 0, len(vs))
    em.tree([], list(root['out']))
    return em.lines


def certificate(n, k):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, root = W89.adder_tree_k(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], root))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V72.wphp(k, n, False, 'adder')]
    vs0, local0, root0 = holes[0]
    t0 = time.process_time()
    pr = proof(vs0, local0, root0, k)
    build = time.process_time() - t0
    hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=pr)]
    hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), build


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w89 = {(r['k'], r['n']): r for r in json.loads(Path('experiments/results/w89-adder-tree-counter/run.json').read_text())['rows']}
    rows = []
    for k in (1, 2, 3):
        for n in (8, 16, 32, 64, 128):
            raw, cert, build = certificate(n, k)
            name = f'adder_{k}_{n}'
            V100.write(d, name, raw, cert)
            rows.append(dict(k=k, n=n, m=k * n + 1, clauses=len(raw), proof_lines=len(cert['holes'][0]['proof']),
                             build_cpu=round(build, 2), w89_lines=w89.get((k, n), {}).get('proof_lines'), cert=name))
            print(json.dumps(rows[-1]), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver[r['cert']]
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
