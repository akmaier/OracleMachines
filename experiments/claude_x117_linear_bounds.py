"""X117: linear bound lemmas for trimmed adders (growing-family bound, after X112).

X112: value-by-value range lemmas (acc_i != v for every v in (i + 1, 2^w_i)) repair W117's trimmed chains but grow
Theta(m^2) and dominate from m ~ 33. Here they are replaced by the bound acc_i <= B_i = i + 1 in lexicographic clause
form: for every bit j with B_j = 0, the clause (-a_j or OR_{k > j, B_k = 1} -a_k) (acc_i > B_i iff some a_j = 1 with
B_j = 0 while every higher bit with B_k = 1 is set; a higher a_k = 1 with B_k = 0 is covered by k's own clause). That
is at most w_i clauses per prefix, O(m log m) in all. Each clause is emitted by W92's Emitter as a tree over the
previous prefix's bits and x_i (RUP-checked while emitted), after the previous prefix's bound clauses; then the
dropped-carry units, W117's zero units and the sequential-counter value lemmas, as in X112.
Inputs: X112's trimmed chains (k = 1, 2, 3; n = 8, 16, 32, 64) and n = 128; certificates checked by
verify_certificate_v4; lines compared with X112's run.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x117_linear_bounds
Written by Opus (Claude Opus 5.5) for todo.md task X117 (derived from X112).
"""
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_w6_cold_union as W6
import experiments.claude_w92_adder_up_tree as W92
import experiments.claude_w117_held_out_counters as W117

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x117-linear-bounds')


def chain(vs, k, fresh):
    net = W117.Net(fresh)
    for v in vs:
        net.weight[v] = 0
    acc, prefixes, dropped = [vs[0]], [[vs[0]]], [[]]
    for j, x in enumerate(vs[1:], start=2):
        full = net.add(acc, [x])
        acc = full[:j.bit_length()]
        dropped.append(full[j.bit_length():])
        prefixes.append(list(acc))
    return net.out + W117.comparator(acc, k), acc, net, prefixes, dropped


def proof(vs, local, k, S, net, prefixes, dropped):
    c, t = k + 1, k.bit_length()
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize([list(x) for x in local] + VC.at_least(list(vs), c, top)))
    t0 = time.process_time()
    try:
        for i in range(1, len(vs)):
            acc, prev = prefixes[i], prefixes[i - 1]
            bits = list(prev) + [vs[i]]
            B = i + 1                                                 # X117: acc_i <= i + 1, lexicographic clauses
            for j in range(len(acc)):
                if not (B >> j) & 1:
                    em.tree([-acc[j]] + [-acc[k] for k in range(j + 1, len(acc)) if (B >> k) & 1], bits)
            for d in dropped[i]:
                em.tree([-d], bits)
    except AssertionError as e:
        return None, dict(failed_step='range lemmas', reason=str(e)[:80], lines=len(em.lines))
    rng = len(em.lines)
    try:
        live = net.inputs | set(S)
        for x in reversed(net.order):
            if net.weight[x] >= t and x in live:
                em.tree([-x], [])
    except AssertionError as e:
        return None, dict(failed_step='zero units', reason=str(e)[:80], range_lines=rng, lines=len(em.lines))
    units = len(em.lines) - rng
    T = lambda i, j: top + i * c + j + 1
    try:
        for i in range(1, len(vs)):
            low = prefixes[i][:t]
            bits = list(prefixes[i - 1][:t]) + [vs[i]]
            for v in range(1, c + 1):
                for u in range(min(v, 1 << len(low))):
                    em.tree([-T(i, v - 1)] + [(-low[b] if (u >> b) & 1 else low[b]) for b in range(len(low))], bits)
        em.tree([], list(S[:t]))
    except AssertionError as e:
        return None, dict(failed_step='value lemmas', reason=str(e)[:80], range_lines=rng, units=units, lines=len(em.lines))
    return em.lines, dict(range_lines=rng, units=units, lines=len(em.lines), cpu=round(time.process_time() - t0, 3))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    untr = {(r['k'], r['n']): r for r in json.load(open('experiments/results/x112-trimmed-bounds/run.json'))['rows']}
    rows = []
    for k in (1, 2, 3):
        for n in (8, 16, 32, 64, 128):
            m = k * n + 1
            x = lambda i, j: i * n + j + 1
            pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
            fresh = V62.Fresh(m * n)
            holes = []
            for j in range(n):
                vs = [x(i, j) for i in range(m)]
                local, S, net, pre, dr = chain(vs, k, fresh)
                holes.append((vs, [list(cl) for cl in local], S, net, pre, dr))
            raw = [tuple(p) for p in pigeons] + [tuple(cl) for _, local, *_ in holes for cl in local]
            vs0, local0, S0, net0, pre0, dr0 = holes[0]
            t0 = time.process_time()
            pr, info = proof(vs0, local0, k, S0, net0, pre0, dr0)
            row = dict(k=k, n=n, m=m, hole_clauses=len(local0), build_cpu=round(time.process_time() - t0, 3), **info)
            if pr is not None:
                text = W6.dimacs([list(c) for c in raw]).encode()
                hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=pr)]
                hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local, *_ in holes[1:]]
                (d / 'r.cnf').write_bytes(text)
                p = d / 'r.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), kind='capacity_hall', pigeons=pigeons, holes=hs)))
                t1 = time.process_time()
                ok, why = V4.verify(p)
                row.update(verified=ok, verify_reason=why, verify_cpu=round(time.process_time() - t1, 3))
            u = untr.get((k, n), {})
            row.update(x112_lines=u.get('lines'), x112_range_lines=u.get('range_lines'))
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
