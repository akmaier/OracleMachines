"""W72: held-out at-most-k encodings for W69 (sorting and selection networks).

Encodings never used before in this repository:
  sorting    Batcher's odd-even merge sort over the m hole literals
             (inputs padded with constant false to a power of two;
             comparators with a constant input are simplified away); each
             comparator (a, b) -> (hi, lo) in the half (upward) encoding
             (-a v hi), (-b v hi), (-a v -b v lo); the unit (-y_{k+1}) on
             the (k+1)-th largest output.
  selection  the same network pruned to the comparators from which the
             top k + 1 outputs are reachable (a selection network; the
             other comparators cannot influence y_1 .. y_{k+1}).
Both are correct at-most-k encodings (the half encoding computes an upper
bound of the sorted outputs by unit propagation). Per k = 2, 3 and
n = 8 .. 32 (m = kn + 1): UP-k-exclusivity (all k-subsets for n <= 16, a
2,000-subset sample above), W69's certificate (standalone verifier), the
capacity route (V81) and CDCL (V89) at 10 CPU s.

Run from the repository root: python3 -m experiments.claude_w72_network_amk
Written by Opus (Claude Opus 5.5) for todo.md task W72.
"""
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w69_up_k_exclusive as W69

OUT = Path('experiments/results/w72-network-amk')


def oddeven_comparators(n):
    """Batcher's odd-even merge sort on n = 2^p wires: list of (i, j), i < j, wire j gets the larger value."""
    out = []

    def merge(lo, size, r):
        step = r * 2
        if step < size:
            merge(lo, size, step)
            merge(lo + r, size, step)
            for i in range(lo + r, lo + size - r, step):
                out.append((i, i + r))
        else:
            out.append((lo, lo + r))

    def sort(lo, size):
        if size > 1:
            half = size // 2
            sort(lo, half)
            sort(lo + half, half)
            merge(lo, size, 1)
    sort(0, n)
    return out


def network(vs, k, fresh, prune):
    m = len(vs)
    size = 1
    while size < m:
        size *= 2
    comps = oddeven_comparators(size)
    if prune:                                  # keep comparators that can reach the top k + 1 wires
        need = set(range(size - k - 1, size))
        keep = []
        for i, j in reversed(comps):
            if i in need or j in need:
                keep.append((i, j))
                need |= {i, j}
        comps = keep[::-1]
    wire = list(vs) + [None] * (size - m)      # None = constant false
    out = []
    for i, j in comps:
        a, b = wire[i], wire[j]
        if a is None and b is None:
            continue
        if a is None or b is None:             # max(x, false) = x, min = false
            wire[i], wire[j] = None, a if b is None else b
            continue
        hi, lo = fresh(), fresh()
        out += [(-a, hi), (-b, hi), (-a, -b, lo)]
        wire[i], wire[j] = lo, hi
    top = wire[size - k - 1]                   # the (k+1)-th largest output
    if top is not None:
        out.append((-top,))
    return out


ENC = dict(sorting=lambda vs, k, fresh: network(vs, k, fresh, False),
           selection=lambda vs, k, fresh: network(vs, k, fresh, True))


def php(k, n, enc):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = [([x(i, j) for i in range(m)], None) for j in range(n)]
    holes = [(vs, [list(c) for c in ENC[enc](vs, k, fresh)]) for vs, _ in holes]
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local in holes for c in local]
    return raw, pigeons, holes


def certificate(k, n, enc):
    raw, pigeons, holes = php(k, n, enc)
    vs0, local0 = holes[0]
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=W69.proof(vs0, local0, k))]
    hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), holes


def correct_amk(vs, local, k, trials=300, seed=72):
    """Sanity: random assignments with k true are consistent under UP, with k + 1 true a conflict."""
    import random
    rng = random.Random(seed)
    for _ in range(trials):
        S = rng.sample(vs, k + 1)
        if W69.up(local, S) is not None:
            return False
    return True


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows = []
    for enc in ENC:
        for k in (2, 3):
            for n in (8, 16, 32):
                raw, cert, holes = certificate(k, n, enc)
                vs0, local0 = holes[0]
                name = f'{enc}_{k}_{n}'
                V100.write(d, name, raw, cert)
                row = dict(encoding=enc, k=k, n=n, m=k * n + 1, clauses=len(raw), local_clauses=len(local0),
                           up_k_exclusive=W69.k_exclusive(vs0, local0, k, sample=None if n <= 16 else 2000),
                           k_plus_1_refuted_by_up=correct_amk(vs0, local0, k),
                           proof_lines=len(cert['holes'][0]['proof']), predicted_lines=W69.predicted(k, k * n + 1),
                           cert=name)
                for tag, r in (('capacity', V81.route), ('cdcl', V89.route)):
                    t = V89.safe_trial(raw, False, r)
                    row[tag] = t['answer'] is not None
                    row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                    row[f'{tag}_wrong'] = t['answer'] is True
                rows.append(row)
                print(json.dumps(row), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver[r['cert']]
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
