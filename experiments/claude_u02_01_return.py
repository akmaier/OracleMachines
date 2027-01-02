"""U02-01: independent replay of the branch-table return of the January 2 afternoon review, Section 2.

Instance: afternoon family at s = 1, f = 31 (p = 92, G = 14), all-negative chain of length m = 45 (r = 32). The 31
free tail vertices alternate in sign, starting and ending negative. Layout, built here from the rows:

  * chain part and the two branches of the noon layout, with the first 30 tail units on branch 0 and the last on
    branch 1 as the only further private units (c_0 = 30, c_1 = 1);
  * merge without hiding;
  * append every row incident to a positive tail vertex;
  * append the first column of U(B, G) and hide the 15 positive tail positions.

Node signatures come from the signature loop of S02-02 (`record`, a copy of the noon checker's `verify` loop),
imported unchanged; it asserts legal masks, hidden positions complete with their units inside, and disjoint
residuals. The check: one signature per arity up to and including the return node, and the return node at arity
T = 91 has exactly the branch signature there.

Writes experiments/results/u02-01-return/return.json.
"""
from collections import defaultdict
from importlib import import_module
import json
import sys
from pathlib import Path

from experiments.claude_s02_02_collision import record

bridge = import_module("experiments.results.cnf-opus-jan02-noon-review.bridge")
prior = import_module("experiments.results.cnf-opus-jan01-afternoon-review.trees")

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u02-01-return'
S, F, M_LEN = 1, 31, 45


def build():
    free = tuple(-1 if i % 2 == 0 else 1 for i in range(F))
    rows, anchors, chain, r = bridge.case(S, free, M_LEN)
    A, B, Z, cells, model, pair = prior.instance(S, set(), free)
    G = 10 * S + 4
    fixed = 44 * S + 18
    tail = list(range(fixed + 1, fixed + F + 1))
    positive = [v for v in tail if model[v] > 0]
    units = {abs(c[0]): c for c in rows if len(c) == 1}
    fresh = chain[-1][1:]
    index = {c: i for i, c in enumerate(rows)}
    left = set(rows)
    events, phases = [], []

    def leaf(c):
        left.remove(c)
        events.append(index[c])
        phases.append(None)

    def append(c, phase, hide=()):
        leaf(c)
        events.append(tuple(hide))
        phases.append(phase)

    leaf(chain[-1])
    for j in range(len(fresh) - 1, r - 1, -1):
        append(units[fresh[j]], 'chain', (fresh[j],))
        if j > r:
            append(chain[j - 1], 'chain')
    cols = [set(map(abs, c)) for c in anchors]
    extra = [tail[:30], tail[30:]]
    for side in (0, 1):
        if side:
            leaf(chain[r - 1])
        append(anchors[side], 'branch %d' % side)
        for v in sorted(cols[1 - side]) + extra[side]:
            append(units[v], 'branch %d' % side)
    events.append(())
    phases.append('merge')
    incident = sorted(c for c in left if len(c) > 1 and any(abs(l) in positive for l in c))
    for c in incident:
        append(c, 'incident')
    column = pair(B, G)[0]
    assert column in left and all(units[abs(l)] in left for l in column)
    append(column, 'return', positive)
    return rows, events, phases, dict(p=44 * S + 17 + F, G=G, m=M_LEN, r=r, positive=len(positive),
                                      incident=len(incident), column=list(column))


def main():
    rows, events, phases, info = build()
    # `record` takes degrees from the full record set, so the partial tree is checked against all rows.
    nodes = record(rows, events, phases)
    by = defaultdict(set)
    for a, sig, phase in nodes:
        by[a].add(sig)
    clash = {a: sorted(s) for a, s in by.items() if len(s) > 1}
    ret = nodes[-1]
    branch91 = sorted({sig for a, sig, ph in nodes if a == ret[0] and ph.startswith('branch')})
    T = info['r'] + 1 + 2 * info['G'] + 30
    M = T + 1
    merge = [n for n in nodes if n[2] == 'merge'][0]
    data = dict(info=info, T=T, M=M, merge_arity=merge[0], merge_signature=list(merge[1]),
                return_arity=ret[0], return_signature=list(ret[1]), branch_signatures_there=[list(s) for s in branch91],
                nodes=len(nodes), one_signature_per_arity=not clash, clashes={str(k): v for k, v in clash.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'return.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: v for k, v in data.items() if k != 'info'}, info['positive'], info['incident'], flush=True)
    ok = (not clash and merge[0] == M and ret[0] == T and branch91 == [ret[1]])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
