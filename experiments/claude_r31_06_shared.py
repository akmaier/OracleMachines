"""R31-06: lowering a private column shared by t clauses (same sign), exhaustive on small blocks.

Universe for t = 2, 3: x = 1, a shared private position p = 2 occurring with the same sign in t clauses
C_k = (s x, p, s_k q_k), q_k = 3, 4, 5 its own second private position, plus the units of a mark in which every
private literal of every C_k is true (counts 2 per clause), and the boundary unit at either sign. Reverse the unit on
p (each clause drops from 2 to 1 true literal); the survivor of C_k is the unit on q_k.

For every block and every legal exposure compare the new table with the old table after flipping p when its unit
lies in the block and p is exposed:
  * legal blocks: whenever the unit on p and some C_k are inside, the survivor of that C_k is inside too;
    every comparison must agree (one survivor per clause suffices);
  * other blocks: count disagreements and record the smallest (the node obstruction to lowering further);
  * a block with the unit on p, C_1 and its survivor inside but C_2 outside: p is shared with C_2, hence exposed,
    and the flip of p is the only change (the sign flip at one node does not touch the exterior clause).

Writes experiments/results/r31-06-shared/shared.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/r31-06-shared'


def up(clauses, lits):
    lits = set(lits)
    while True:
        ch = False
        for c in clauses:
            if any(l in lits for l in c):
                continue
            rest = [l for l in c if -l not in lits]
            if not rest:
                return None
            if len(rest) == 1:
                lits.add(rest[0]); ch = True
        if not ch:
            return lits


def table(clauses, xs):
    out = {}
    for a in itertools.product((-1, 0, 1), repeat=len(xs)):
        inp = {v * s for v, s in zip(xs, a) if s}
        r = up(clauses, inp)
        out[a] = None if r is None else frozenset(l for l in r if abs(l) in xs and l not in inp)
    return out


def flip(t, xs, F):
    out = {}
    for a, o in t.items():
        b = tuple(-s if v in F else s for v, s in zip(xs, a))
        out[b] = None if o is None else frozenset(-l if abs(l) in F else l for l in o)
    return out


def support(recs):
    return {abs(l) for c in recs for l in c}


def run(t):
    res = dict(t=t, legal=0, legal_ok=True, illegal=0, illegal_bad=0, smallest=None, exterior_case_ok=True)
    qs = list(range(3, 3 + t))
    for sx in (1, -1):
        for sq in itertools.product((1, -1), repeat=t):
            for beta in (1, -1):
                C = [(sx, 2, s * q) for s, q in zip(sq, qs)]
                old_units = [(2,)] + [(s * q,) for s, q in zip(sq, qs)]   # all private literals true
                new_units = [(-2,)] + old_units[1:]
                base = C + [(beta,)] + old_units
                new = C + [(beta,)] + new_units
                pu = len(C) + 1                                             # index of the unit on p
                for k in range(1, len(base) + 1):
                    for idx in itertools.combinations(range(len(base)), k):
                        Bo = [base[i] for i in idx]
                        Bn = [new[i] for i in idx]
                        outside = [base[i] for i in range(len(base)) if i not in idx]
                        sup = support(Bo)
                        shared = sup & support(outside)
                        extra = sorted(sup - shared)
                        p_in = pu in idx
                        legal = not p_in or all((j not in idx) or (pu + 1 + j in idx) for j in range(t))
                        for kk in range(len(extra) + 1):
                            for add in itertools.combinations(extra, kk):
                                xs = sorted(shared | set(add))
                                F = {2} if (p_in and 2 in xs) else set()
                                same = flip(table(Bo, xs), xs, F) == table(Bn, xs)
                                if legal:
                                    res['legal'] += 1
                                    res['legal_ok'] &= same
                                    if p_in and 0 in idx and pu + 1 in idx and 1 not in idx:
                                        res['exterior_case_ok'] &= same and 2 in xs
                                else:
                                    res['illegal'] += 1
                                    if not same:
                                        res['illegal_bad'] += 1
                                        key = (len(Bo), len(xs))
                                        if res['smallest'] is None or key < tuple(res['smallest']['key']):
                                            res['smallest'] = dict(key=list(key), block=[list(c) for c in Bo],
                                                                   exposure=xs)
    return res


def main():
    out = [run(2), run(3)]
    for r in out:
        print(json.dumps(r, sort_keys=True), flush=True)
    ok = all(r['legal_ok'] and r['illegal_bad'] > 0 and r['exterior_case_ok'] for r in out)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'shared.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
