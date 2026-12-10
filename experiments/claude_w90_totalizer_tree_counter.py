"""W90: W89's tree-counter scheme on V62's totalizer at-most-k.

V62's totalizer splits like the verifier's tree counter (xs[:len//2],
xs[len//2:]), so the trees align node by node. Encoding registers r_N[v]
(v = 1 .. min(size, k + 1)) have the clauses (a_i ^ b_j -> r_N[i + j]);
the root unit (-r_root[k + 1]). Verifier registers R_N[v] have
(-R_N[v] v A[i+1] v B[j+1]).
Lemmas, bottom-up: M(N, v) = (-R_N[v] v r_N[v]), derived by V89's CDCL on
N's gadget (N's encoding clauses -- those with a positive r_N literal --,
N's verifier clauses, the children's M lemmas; leaves need none: both
registers are the literal), lines extended by the lemma's literals.
Finish: the counter's unit R_root[k + 1], M(root, k + 1) and the encoding's
(-r_root[k + 1]) give the empty clause (RUP).
Compared with W43's explicit totalizer proof (sequential counter) and
W78's generic one. k = 2, 3; n = 8 .. 64; standalone verifier.
W72's sorting / selection networks have no tree to align with; they are
not attempted here (see the doc).

Run from the repository root: python3 -m experiments.claude_w90_totalizer_tree_counter
Written by Opus (Claude Opus 5.5) for todo.md task W90.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w89_adder_tree_counter as W89

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w90-totalizer-tree-counter')


def totalizer_tree(vs, k, fresh):
    """V62.enc_totalizer with its registers recorded per leaf range."""
    out, regs = [], {}

    def build(lo, hi):
        if hi - lo == 1:
            regs[(lo, hi)] = [vs[lo]]
            return regs[(lo, hi)]
        mid = lo + (hi - lo) // 2
        a, b = build(lo, mid), build(mid, hi)
        r = [fresh() for _ in range(min(len(a) + len(b), k + 1))]
        for i in range(len(a) + 1):
            for j in range(len(b) + 1):
                if 1 <= i + j <= len(r):
                    out.append(tuple(([-a[i - 1]] if i else []) + ([-b[j - 1]] if j else []) + [r[i + j - 1]]))
        regs[(lo, hi)] = r
        return r
    if len(vs) <= k:
        return [], regs
    r = build(0, len(vs))
    out.append((-r[k],))
    return out, regs


def proof(vs, local, enc_regs, k):
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    tot = [list(x) for x in VC.tree_at_least(list(vs), c, top)]
    R = W89.tree_registers(list(vs), c, top)
    lines, lemmas = [], {}

    def walk(lo, hi):
        if hi - lo == 1:
            return
        mid = lo + (hi - lo) // 2
        walk(lo, mid)
        walk(mid, hi)
        rset, Rset = set(enc_regs[(lo, hi)]), set(R[(lo, hi)])
        mine = [cl for cl in local if any(l > 0 and l in rset for l in cl)]
        vmine = [cl for cl in tot if cl[0] < 0 and -cl[0] in Rset]
        base = mine + vmine + lemmas.get((lo, mid), []) + lemmas.get((mid, hi), [])
        got = []
        for v in range(1, len(R[(lo, hi)]) + 1):
            lem = [-R[(lo, hi)][v - 1], enc_regs[(lo, hi)][v - 1]]
            lines.extend(W89.gadget(base + got, lem))
            got.append(lem)
        lemmas[(lo, hi)] = got
    walk(0, len(vs))
    lines.append([])
    return lines


def certificate(n, k):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, regs = totalizer_tree(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], regs))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V62.wphp(k, n, False, 'totalizer')]
    vs0, local0, regs0 = holes[0]
    hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=proof(vs0, local0, regs0, k))]
    hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    prev = {}
    for tag, path in (('w43', 'experiments/results/w43-totalizer-proof/run.json'),
                      ('w78', 'experiments/results/w78-short-up-k/run.json')):
        p = Path(path)
        if p.exists():
            for r in json.loads(p.read_text()).get('rows', []):
                if r.get('encoding', 'totalizer') == 'totalizer' and 'k' in r:
                    prev[(tag, r['k'], r['n'])] = r.get('proof_lines')
    rows = []
    for k in (2, 3):
        for n in (8, 16, 32, 64):
            raw, cert = certificate(n, k)
            name = f'totalizer_{k}_{n}'
            V100.write(d, name, raw, cert)
            rows.append(dict(k=k, n=n, m=k * n + 1, clauses=len(raw), proof_lines=len(cert['holes'][0]['proof']),
                             w43_lines=prev.get(('w43', k, n)), w78_lines=prev.get(('w78', k, n)), cert=name))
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
