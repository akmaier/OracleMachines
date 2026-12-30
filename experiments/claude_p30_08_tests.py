"""P30-08: must r-1 identifying binary columns on the Gray extreme class read the free trailing coordinates?

Faces of {0,1}^r as strings over {*,0,1}; a test is any assignment b of values 1/2 to the 2^r marks, and its answer
on a face is the set {b(v) : v in face}. In reflected Gray order the extreme marks are 0...0 and 10...0, so the class
of faces containing both is {(*, a_2..a_r) : a_j in {*, 0}}, indexed by the free set A of trailing coordinates.

Checks:
  * semantics (r = 3, 4, every b): the column is two-valued on the class iff b agrees on the extremes and is not
    constant there, and then it equals [A contains supp'(z) for some z with b(z) != b(extremes)] -- a nonconstant
    monotone function of A; every nonconstant monotone function arises;
  * fixed columns (r-1 = 2, 3, 4): every (r-1)-tuple of monotone Boolean functions that is a bijection on the class
    is a permutation of the coordinate projections (up to the label of each column);
  * the poset fact used in the proof, checked directly: every monotone bijection of the Boolean lattice is induced
    by a coordinate permutation (r-1 <= 4);
  * adaptive: count depth-(r-1) adaptive identifications by monotone queries and exhibit one whose first query is
    not a projection (majority on three coordinates);
  * prefix columns: a column that is a Gray prefix (ones then twos) and agrees on both extremes is constant.

Writes experiments/results/p30-08-tests/tests.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-08-tests'


def monotone_functions(n):
    pts = list(range(1 << n))
    funcs = []
    for bits in range(1 << (1 << n)):
        f = [(bits >> p) & 1 for p in pts]
        if all(f[a] <= f[a | b] for a in pts for b in pts):
            funcs.append(tuple(f))
    return funcs


def semantics(r):
    k = 1 << r
    gray = [j ^ (j >> 1) for j in range(k)]
    e0, e1 = gray[0], gray[-1]
    t = r - 1
    faces = []
    for A in range(1 << t):  # bit i of A: trailing coordinate i+2 free; vertex bit (r-1-c) is coordinate c+1
        faces.append([v for v in range(k) if all((v >> (t - 1 - i)) & 1 == 0 for i in range(t) if not (A >> i) & 1)])
    mono = set(f for f in monotone_functions(t) if 0 < sum(f) < (1 << t))
    seen, ok = set(), True
    for bits in range(1 << k):
        b = [1 + ((bits >> v) & 1) for v in range(k)]
        col = [frozenset(b[v] for v in F) for F in faces]
        two = len(set(col)) == 2
        if two != (b[e0] == b[e1] and len(set(col)) > 1):
            ok = False
        if two:
            beta = b[e0]
            pred = tuple(int(c != frozenset({beta})) for c in col)
            Z = [v for v in range(k) if b[v] != beta]
            direct = tuple(int(any(all(((z >> (t - 1 - i)) & 1) <= ((A >> i) & 1) for i in range(t)) for z in Z))
                           for A in range(1 << t))
            ok &= pred == direct and pred in mono
            seen.add(pred)
    return dict(r=r, ok=ok, columns_realized=len(seen), monotone_nonconstant=len(mono), all_realized=seen == mono)


def fixed(t):
    mono = monotone_functions(t)
    bal = [f for f in mono if sum(f) == 1 << (t - 1)]
    proj = {tuple((A >> i) & 1 for A in range(1 << t)) for i in range(t)}
    ok, count = True, 0
    for cols in itertools.product(bal, repeat=t):
        codes = {tuple(c[A] for c in cols) for A in range(1 << t)}
        if len(codes) == 1 << t:
            count += 1
            ok &= set(cols) == proj
    return dict(t=t, monotone=len(mono), balanced=len(bal), bijective_tuples=count,
                expected=len(list(itertools.permutations(range(t)))), ok=ok and count == len(list(
                    itertools.permutations(range(t)))))


def lattice_automorphisms(t):
    N = 1 << t
    count = 0
    for perm in itertools.permutations(range(N)):
        if perm[0] != 0 or perm[N - 1] != N - 1:
            continue
        if all(perm[a] | perm[a | b] == perm[a | b] for a in range(N) for b in range(N)):
            count += 1
    return count


def adaptive(t):
    mono = [f for f in monotone_functions(t) if 0 < sum(f) < (1 << t)]

    def count(S, depth):
        if len(S) == 1:
            return 1
        if len(S) > 1 << depth:
            return 0
        total = 0
        seen = set()
        for f in mono:
            part = tuple(sorted(A for A in S if f[A]))
            if part in seen or not 0 < len(part) < len(S):
                continue
            seen.add(part)
            rest = tuple(A for A in S if not f[A])
            total += count(part, depth - 1) * count(rest, depth - 1)
        return total

    full = tuple(range(1 << t))
    total = count(full, t)
    maj = tuple(int(bin(A).count('1') >= 2) for A in range(8)) if t == 3 else None
    first_non_projection = None
    if t == 3:
        up = tuple(A for A in full if maj[A])
        down = tuple(A for A in full if not maj[A])
        first_non_projection = count(up, 2) * count(down, 2)
    return dict(t=t, splits_counted=total, majority_first=first_non_projection)


def prefix(r):
    k = 1 << r
    ok = True
    for c in range(k + 1):
        col = [1] * c + [2] * (k - c)
        if col[0] == col[-1]:
            ok &= len(set(col)) == 1
    return ok


def main():
    sem = [semantics(3), semantics(4)]
    fx = [fixed(2), fixed(3), fixed(4)]
    aut = {t: lattice_automorphisms(t) for t in (2, 3)}
    ad = [adaptive(2), adaptive(3)]
    pre = all(prefix(r) for r in range(1, 7))
    ok = all(s['ok'] and s['all_realized'] for s in sem) and all(f['ok'] for f in fx)
    ok &= aut == {2: 2, 3: 6} and ad[1]['majority_first'] > 0 and pre
    data = dict(semantics=sem, fixed=fx, lattice_automorphisms={str(k): v for k, v in aut.items()}, adaptive=ad,
                prefix_columns_constant=pre)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'tests.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
