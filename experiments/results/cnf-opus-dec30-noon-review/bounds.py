"""Integer and projection checks for one additional completed nonunit.
Run python3 -B -m experiments.results.cnf-opus-dec30-noon-review.bounds
from the repository root. See the noon note for the all-size proof.
"""
from importlib import import_module
from itertools import product
import json

prior = import_module("experiments.results.cnf-opus-dec30-morning-review.paths")


def ceil(n, d):
    return (n+d-1)//d


def trunk(q, m, D):
    A = (D-1)*m
    return (2*q+1)*D*m + A + (A+3)*(2*q+ceil(q*q.bit_length(), 2))


def strict(q, m):
    return 6*q+m+2


def check(L, D, r, n):
    k, ell, K = 1 << r, (n-1).bit_length(), 4*D*D
    m = 8*ell
    q = n//(32*K**k*ell**(k+1))
    first = q
    def threshold(q):
        return D*prior.bound(q, m, D)
    prior.check(L, D, r, n)
    assert q >= 2**32 and m >= 32
    H = ceil(n, m-2)+2
    low, high = 0, H
    while low+1 < high:
        p = (low+high)//2
        if D*trunk(p, m, D) <= n-m-1:
            low = p
        else:
            high = p
    assert D*trunk(low, m, D) <= n-m-1 < D*trunk(low+1, m, D)
    assert H+1 < n and 2**(m-1) >= 4*L*n
    tests, starts, suffixes = [], [], []
    for i in range(k):
        u = threshold(q)+r+L
        suffixes.append(u)
        q = ceil(u, m-1)
        tests.append(q)
        start = ceil(u, m-2)+1
        starts.append(start)
        assert u >= 2*q and u >= 2*ceil(u, m-2)
        assert max(start+1, q+3, ceil(u, m-3)+2) <= 5*q//4
        assert D*trunk(5*q//4, m, D) <= threshold(q)
        if i+1 < k and L == 1 and D == 2:
            fresh = 3*(u+1)+1
            assert fresh+1 < n and 2*strict(fresh, m) <= threshold(q)
    assert 5*tests[-2]//4 <= low and 4*starts[-2] < low
    assert 4*suffixes[-1] <= n
    result = dict(L=L, D=D, r=r, n_bits=n.bit_length(), q0_bits=first.bit_length(),
                  upper_limit_bits=H.bit_length(), lower_limit_bits=low.bit_length(),
                  max_isolates_bits=(starts[-2]-1).bit_length())
    if n == 2**180 and r == 2:
        assert L == 1 and D == 2
        result.update(n=n, q=tests, u=suffixes, residual_min_fresh=low+1,
                      residual_max_fresh=H-1, residual_max_isolates=starts[-2]-1)
        windows = {}
        for j in (1, 3):
            u, q = suffixes[j-1], tests[j-1]
            for c in (1, 2):
                win = list(range(q-c+1, q+c+1))
                assert max(2*strict(p, m) for p in win) <= threshold(q)
                assert max(D*trunk(p, m, D) for p in win) <= threshold(q)
                # Possible separation needs opposite values on two adjacent
                # ranks. The later one in each old window is now forced two.
                assert min(win) >= (tests[j-2]+c+1 if j > 1 else 0)
                windows[f"{j}.{c}"] = len(win)
        result["window_sizes"] = windows
    return result


def profiles(r):
    k = 1 << r
    rows = [(1,)*i + (2,)*(k-i) for i in range(k+1)]
    order = [j ^ (j >> 1) for j in range(k)]
    classes, hits = {}, [0]*k
    cells = 0
    for face in product("*01", repeat=r):
        verts = [j for j, v in enumerate(order) if all(
            c in ("*", a) for c, a in zip(face, format(v, f"0{r}b")))]
        for j in verts:
            hits[j] += 1
        extrema = verts[0], verts[-1]
        profile = []
        for row in rows:
            values = frozenset(row[j] for j in verts)
            assert values == frozenset(row[j] for j in extrema)
            profile.append(values)
            cells += 1
        assert classes.setdefault(tuple(profile), extrema) == extrema
    assert len(set(classes.values())) == len(classes) == k+r*(k//2)
    assert sum(hits) == 4**r and min(hits) == max(hits) == k
    return dict(r=r, originals=3**r, incidences=sum(hits), classes=len(classes), cells=cells)


def path_cost():
    # Worst light-child mass in a binary tree. Splitting off the
    # nonmaximal children one by one also bounds higher arities.
    cost = [0, 0]
    for n in range(2, 1025):
        cost.append(max(cost[i]+cost[n-i]+i for i in range(1, n//2+1)))
        assert (1 << (2*cost[n])) <= n**n
    return cost[-1]


if __name__ == "__main__":
    configs = [(1, 2, 2, 2**180), (1, 2, 2, 2**240), (1, 2, 2, 3**120),
               (3, 2, 2, 2**200), (2, 3, 2, 5**100), (1, 2, 3, 2**1024),
               (2, 4, 1, 10**40), (1, 2, 1, 2**80+12345), (6, 7, 4, 2**1024)]
    print(json.dumps(dict(sizes=[check(*args) for args in configs],
                          profiles=[profiles(r) for r in range(1, 7)],
                          light_mass_1024=path_cost()), sort_keys=True, indent=2))
