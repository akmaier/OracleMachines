"""W70: smaller commander certificates (decision-list lemmas).

W63's explicit proof is correct but large (k = 4, n = 128: 80,454 lines)
and 554 / 555 of its lines are individually redundant. A greedy deletion
on k = 2, n = 8 (backward order) kept 39 of 555 lines, all of the form
below; this module emits that pattern for every group and level.

Lines. For group h (G = g_0 .. g_{r-1}, last position e) and level
l = 0 .. k, with head = (-t[e][l] v R_h[l]):
  D(sigma) = head v not-sigma
for every assignment sigma of a prefix g_0 .. g_{d-1}, 1 <= d <= r - 1,
whose last literal is TRUE and which has at most l true literals; deeper
prefixes first; then the root D() = L(h, l). Finally the empty clause.

Why each line is RUP (assume t[e][l], -R_h[l], sigma; j = #true(sigma)):
  * -R_h[l] gives -R_{h-1}[l] and -c_{l+1}; sigma's j true literals force
    c_1 .. c_j (subset clauses), so the chain clauses give
    -R_{h-1}[a] for a in [l - j, l]; L(h-1, a) gives -t[s-1][a].
  * if j = l: every other x in G would complete an (l+1)-subset with c_{l+1}
    false, so all of G \\ sigma is false. If j < l: the children
    D(sigma, false .., true) are present and make g_d .. g_{r-2} false.
  * forward through the counter: a false x_p keeps -t[p][a]; a true x_p
    shifts it (-t[p][a] for a one higher), so after the group prefix
    -t[e-1][l] holds; the first counter clause of t[e][l] then forces x_e.
    If j = l that contradicts x_e false. If j < l, x_e true forces
    c_{j+1}, hence -R_{h-1}[l-j-1], -t[s-1][l-j-1] and, forward,
    -t[e-1][l-1]: the second counter clause fails.
  (h = 0: the counter's base clauses replace L(h-1, .).) All levels
l = 0 .. k are needed: D at level l uses L(h-1, a) for a up to l, and the
end uses L(last, k) with t[m-1][k] and (-R_last[k]).
Lines per group and level: 1 + sum_{d=1}^{r-1} sum_{j=1}^{min(l, d)} C(d-1, j-1).

Measured: certificates for k = 2, 3, 4 and n = 8 .. 128, standalone
verifier; lines / bytes / verify CPU against W63 and W46; individually
redundant lines (single deletions) on n = 8.
Run from the repository root: python3 -m experiments.claude_w70_commander_small
Written by Opus (Claude Opus 5.5) for todo.md task W70.
"""
from itertools import product
from math import comb
import json
from pathlib import Path
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w46_commander_proof as W46

OUT = Path('experiments/results/w70-commander-small')


def small_proof(vs, local, groups, regs, k):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    t, _ = W46.counter(vs, k + 1, top)
    lines, pos = [], 0
    for h, G in enumerate(groups):
        e = pos + len(G) - 1
        pos = e + 1
        for l in range(k + 1):
            head = [-t[e][l], regs[h][l]]
            nodes = [[-g if b else g for g, b in zip(G, bits)]
                     for d in range(1, len(G)) for bits in product((False, True), repeat=d)
                     if bits[-1] and sum(bits) <= l]
            nodes.sort(key=len, reverse=True)
            lines += [head + s for s in nodes] + [head]
    return lines + [[]]


def predicted(k, n):
    m = k * n + 1
    total = 1
    for i in range(0, m, k + 2):
        r = min(k + 2, m - i)
        for l in range(k + 1):
            total += 1 + sum(comb(d - 1, j - 1) for d in range(1, r) for j in range(1, min(l, d) + 1))
    return total


def certificate(k, n):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, groups, gcl, chain, regs = W46.commander_with_regs(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], groups, regs))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for h in holes for c in h[1]]
    assert raw == [tuple(c) for c in V72.wphp(k, n, False, 'commander')]
    vs0, local0, groups0, regs0 = holes[0]
    proof = small_proof(vs0, local0, groups0, regs0, k)
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=proof)]
    hs += [dict(lits=h[0], c=k, local=h[1], counter='sequential', ref=0) for h in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), len(proof)


def redundant_lines(k, n):
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    raw, cert, _ = certificate(k, n)
    h = cert['holes'][0]
    top = max([abs(l) for cl in h['local'] for l in cl] + [abs(l) for l in h['lits']])
    prob = VC.normalize(h['local'] + VC.at_least(list(h['lits']), k + 1, top))
    pr = h['proof']
    assert VC.check_rup(prob, pr)[0]
    return sum(VC.check_rup(prob, pr[:i] + pr[i + 1:])[0] for i in range(len(pr) - 1)), len(pr)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w63 = {(r['k'], r['n']): r for r in json.loads(Path('experiments/results/w63-commander-explicit/run.json').read_text())['rows']}
    w46 = {(r['k'], r['n']): r for r in json.loads(Path('experiments/results/w46-commander-proof/run.json').read_text())['rows']}
    rows = []
    for k in (2, 3, 4):
        for n in (8, 16, 32, 64, 128):
            raw, cert, lines = certificate(k, n)
            name = f'commander_{k}_{n}'
            V100.write(d, name, raw, cert)
            rows.append(dict(k=k, n=n, m=k * n + 1, proof_lines=lines, predicted_lines=predicted(k, n),
                             cert_bytes=(d / f'{name}.cert.json').stat().st_size,
                             w63_lines=w63.get((k, n), {}).get('proof_lines'), w63_bytes=w63.get((k, n), {}).get('cert_bytes'),
                             w63_verify_cpu=w63.get((k, n), {}).get('verify_cpu'),
                             w46_lines=w46.get((k, n), {}).get('proof_lines')))
            print(json.dumps(rows[-1]), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver[f'commander_{r["k"]}_{r["n"]}']
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    red = {f'{k}_8': redundant_lines(k, 8) for k in (2, 3)}
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, redundant_single_lines=red), indent=1))
    for r in rows:
        print(json.dumps(r))
    print(json.dumps(dict(redundant_single_lines=red)))


if __name__ == '__main__':
    main()
