"""W93: W90's totalizer certificates without solver calls (W92's UP-guided trees).

Lemmas as W90: M(N, v) = (-R_N[v] v r_N[v]) bottom-up, then the empty
clause. Each is emitted by W92's emitter: try the clause; if unit
propagation (the verifier's RUP engine on the hole's problem plus the lines
so far) does not imply it, branch on the children's encoding registers
r_A, r_B, emit both children and then the clause. No solver call.
k = 2, 3; n = 8 .. 128; standalone verifier; compared with W90 and W43.

Run from the repository root: python3 -m experiments.claude_w93_totalizer_up_tree
Written by Opus (Claude Opus 5.5) for todo.md task W93.
"""
import json
from pathlib import Path
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w89_adder_tree_counter as W89
import experiments.claude_w90_totalizer_tree_counter as W90
import experiments.claude_w92_adder_up_tree as W92

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w93-totalizer-up-tree')


def proof(vs, local, enc_regs, k):
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize(local + VC.tree_at_least(list(vs), c, top)))
    R = W89.tree_registers(list(vs), c, top)

    def walk(lo, hi):
        if hi - lo == 1:
            return
        mid = lo + (hi - lo) // 2
        walk(lo, mid)
        walk(mid, hi)
        bits = list(enc_regs[(lo, mid)]) + list(enc_regs[(mid, hi)])
        for v in range(1, len(R[(lo, hi)]) + 1):
            em.tree([-R[(lo, hi)][v - 1], enc_regs[(lo, hi)][v - 1]], bits)
    walk(0, len(vs))
    em.tree([], [])
    return em.lines


def certificate(n, k):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, regs = W90.totalizer_tree(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], regs))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V62.wphp(k, n, False, 'totalizer')]
    vs0, local0, regs0 = holes[0]
    t0 = time.process_time()
    pr = proof(vs0, local0, regs0, k)
    build = time.process_time() - t0
    hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=pr)]
    hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), build


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w90 = {(r['k'], r['n']): r for r in json.loads(Path('experiments/results/w90-totalizer-tree-counter/run.json').read_text())['rows']}
    rows = []
    for k in (2, 3):
        for n in (8, 16, 32, 64, 128):
            raw, cert, build = certificate(n, k)
            name = f'totalizer_{k}_{n}'
            V100.write(d, name, raw, cert)
            p = w90.get((k, n), {})
            rows.append(dict(k=k, n=n, m=k * n + 1, proof_lines=len(cert['holes'][0]['proof']), build_cpu=round(build, 2),
                             w90_lines=p.get('proof_lines'), w43_lines=p.get('w43_lines'), cert=name))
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
