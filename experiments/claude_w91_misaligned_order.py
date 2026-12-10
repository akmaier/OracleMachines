"""W91: misaligned literal order for W89 (negative control).

W89's premise: the hole literals are listed in the adder's leaf order, so
the verifier's tree counter and the adder tree split identically. Here
the hole's "lits" (and so the verifier's totalizer) use a different
order -- reversed, and a seeded shuffle -- while the adder keeps its own.
W89's construction is run unchanged except that a node gadget that is not
UNSAT is recorded (lemma skipped) instead of asserting. Reported per
order: node lemmas derived / attempted, whether the final step succeeds,
and the standalone verifier's verdict on the resulting certificate.
k = 1, 2; n = 8, 16; plus the aligned order as control.

Run from the repository root: python3 -m experiments.claude_w91_misaligned_order
Written by Opus (Claude Opus 5.5) for todo.md task W91.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w89_adder_tree_counter as W89

OUT = Path('experiments/results/w91-misaligned-order')
STATS = Counter()


def tolerant_gadget(clauses, lemma):
    st, proof = V89.cdcl([tuple(c) for c in clauses] + [(-l,) for l in lemma], Counter())
    STATS['attempted'] += 1
    if st != 'UNSAT':
        STATS['failed'] += 1
        if not lemma:
            STATS['final_failed'] += 1
        return []
    STATS['derived'] += 1
    return [list(line) + list(lemma) for line in proof if line] + [list(lemma)]


def certificate(n, k, order):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, root = W89.adder_tree_k(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], root))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    vs0, local0, root0 = holes[0]
    perm = list(range(m))
    if order == 'reversed':
        perm = perm[::-1]
    elif order == 'shuffled':
        random.Random(91).shuffle(perm)
    lits = [vs0[i] for i in perm]
    # W89's walk keys the verifier's registers by ranges of `lits`, the adder's nodes by its own tree:
    # with a permuted `lits` the ranges no longer correspond to the adder's subtrees
    pr = W89.proof(lits, local0, root0, k)
    hs = [dict(lits=lits, c=k, local=local0, counter='tree', proof=pr)]
    for vs, local, _ in holes[1:]:
        hs.append(dict(lits=[vs[i] for i in perm], c=k, local=local, counter='tree', ref=0))
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    saved = W89.gadget
    W89.gadget = tolerant_gadget
    rows = []
    try:
        for k in (1, 2):
            for n in (8, 16):
                for order in ('aligned', 'reversed', 'shuffled'):
                    STATS.clear()
                    raw, cert = certificate(n, k, order)
                    name = f'adder_{k}_{n}_{order}'
                    V100.write(d, name, raw, cert)
                    rows.append(dict(k=k, n=n, order=order, lemmas_attempted=STATS['attempted'], derived=STATS['derived'],
                                     failed=STATS['failed'], final_failed=bool(STATS['final_failed']),
                                     proof_lines=len(cert['holes'][0]['proof']), cert=name))
                    print(json.dumps(rows[-1]), flush=True)
    finally:
        W89.gadget = saved
    ver = V100.verify(d)
    for r in rows:
        v = ver[r['cert']]
        r['verified'], r['reason'] = v['verified'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
