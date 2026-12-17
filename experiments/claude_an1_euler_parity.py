"""AN1: all-size proof for AM10's Eulerian parity certificate -- graceful labellings of every graph with all degrees even
and q = 1, 2 mod 4 edges are refuted; size in closed form except the Euler accumulation (bounded by the widths of its
running odd-degree sets).
Graphs (all degrees even, q = 1, 2 mod 4): cycles C5, C6, C9, C10; K5 (q = 10), K7 (q = 21); friendship graphs F_k
(k triangles sharing a vertex; q = 3k) for k = 2, 3, 6, 7; two cycles sharing one vertex: C5.C4 (q = 9), C7.C3 (q = 10).
Formula (labels 0..q, m = ceil(q / 2) odd labels in 1..q), from AL1 with n replaced by q for the label structure:
  edge     q (m (q + 5) + 4)
  rows     q (2 + m (m - 1) / 2 + 4 (m - 1))
  columns  m (4 + q (q - 1) / 2 + 4 (q - 1))
  grid     48 (q - 1)(m - 1) - 14 (m - 1) + 6 (q - 1) + 2
  close    2
  euler    graph- and edge-order dependent: one XOR fact of width |T_k| + 1 per edge (T_k = vertices of odd degree after
           k edges), each with at most 2^(|T_k|) clauses and a 3-variable split tree -- reported, with its bound.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an1_euler_parity
Written by Opus (Claude Opus 5.5) for todo.md task AN1.
"""
from itertools import combinations
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13   # noqa: E402

OUT = Path('experiments/results/an1-euler-parity')


def graphs():
    cyc = lambda n: (n, [(i, (i + 1) % n) for i in range(n)])
    out = {f'C{n}': cyc(n) for n in (5, 6, 9, 10)}
    out['K5'] = (5, list(combinations(range(5), 2)))
    out['K7'] = (7, list(combinations(range(7), 2)))
    for k in (2, 3, 6, 7):
        E = []
        for t in range(k):
            a, b = 1 + 2 * t, 2 + 2 * t
            E += [(0, a), (a, b), (b, 0)]
        out[f'F{k}'] = (1 + 2 * k, E)

    def two(a, b):
        E = [(i, (i + 1) % a) for i in range(a)]
        prev = 0
        for j in range(1, b):
            E.append((prev, a + j - 1))
            prev = a + j - 1
        E.append((prev, 0))
        return a + b - 1, E
    out['C5.C4'] = two(5, 4)
    out['C7.C3'] = two(7, 3)
    return out


def formula(q):
    m = (q + 1) // 2
    return dict(edge=q * (m * (q + 5) + 4), rows=q * (2 + m * (m - 1) // 2 + 4 * (m - 1)),
                columns=m * (4 + q * (q - 1) // 2 + 4 * (q - 1)), grid=48 * (q - 1) * (m - 1) - 14 * (m - 1) + 6 * (q - 1) + 2, close=2)


def main():
    import experiments.claude_am10_graceful_complete as AM10
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, (nv, E) in graphs().items():
        q = len(E)
        deg = [0] * nv
        for u, v in E:
            deg[u] += 1
            deg[v] += 1
        assert all(d % 2 == 0 for d in deg) and q % 4 in (1, 2), name
        t0 = time.process_time()
        cnf, B = AM10.parity_certificate(nv, E)
        t1 = time.process_time()
        ok, why = V13.check_extended([tuple(c) for c in cnf], dict(defs=B.defs, proof=B.proof))
        t2 = time.process_time()
        f = formula(q)
        parts = dict(B.count)
        T, widths = set(), []
        for u, v in E:
            T ^= {u, v}
            widths.append(len(T))
        r = dict(graph=name, vertices=nv, edges=q, clauses=len(cnf), defs=len(B.defs), lines=len(B.proof), parts=parts,
                 formula=f, formula_matches=all(parts.get(k, 0) == v for k, v in f.items()),
                 euler_lines=parts.get('euler', 0), max_odd_set=max(widths), build_cpu=round(t1 - t0, 2), check_cpu=round(t2 - t1, 2),
                 verified=ok, reason=why)
        rows.append(r)
        print(json.dumps({k: v for k, v in r.items() if k not in ('parts', 'formula')}), flush=True)
    s = dict(load=os.getloadavg(), graphs=len(rows), verified=sum(r['verified'] for r in rows), formula_matches=sum(r['formula_matches'] for r in rows), rows=rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(s['verified'], s['formula_matches'], len(rows))


if __name__ == '__main__':
    main()
