"""T19-07: a Golomb route from blinded clauses (AL4's encoding), with a table of known optimal rulers.
Decoding (literal space only):
  1. AND gates: a ternary clause (z v -a v -b) with binaries (-z v a), (-z v b) defines z = a and b; z's are the
     difference variables, a / b position literals.
  2. difference classes: the z's split into at-most-one cliques (binaries (-z v -z')); a clique's size is L - d + 1, so
     the largest clique is d = 1 and gives L; its AND pairs join consecutive positions, a path over L + 1 positions
     whose order (up to reversal, which preserves Golombness) gives every position literal its index.
Construction: known optimal Golomb rulers for m = 2..14 (assert-checked distinct differences); every ruler whose length
equals L is tried, in both orientations; positions set, z = a and b, then unit propagation over all clauses fixes the
counter variables, and the full assignment is checked on every clause (a wrong m fails the counter's final units).
Answers SAT only (model written beside the bytes and checked by verify_model in a separate process); anything else
declines. Sources: AL4's 10 blinded sources (m = 5-9) and AS11's m = 11, L = 72 source, plus m = 12, L = 85 blinded with
seed 'as11:blind12:' + canonical hash; 10 s slice each.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_07_golomb_route WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-07.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-07-golomb-route')
RULERS = {2: [0, 1], 3: [0, 1, 3], 4: [0, 1, 4, 6], 5: [0, 1, 4, 9, 11], 6: [0, 1, 4, 10, 12, 17], 7: [0, 1, 4, 10, 18, 23, 25],
          8: [0, 1, 4, 9, 15, 22, 32, 34], 9: [0, 1, 5, 12, 25, 27, 35, 41, 44], 10: [0, 1, 6, 10, 23, 26, 34, 41, 53, 55],
          11: [0, 1, 4, 13, 28, 33, 47, 54, 64, 70, 72], 12: [0, 2, 6, 24, 29, 40, 43, 55, 68, 75, 76, 85],
          13: [0, 2, 5, 25, 37, 43, 59, 70, 85, 89, 98, 99, 106], 14: [0, 4, 6, 20, 35, 52, 59, 77, 78, 86, 89, 99, 122, 127]}
for _m, _r in RULERS.items():
    _d = [b - a for a, b in __import__('itertools').combinations(_r, 2)]
    assert len(_r) == _m and len(set(_d)) == len(_d), _m


def up_complete(cnf, val):
    val = dict(val)
    changed = True
    while changed:
        changed = False
        for c in cnf:
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            free = [l for l in c if abs(l) not in val]
            if not free:
                return None
            if len(free) == 1:
                val[abs(free[0])] = free[0] > 0
                changed = True
    return val


def route(cnf):
    cnf = [tuple(c) for c in cnf]
    bins = {frozenset(c) for c in cnf if len(c) == 2}
    gates = {}
    for c in cnf:
        if len(c) == 3:
            for z in c:
                a, b = [-l for l in c if l != z]
                if frozenset((-z, a)) in bins and frozenset((-z, b)) in bins:
                    gates[z] = (a, b)
    if not gates:
        return 'declined', 'no AND gates', None
    adj = defaultdict(set)
    for c in cnf:
        if len(c) == 2 and -c[0] in gates and -c[1] in gates:
            adj[-c[0]].add(-c[1])
            adj[-c[1]].add(-c[0])
    seen, cliques = set(), []
    for z in gates:
        if z in seen:
            continue
        comp, st = set(), [z]
        while st:
            u = st.pop()
            if u not in comp:
                comp.add(u)
                st += list(adj[u] - comp)
        seen |= comp
        cliques.append(comp)
    d1 = max(cliques, key=len)
    L = len(d1)
    nb = defaultdict(set)
    for z in d1:
        a, b = gates[z]
        nb[a].add(b)
        nb[b].add(a)
    ends = [p for p in nb if len(nb[p]) == 1]
    if len(nb) != L + 1 or len(ends) != 2:
        return 'declined', 'difference-1 path', None
    order, prev = [min(ends)], None
    while len(order) < L + 1:
        nx = [p for p in nb[order[-1]] if p != prev]
        if not nx:
            return 'declined', 'path broken', None
        prev = order[-1]
        order.append(nx[0])
    posvars = {abs(l) for l in order}
    for m, ruler in RULERS.items():
        if ruler[-1] != L:
            continue
        for rr in (ruler, [L - p for p in ruler]):
            marks = set(rr)
            val = {}
            for i, lit in enumerate(order):
                val[abs(lit)] = (i in marks) == (lit > 0)
            for z, (a, b) in gates.items():
                if abs(a) not in posvars or abs(b) not in posvars or abs(z) in posvars:
                    continue                     # spurious gate shapes (e.g. through the counter) are left to propagation
                va = val[abs(a)] == (a > 0)
                vb = val[abs(b)] == (b > 0)
                val[abs(z)] = (va and vb) == (z > 0)
            full = up_complete(cnf, val)
            if full and all(any(full.get(abs(l)) == (l > 0) for l in c) for c in cnf):
                return 'SAT', dict(m=m, L=L), full
    return 'declined', f'no table ruler of length {L} fits', None


def main(work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.claude_r19_batch1 import vm
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = []
    for m, L, truth, seed in [(r['marks'], r['length'], r['truth'], 'al4:blind:') for r in json.loads(Path('experiments/results/al4-golomb/manifest.json').read_text())] + \
            [(11, 72, True, 'as11:blind:'), (12, 85, True, 'as11:blind12:')]:
        cnf = AL4.golomb(m, L)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        srcs.append((m, L, truth, AC17.blind(cnf, f'{seed}{ch}')))
    rows = []
    for m, L, truth, b in srcs:
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: route(b), 10.0)
        except V93.Slice:
            r = None
        r = r or ('timeout', None, None)
        cpu = round(time.process_time() - t, 2)
        row = dict(m=m, L=L, truth=truth, clauses=len(b), result=r[0], info=str(r[1])[:60], cpu=cpu)
        if r[0] == 'SAT':
            raw = AC17.dimacs(b)
            nm = f'golomb_{m}_{L}'
            (work / f'{nm}.cnf').write_bytes(raw)
            (work / f'{nm}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                                   true=sorted(v for v, x in r[2].items() if x))))
            row['verify_model'] = vm(work / f'{nm}.model.json')
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(sources=len(rows), sat_decided=sum(r['result'] == 'SAT' for r in rows), wrong=sum(r['result'] == 'SAT' and not r['truth'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s))


if __name__ == '__main__':
    main(sys.argv[1])
