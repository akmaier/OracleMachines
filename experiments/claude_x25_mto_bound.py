"""X25: an explicit line bound for W111's modulo-totalizer proofs.

W111's proof for one hole (weak PHP(kn + 1, n), modulo totalizer with modulus
p, balanced tree aligned with the verifier's tree counter, c = k + 1):
for every internal node N and v = 1..min(size_N, k + 1), with v = a p + b,
the targets (-R_N[v] v q_N[a]) if a >= 1 and (-R_N[v] v r_N[b] v q_N[a+1])
if b >= 1, each closed by W92's emitter branching on the children's
registers and N's carry; then the empty clause.
Bound (per hole; m = kn + 1 leaves, m - 1 internal nodes):
  targets   <= (m - 1) * T,  T = #{(v, kind)} <= 2 (k + 1)
  per target <= 2^(B + 1) - 1 lines, B = branch bits = 2 (p - 1) + 2 * cq + 1,
            cq = floor((k + 1) / p) + 1 (quotient register cap)
  final     1 line (no branching)
so lines <= (m - 1) * 2 (k + 1) * (2^(B+1) - 1) + 1 = O(m) for fixed (k, p).
The traces give the exact target count and the largest tree per target; the
doc states the observed per-target maximum, which is far below 2^(B+1) - 1.
Cases: W111's 15 (k, p) in {(2, 2), (3, 2), (3, 3)}, n = 8 .. 128 (lines
compared with W111's run), and fresh k = 4, 5 with p in {2, 3, k + 1},
n = 8 .. 64 -- each certificate verified by the standalone verifier, or the
first failing inference kept.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x25_mto_bound
Written by Opus (Claude Opus 5.5) for todo.md task X25.
"""
import json
from pathlib import Path
import sys
import time

import experiments.claude_v100_emit_parity as V100
import experiments.claude_w89_adder_tree_counter as W89
import experiments.claude_w92_adder_up_tree as W92
import experiments.claude_w111_modulo_totalizer as W111

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x25-mto-bound')


def proof(vs, local, regs, k, p):
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize(local + VC.tree_at_least(list(vs), c, top)))
    R = W89.tree_registers(list(vs), c, top)
    per, bits_max = [], [0]

    def walk(lo, hi):
        if hi - lo == 1:
            return None
        mid = lo + (hi - lo) // 2
        f = walk(lo, mid) or walk(mid, hi)
        if f:
            return f
        r, q, cN = regs[(lo, hi)]
        bits = [x for side in ((lo, mid), (mid, hi)) for x in regs[side][0] + regs[side][1]] + ([cN] if cN else [])
        bits_max[0] = max(bits_max[0], len(bits))
        for v in range(1, len(R[(lo, hi)]) + 1):
            a, b = divmod(v, p)
            ts = ([[-R[(lo, hi)][v - 1], q[a - 1]]] if a >= 1 else []) + \
                 ([[-R[(lo, hi)][v - 1], r[b - 1]] + ([q[a]] if a < len(q) else [])] if b >= 1 else [])
            for t in ts:
                before = len(em.lines)
                try:
                    em.tree(t, bits)
                except AssertionError as e:
                    return f'node {lo}-{hi} v={v}: {str(e)[:90]}'
                per.append(len(em.lines) - before)
        return None
    fail = walk(0, len(vs))
    if fail:
        return em.lines, per, bits_max[0], fail
    em.tree([], [])
    return em.lines, per, bits_max[0], None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w111 = {(r['k'], r['p'], r['n']): r['tree_lines'] for r in
            json.loads(Path('experiments/results/w111-modulo-totalizer/run.json').read_text())['rows'] if 'tree_lines' in r}
    cases = [(k, p, n) for k, p in ((2, 2), (3, 2), (3, 3)) for n in (8, 16, 32, 64, 128)]
    cases += [(k, p, n) for k in (4, 5) for p in sorted({2, 3, k + 1}) for n in (8, 16, 32, 64)]
    rows = []
    for k, p, n in cases:
        raw, pigeons, holes = W111.instance(k, n, p)
        vs0, local0, regs0 = holes[0]
        m = k * n + 1
        t0 = time.process_time()
        lines, per, B_obs, fail = proof(vs0, local0, regs0, k, p)
        cq = (k + 1) // p + 1
        B = 2 * (p - 1) + 2 * cq + 1
        bound = (m - 1) * 2 * (k + 1) * (2 ** (B + 1) - 1) + 1
        row = dict(k=k, p=p, n=n, m=m, lines=len(lines), w111_lines=w111.get((k, p, n)), targets=len(per),
                   targets_bound=(m - 1) * 2 * (k + 1), max_lines_per_target=max(per, default=0),
                   mean_lines_per_target=round(sum(per) / len(per), 2) if per else None,
                   branch_bits_bound=B, branch_bits_observed=B_obs, bound=bound, within=len(lines) <= bound,
                   lines_per_leaf=round(len(lines) / m, 2), build_cpu=round(time.process_time() - t0, 2), failure=fail)
        if fail is None:
            hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=lines)]
            hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
            row['cert'] = f'mto_{k}_{p}_{n}'
            V100.write(d, row['cert'], raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs))
        rows.append(row)
        print(json.dumps(row), flush=True)
    ver = V100.verify(d)
    for r in rows:
        if 'cert' in r:
            v = ver[r['cert']]
            r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps({x: r.get(x) for x in ('k', 'p', 'n', 'lines', 'w111_lines', 'max_lines_per_target', 'branch_bits_observed',
                                                 'within', 'lines_per_leaf', 'verified', 'verify_cpu', 'failure')}))


if __name__ == '__main__':
    main()
