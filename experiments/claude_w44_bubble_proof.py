"""W44 (part 1): explicit certificates for weak PHP under the bubble encoding.

V72's bubble at-most-k over x_0..x_{n-1}: k + 1 bubble passes; a comparator
on (a, b) creates mx, mn with the upward clauses (-a v mx), (-b v mx),
(-a v -b v mn) and places mn at the lower, mx at the upper position; the
encoder ends with the unit (-cur[n-1-k]). In the minimal model a wire is the
OR / AND of its inputs, so pass p's running-maximum wire after step i is
'at least p + 1 of x_0 .. x_{i+p+1}' -- the role Sinz's register plays.
Lemma family (as W42, with the matching wire in place of s[i][l]):
  L(i, l) = (-t[i][l] v W(i, l))   W(i, l) = the wire computing
                                    [sum_{j <= i} x_j >= l + 1], l < k
  M(i)    = (-t[i][k])
  empty clause
W(i, l) is found by matching each wire's minimal-model function against the
targets on 400 random inputs plus all inputs of weight <= k + 1 at the
prefix boundaries (a construction heuristic only: every certificate is then
checked by the standalone verifier, so a wrong match can only make the
check fail, never pass).

Run from the repository root: python3 -m experiments.claude_w44_bubble_proof
Written by Opus (Claude Opus 5.5) for todo.md task W44.
"""
import json
from pathlib import Path
import random

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v100_emit_parity as V100

OUT = Path('experiments/results/w44-bubble-proof')
STRUCTURAL = True      # part 2: exact structural wire map (part 1's sampled matching: run_sampled.json)


def bubble_with_wires(vs, k, fresh):
    n = len(vs)
    cur, out, gates = list(vs), [], []
    for p in range(k + 1):
        for i in range(n - 1 - p):
            a, b = cur[i], cur[i + 1]
            mx, mn = fresh(), fresh()
            out += [(-a, mx), (-b, mx), (-a, -b, mn)]
            gates.append((a, b, mx, mn))
            cur[i], cur[i + 1] = mn, mx
    out.append((-cur[n - 1 - k],))
    return out, gates


def evaluate(vs, gates, bits):
    val = dict(zip(vs, bits))
    for a, b, mx, mn in gates:
        val[mx] = val[a] or val[b]
        val[mn] = val[a] and val[b]
    return val


def wire_map(vs, gates, k, rng):
    n = len(vs)
    samples = [[rng.random() < 0.5 for _ in range(n)] for _ in range(400)]
    for w in range(k + 2):                       # low-weight inputs: thresholds are decided there
        for _ in range(200):
            bits = [False] * n
            for j in rng.sample(range(n), w):
                bits[j] = True
            samples.append(bits)
    vals = [evaluate(vs, gates, b) for b in samples]
    wires = [mx for _, _, mx, _ in gates] + [mn for _, _, _, mn in gates]
    sig = {w: tuple(v[w] for v in vals) for w in wires}
    by_sig = {}
    for w in wires:
        by_sig.setdefault(sig[w], w)
    W = {}
    for i in range(n):
        pref = [sum(b[:i + 1]) for b in samples]
        for l in range(k):
            target = tuple(c >= l + 1 for c in pref)
            if target in by_sig:
                W[(i, l)] = by_sig[target]
            elif l == 0 and i == 0:
                W[(i, l)] = vs[0]
    return W


def structural_map(vs, gates, k):
    """Exact wire map: gates are in creation order, pass p has n-1-p comparators.
    W(j, p) = mx of pass p at step j-p-1 (j >= p+1); W(p, p) = mn of pass p-1 at step 0 (p >= 1); W(0, 0) = x_0."""
    n = len(vs)
    start, by = 0, {}
    for p in range(k + 1):
        cnt = n - 1 - p
        by[p] = gates[start:start + cnt]
        start += cnt
    W = {(0, 0): vs[0]}
    for p in range(k):
        for j in range(p + 1, n):
            W[(j, p)] = by[p][j - p - 1][2]
        if p >= 1:
            W[(p, p)] = by[p - 1][0][3]
    return W


def lemma_proof(vs, local, W, k):
    m = len(vs)
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    c = k + 1
    t = [[top + i * c + l + 1 for l in range(c)] for i in range(m)]
    lines = []
    for i in range(m):
        for l in range(k):
            for l2 in range(l + 1):                 # monotone links: >= l+1 implies every lower pass's wire
                if (i, l2) in W and i >= l:
                    lines.append([-t[i][l], W[(i, l2)]])
        lines.append([-t[i][k]])
    lines.append([])
    return lines


def certificate(k, n, rng):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, gates = bubble_with_wires(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], gates))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V72.wphp(k, n, False, 'bubble')]
    vs0, local0, gates0 = holes[0]
    W = structural_map(vs0, gates0, k) if STRUCTURAL else wire_map(vs0, gates0, k, rng)
    proof = lemma_proof(vs0, local0, W, k)
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=proof)]
    hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), len(proof), len(W)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rng = random.Random(44)
    w32 = {(r['encoding'], r['k'], r['n']): r for r in json.loads(Path('experiments/results/w32-certificate-growth/run.json').read_text())['rows']
           if r['presentation'] == 'original'}
    rows = []
    for k in (2, 3):
        for n in (8, 16, 32, 64):
            raw, cert, lines, matched = certificate(k, n, rng)
            name = f'bubble_{k}_{n}'
            V100.write(d, name, raw, cert)
            rows.append(dict(k=k, n=n, m=k * n + 1, proof_lines=lines, matched_wires=matched,
                             cert_bytes=(d / f'{name}.cert.json').stat().st_size,
                             w32_proof_lines=w32.get(('bubble', k, n), {}).get('proof_lines')))
    ver = V100.verify(d)
    for r in rows:
        v = ver[f'bubble_{r["k"]}_{r["n"]}']
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
