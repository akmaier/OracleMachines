"""W63: commander certificates without search.

W46 proves weak PHP under V72's commander at-most-k encoding with the
invariants L(h, l) = (-t[e_h][l] v R_h[l]) but finds each group step by
CDCL on a constant-size gadget. Here every line is given explicitly.

Notation (W46): groups G_h = x_s .. x_e (size <= k + 2); commanders c_i
(i = 1 .. min(k + 1, |G_h|)) with (-x_S v c_i) for every i-subset S;
registers R_h[l], l = 0 .. k, with (-R_{h-1}[l] v R_h[l]),
(-c_{l+1} v R_h[l]), (-R_{h-1}[l-i] v -c_i v R_h[l]) for 1 <= i <= l;
the unit (-R_last[k]). The verifier's sequential counter t[p][l]:
(-t[p][l] v t[p-1][l] v x_p), (-t[p][l] v t[p-1][l] v t[p-1][l-1]),
(-t[0][0] v x_0), (-t[0][l]) for l >= 1.

Lemmas, for p in G_h, l = 0 .. k, T a subset of P = {x_s .. x_p} with
|T| <= l ("exactly T true in P"):
  N(p, l, T) = -t[p][l] v OR_{y in P \\ T} y v OR_{x in T} -x
               v OR_{a = l - |T|}^{l} R_{h-1}[a]        (no R for h = 0).
Step (RUP): under the negation, if x_p is false, N(p-1, l, T) gives
-t[p-1][l] and the first counter clause is falsified; if x_p is true,
N(p-1, l, T - x_p) and N(p-1, l-1, T - x_p) give -t[p-1][l] and
-t[p-1][l-1], and the second counter clause is falsified (their R ranges
lie inside N(p, l, T)'s). Base: N(s-1, l, {}) = L(h-1, l); for h = 0,
p = 0 it is a counter clause (or subsumed by one).
Group end (RUP leaves, then a resolution tree over G_h): for T with
|T| <= l, N(e, l, T) with the units -R_h[l] (so -R_{h-1}[l] and, for
a < l, -R_{h-1}[a] since c_{l-a} is forced by an (l-a)-subset of T)
is falsified; for |T| > l an (l+1)-subset forces c_{l+1}, hence R_h[l].
Each tree node (-t[e][l] v R_h[l] v not sigma) is RUP from its two
children; the root is L(h, l). Finally t[m-1][k], L(last, k) and the
encoder unit give the empty clause.
Size per group and level <= (k + 2) 2^(k+2) + 2^(k+3): O(m k 2^k) lines
per hole for fixed k, linear in m (one hole carries the proof, the others
reference it).

Checked by the standalone verifier for k = 2, 3, 4 and n = 8 .. 128.
Run from the repository root: python3 -m experiments.claude_w63_commander_explicit
Written by Opus (Claude Opus 5.5) for todo.md task W63.
"""
from itertools import combinations
import json
from pathlib import Path
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w46_commander_proof as W46

OUT = Path('experiments/results/w63-commander-explicit')


def explicit_proof(vs, local, groups, regs, k):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    t, _ = W46.counter(vs, k + 1, top)
    lines, prev, pos = [], None, 0
    for h, G in enumerate(groups):
        s, e = pos, pos + len(G) - 1
        pos = e + 1

        def rng(l, size):
            return [prev[a] for a in range(max(0, l - size), l + 1)] if prev else []
        for p in range(s, e + 1):
            P = vs[s:p + 1]
            for l in range(k + 1):
                for size in range(min(l, len(P)) + 1):
                    for T in combinations(P, size):
                        lines.append([-t[p][l]] + [y for y in P if y not in T] + [-x for x in T] + rng(l, size))
        for l in range(k + 1):
            head = [-t[e][l], regs[h][l]]

            def tree(sigma):
                if len(sigma) < len(G):
                    tree(sigma + [G[len(sigma)]])
                    tree(sigma + [-G[len(sigma)]])
                lines.append(head + [-x for x in sigma])
            tree([])
        prev = regs[h]
    lines.append([])
    return lines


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
    proof = explicit_proof(vs0, local0, groups0, regs0, k)
    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=proof)]
    hs += [dict(lits=h[0], c=k, local=h[1], counter='sequential', ref=0) for h in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), len(proof)


def predicted(k, n):
    m = k * n + 1
    total, pos = 0, 0
    for size in [len(range(i, min(i + k + 2, m))) for i in range(0, m, k + 2)]:
        for q in range(1, size + 1):
            for l in range(k + 1):
                total += sum(len(list(combinations(range(q), z))) for z in range(min(l, q) + 1))
        total += (k + 1) * (2 ** (size + 1) - 1)
    return total + 1


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w46 = {(r['k'], r['n']): r for r in json.loads(Path('experiments/results/w46-commander-proof/run.json').read_text())['rows']}
    rows = []
    for k in (2, 3, 4):
        for n in (8, 16, 32, 64, 128):
            t0 = time.process_time()
            raw, cert, lines = certificate(k, n)
            name = f'commander_{k}_{n}'
            V100.write(d, name, raw, cert)
            rows.append(dict(k=k, n=n, m=k * n + 1, clauses=len(raw), proof_lines=lines, predicted_lines=predicted(k, n),
                             build_cpu=round(time.process_time() - t0, 2), cert_bytes=(d / f'{name}.cert.json').stat().st_size,
                             w46_proof_lines=w46.get((k, n), {}).get('proof_lines')))
            print(json.dumps(rows[-1]), flush=True)
    for k, n in ((2, 8), (3, 8)):                 # mutation check: each deletion must be rejected
        raw, cert, lines = certificate(k, n)
        proof = cert['holes'][0]['proof']
        for frac in (0.25, 0.5, 0.75):
            bad = json.loads(json.dumps(cert))
            del bad['holes'][0]['proof'][int(len(proof) * frac)]
            V100.write(d, f'mutant_{k}_{n}_{int(frac * 100)}', raw, bad)
    ver = V100.verify(d)
    mutants = {name: v['verified'] for name, v in ver.items() if name.startswith('mutant_')}
    print(json.dumps(dict(mutants_accepted=mutants)), flush=True)
    for r in rows:
        v = ver[f'commander_{r["k"]}_{r["n"]}']
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, mutants_accepted=mutants), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
