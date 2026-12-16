"""Small controls for the two literature leads in the December 16 review."""
from itertools import product

def edge_control(edges, cover, size):
    groups = {v: [] for v in cover}
    for u, v in edges:
        owner = u if u in cover else v
        groups[owner].append(v if owner == u else u)
    mismatches = []
    for values in product((False, True), repeat=size):
        direct = any(values[u] and values[v] for u, v in edges)
        grouped = any(values[v] and any(values[w] for w in adj) for v, adj in groups.items())
        if direct != grouped:
            mismatches.append(values)
    return mismatches

if __name__ == '__main__':
    for allow_second in (False, True):
        pairs = [(y,w) for y in (0,1) for w in range(8) if y == 0 or (allow_second and w == 0)]
        projected = {y for y,_ in pairs}
        assert (len(pairs), len(projected)) == ((9,2) if allow_second else (8,1))
        print('complete assignments / projected assignments', len(pairs), len(projected))
    path = [(0,1),(1,2),(2,3),(3,4)]
    assert not edge_control(path, {1,3}, 5)
    with_chord = path + [(1,3)]
    assert not edge_control(with_chord, {1,3}, 5)
    pin = (1,0,1,0,0)
    assert not any(pin[u] and pin[v] for u,v in path)
    assert any(pin[u] and pin[v] for u,v in path + [(0,2)])
    print('cover factorization checked on 32 assignments each; chord (0,2) distinguished at', pin)
