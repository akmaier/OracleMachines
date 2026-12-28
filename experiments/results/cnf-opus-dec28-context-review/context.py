"""Compare exposed supports with the parent-visibility requirement, on fixed records only."""
from functools import lru_cache
from itertools import combinations
import json

from experiments.claude_k28_01_single import cls
from experiments.claude_l28_05_glue import b


def vars_of(records):
    return frozenset(abs(x) for c in records for x in c)


def strict_one(records):
    """Test one table per arity on the marked positive/negative model examples."""
    records = sorted(set(records))
    allmask = (1 << len(records)) - 1
    @lru_cache(None)
    def support(mask):
        return vars_of(c for i, c in enumerate(records) if mask >> i & 1)

    @lru_cache(None)
    def states(mask):
        rows = [c for i, c in enumerate(records) if mask >> i & 1]
        needed = support(mask) & support(allmask ^ mask)
        children = set()
        if len(rows) == 1:
            children.add((support(mask), frozenset()))
        a = (mask-1) & mask
        while a:
            other = mask ^ a
            if a < other:
                for left, labels in states(a):
                    for right, more in states(other):
                        joined = labels | more
                        if len(joined) == len(dict(joined)):
                            children.add((left | right, joined))
            a = (a-1) & mask
        result = set()
        for available, labels in children:
            if not needed <= available:
                continue
            for k in range(len(available-needed)+1):
                for plus in combinations(sorted(available-needed), k):
                    exposed = needed | frozenset(plus)
                    merged = labels | {cls(rows, sorted(exposed))}
                    if len(merged) == len(dict(merged)):
                        result.add((exposed, merged))
        return result
    return bool(states(allmask))


def glued_cases():
    # The listed records already include a complete assignment.
    for before in ([(-1,)], [(-2,), (-1,), (-1, 2)], [(1,)], [(1,), (1, 2), (-2,)]):
        assert strict_one(before) and b(before) == 1
    cases = {}
    for value in (3, -3):
        first = [(-1,), (-1, 3), (value,)]
        second = first + [(-2,), (-1, 2)]
        cases[str(value)] = (first, second)
    cases['record'] = ([(1,), (1, 3), (3,)], [(1,), (1, 3), (3,), (1, 2), (-2,)])
    return {name:dict(local=[b(R) for R in pair],
                      visible=[1 if strict_one(R) else 2 for R in pair])
            for name, pair in cases.items()}


def windows(q, D):
    # The last subtree of weight >= a on a heaviest-child path has
    # weight at most D(a-1). Space these windows by more than q.
    groups = []
    a = 2
    for _ in range(q+2):
        high = D*(a-1)
        groups.append((a, high))
        a = high + q + 1
    n = 2*groups[-1][1]
    assert all(2 <= lo <= hi <= n//2 for lo, hi in groups)
    assert all(x[1]+q < y[0] for x, y in zip(groups, groups[1:]))
    return n, groups


def check_family():
    # Verify the support antichain, heavy-path windows and the rich
    # fragment's local exposures without enumerating trees of growing size.
    rows = []
    for D in (2, 3, 5):
        for q in range(7):
            n, groups = windows(q, D)
            # P_w = [w+1,2w]. Both endpoints increase strictly with w.
            assert all((w+1 < w+2 and 2*w < 2*(w+1) <= n)
                       for w in range(2, n//2))
            if n <= 200:
                missing = [set(range(w+1, 2*w+1)) for w in range(2, n//2+1)]
                assert all(not a <= b and not b <= a for a, b in combinations(missing, 2))
            rows.append(dict(D=D, q=q, n=n, windows=len(groups)))
    # Smallest context, relaxed construction. All variables have positive units.
    n = 8
    units = [(i,) for i in range(1, 2*n)]
    clauses = []
    for j in range(2, n+1):
        w = n-j
        clause = tuple(i for i in range(1, n+1) if not w < i <= 2*w) if 2 <= w <= n//2 else tuple(range(1, j+1))
        assert len(clause) == j
        clauses.append(clause)
    ordered = units[:1]+units[n:]+units[1:n]+clauses
    violations = []
    previous = set()
    for i, c in enumerate(ordered, 1):
        sup = vars_of(ordered[:i])
        shared = sup & vars_of(ordered[i:])
        if i <= n:
            exposed = {1}
        elif i < len(ordered):
            used = min(i-n+1, n)
            exposed = set(range(1, used+1)) | set(range(n+1, 2*n+2-used))
            assert len(exposed) == n+1
        else:
            exposed = set()
        assert shared <= exposed <= sup
        if not exposed <= previous | set(c):
            violations.append(i)
        previous = exposed
    assert violations == [n+1]
    return dict(sample=rows, reintroduction_steps=violations)


if __name__ == '__main__':
    glued = glued_cases()
    for name in glued:
        assert glued[name]['local'] == glued[name]['visible'] == ([1, 1] if name == '-3' else [2, 1])
    print(json.dumps(dict(glued=glued, family=check_family()), indent=2, sort_keys=True))
