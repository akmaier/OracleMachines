"""W113: misaligned modulo totalizer (negative control for W111).

W111 certified the modulo totalizer on the verifier's `tree` counter with
lemmas at every node. Premise under test: that success comes from the
encoding's tree coinciding with the verifier's, not from the encoding being
easy. Here the same encoding is built with the other split (left child gets
ceil(size / 2); the verifier's tree gives it floor), checked by brute force
(m <= 8), and the W111 lemmas are attempted at every verifier node whose
leaf range is also an encoding node, bottom-up, with W92's emitter branching
on that encoding node's children registers and carry. Elsewhere there is no
encoding register to state a lemma about. Then the empty clause is tried.
Reported: coinciding internal nodes, lemmas closed / failed, whether the
certificate is complete, and (if so) the standalone verifier's verdict.
Comparator: W111 (aligned split) on the same (k, p, n).

Run from the repository root: python3 -m experiments.claude_w113_misaligned_mto
Written by Opus (Claude Opus 5.5) for todo.md task W113.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w89_adder_tree_counter as W89
import experiments.claude_w92_adder_up_tree as W92
import experiments.claude_w111_modulo_totalizer as W111

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w113-misaligned-mto')


def brute(k, p, mmax=8):
    bad = 0
    for m in range(2, mmax + 1):
        vs = list(range(1, m + 1))
        cls, _ = W111.mto(vs, k, p, V62.Fresh(m), ceil=True)
        for bits in product((False, True), repeat=m):
            res, _ = V89.cdcl(list(cls) + [(v if b else -v,) for v, b in zip(vs, bits)], Counter())
            bad += (res == 'SAT') != (sum(bits) <= k)
    return bad


def attempt(vs, local, regs, k, p):
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize(local + VC.tree_at_least(list(vs), k + 1, top)))
    R = W89.tree_registers(list(vs), k + 1, top)
    st = Counter()

    def walk(lo, hi):
        if hi - lo == 1:
            return
        mid = lo + (hi - lo) // 2
        walk(lo, mid)
        walk(mid, hi)
        st['verifier_nodes'] += 1
        if (lo, hi) not in regs:
            return
        st['coinciding'] += 1
        r, q, cN = regs[(lo, hi)]
        emid = lo + (hi - lo + 1) // 2
        bits = [x for side in ((lo, emid), (emid, hi)) for x in regs[side][0] + regs[side][1]] + ([cN] if cN else [])
        for v in range(1, len(R[(lo, hi)]) + 1):
            a, b = divmod(v, p)
            targets = ([[-R[(lo, hi)][v - 1], q[a - 1]]] if a >= 1 else []) + \
                      ([[-R[(lo, hi)][v - 1], r[b - 1]] + ([q[a]] if a < len(q) else [])] if b >= 1 else [])
            for t in targets:
                try:
                    em.tree(t, bits)
                    st['closed'] += 1
                except AssertionError:
                    st['failed'] += 1
    walk(0, len(vs))
    try:
        em.tree([], [])
        complete = True
    except AssertionError:
        complete = False
    return em.lines, complete, dict(st)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    configs = [(2, 2), (3, 2), (3, 3)]
    check = {f'k{k}_p{p}': brute(k, p) for k, p in configs}
    print(json.dumps(dict(brute_force_mismatches=check)), flush=True)
    w111 = {(r['k'], r['p'], r['n']): r for r in json.loads(Path('experiments/results/w111-modulo-totalizer/run.json').read_text())['rows']}
    rows = []
    for k, p in configs:
        for n in (8, 16, 32, 64):
            m = k * n + 1
            x = lambda i, j: i * n + j + 1
            pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
            fresh = V62.Fresh(m * n)
            holes = []
            for j in range(n):
                vs = [x(i, j) for i in range(m)]
                local, regs = W111.mto(vs, k, p, fresh, ceil=True)
                holes.append((vs, [list(c) for c in local], regs))
            raw = [tuple(q) for q in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
            vs0, local0, regs0 = holes[0]
            lines, complete, st = attempt(vs0, local0, regs0, k, p)
            row = dict(k=k, p=p, n=n, m=m, clauses=len(raw), lines=len(lines), complete=complete, **st,
                       w111_lines=w111.get((k, p, n), {}).get('tree_lines'))
            if complete:
                hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=lines)]
                hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
                V100.write(d, f'ceil_{k}_{p}_{n}', raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs))
            rows.append(row)
            print(json.dumps(row), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver.get(f'ceil_{r["k"]}_{r["p"]}_{r["n"]}')
        if v:
            r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(brute_force_mismatches=check, rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
