"""W56: trace unit propagation on the bubble family's boundary lines (i = l).

Run from the repository root: PYTHONPATH=. python3 experiments/claude_w56_bubble_trace.py K N
Written by Opus (Claude Opus 5.5) for todo.md task W56.
"""
import random, sys
import experiments.claude_w44_bubble_proof as W
import experiments.claude_v62_encoded_capacity as V62
sys.path.insert(0, 'verifier')
import verify_certificate as VC
k, n = int(sys.argv[1]), int(sys.argv[2])
raw, cert, _, _ = W.certificate(k, n, random.Random(44))
h = cert['holes'][0]; vs = h['lits']; local = [tuple(c) for c in h['local']]; lines = h['proof']
top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs]); c = k + 1; m = len(vs)
t = [[top + i * c + l + 1 for l in range(c)] for i in range(m)]
name = {}
for i in range(m):
    name[vs[i]] = f'x{i}'
    for l in range(c):
        name[t[i][l]] = f't[{i}][{l}]'
fr = V62.Fresh(m * n)
_, g0 = W.bubble_with_wires(vs, k, fr)
idx = 0
for p in range(k + 1):
    for s in range(m - 1 - p):
        a, b, mx, mn = g0[idx]; name[mx] = f'mx(p{p},s{s})'; name[mn] = f'mn(p{p},s{s})'; idx += 1
counter = VC.at_least(list(vs), c, top)
db = [tuple(x) for x in local] + [tuple(x) for x in counter]
nm = lambda l: ('-' if l < 0 else '') + name.get(abs(l), str(abs(l)))


def up(clauses, assume):
    val, order = {}, []
    for a in assume:
        val[abs(a)] = a > 0; order.append((a, None))
    changed = True
    while changed:
        changed = False
        for cl in clauses:
            if any(val.get(abs(l)) == (l > 0) for l in cl):
                continue
            free = [l for l in cl if abs(l) not in val]
            if not free:
                order.append(('CONFLICT', cl)); return order
            if len(free) == 1:
                l = free[0]; val[abs(l)] = l > 0; order.append((l, cl)); changed = True
    return order


for ln in lines:
    if not ln:
        break
    i = l = None
    for ii in range(m):
        if -ln[0] in t[ii]:
            i, l = ii, t[ii].index(-ln[0])
    if len(ln) == 2 and i is not None and i == l:
        print('LINE', [nm(x) for x in ln])
        for lit, cl in up(db, [-x for x in ln]):
            print('   ', 'CONFLICT' if lit == 'CONFLICT' else nm(lit), '' if cl is None else [nm(x) for x in cl])
    db.append(tuple(ln))
