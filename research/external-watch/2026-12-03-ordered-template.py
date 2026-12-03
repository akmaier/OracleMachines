"""Replay PEqualNP L-lib-7726. Pass the pinned JSON record named in the watch."""
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys


N = 9
FULL = (1 << (N*N)) - 1
# Tuple index x + N*y follows the two base-N digits in the formal definition.
TUPLES = [(x, y) for y in range(N) for x in range(N)]


def relation(predicate):
    return sum(1 << t for t, (x, y) in enumerate(TUPLES) if predicate(x, y))


@cache
def exists(axis, mask):
    fibers = [relation(lambda x, y: (y if axis == 1 else x) == v) for v in range(N)]
    return sum(f for f in fibers if f & mask)


def answer(edges, rules):
    primitives = {('eq', 1, 2): relation(lambda x, y: x == y),
                  ('lt', 2, 1): relation(lambda x, y: y < x),
                  ('E', 1, 2): relation(lambda x, y: tuple(sorted((x, y))) in edges)}
    previous = [0] * (len(rules)+1)
    for _ in range(len(rules)*N*N):
        current = [0]  # 1-based references within and between rounds
        for op, i, j in rules:
            if op == 'prev':
                value = previous[i]
            elif op == 'not':
                value = FULL ^ current[i]
            elif op == 'ex':
                value = exists(i, current[j])
            elif op == 'and':
                value = current[i] & current[j]
            elif op == 'or':
                value = current[i] | current[j]
            else:
                value = primitives[op, i, j]
            current.append(value)
        # A fixed point gives the same answer at the end of the remaining rounds.
        if current == previous:
            break
        previous = current
    return current[-1] == FULL


def edge_mask(edges):
    return sum(1 << (v*(v-1)//2 + u) for u, v in edges)


def main(record):
    text = json.loads(record.read_text())['formal_statement']
    assert sha256(text.encode()).hexdigest() == 'bc5d60276d331b3ddec2f68c39f2764b18b12e912955e8324f73d9536456897e'
    tokens = re.findall(r'PEqualNP\.UniformTemplate\.Rule\.(\w+) (\d+)(?: (\d+))?', text)
    rules = [(op, int(i), int(j) if j else None) for op, i, j in tokens]
    assert len(rules) == 120
    colors = (0, 1, 1, 2, 2, 2, 0, 0, 1)
    edges = {(u, v) for u, v in combinations(range(N), 2)
             if edge_mask([(u, v)]) & 58046486794}
    assert all(colors[u] != colors[v] for u, v in edges)
    assert not answer(edges, rules)
    accepted = []
    for a, b in combinations(range(N), 2):
        swap = {a: b, b: a}
        renamed = {tuple(sorted((swap.get(u, u), swap.get(v, v)))) for u, v in edges}
        if answer(renamed, rules):
            accepted.append((a, b))
        if (a, b) == (5, 6):
            assert edge_mask(renamed) == 49456298250
    assert (5, 6) in accepted
    print(json.dumps(dict(edges=len(edges), original=False, transpositions=36,
                          accepted=accepted), indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
