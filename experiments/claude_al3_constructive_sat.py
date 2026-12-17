"""AL3: SAT recovery by construction for the SAT misses of AK4 (Q8 at 9 colours) and AK12 (C16; also C19, C20 beyond
the panel) -- checked models within 1 s.

Q8 at 9 colours: TabuCol local search (Hertz and de Werra), seeded. (A first version used DSATUR-ordered backtracking;
it did not finish within 600 s and was replaced before any result was recorded.)
Graceful C_n (n = 0, 3 mod 4): vertex i of the cycle gets label floor(i / 2) for even i and, for odd i, the next of
n, n - 1, n - 2, .. skipping the value floor(3n / 4) (Rosa-style alternating labelling); its gracefulness is checked
directly and for every n = 0, 3 mod 4 up to 100.
Models: the colouring / labelling written in the canonical encoding (AH4.colouring / AK12.graceful_cycle: the chosen
x(v, .) and y(e, .) true, all others false), mapped through AC17.blind's signed permutation (reproduced from its seed,
as AI8 does) onto the blinded source, and checked clause by clause on the blinded clauses. Blinded sources: AK4's Q8 / 9
and AK12's C16 (sha256 = their manifests); C19 and C20 blinded with seed 'al3:blind:' + canonical hash.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al3_constructive_sat
Written by Opus (Claude Opus 5.5) for todo.md task AL3.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/al3-constructive-sat')


def tabucol(n, E, k, seed='al3:tabucol', max_iter=200000):
    """TabuCol (Hertz and de Werra): minimise conflicting edges by single-vertex recolourings, the reverse move tabu
    for a tenure of 0.6 * conflicts + random(0..9) iterations. Returns (colouring, iterations) or (None, iterations)."""
    rng = random.Random(seed)
    adj = [[] for _ in range(n)]
    for a, b in E:
        adj[a].append(b)
        adj[b].append(a)
    col = [rng.randrange(k) for _ in range(n)]
    gamma = [[0] * k for _ in range(n)]                     # gamma[v][c] = neighbours of v with colour c
    for v in range(n):
        for w in adj[v]:
            gamma[v][col[w]] += 1
    conf = sum(gamma[v][col[v]] for v in range(n)) // 2
    tabu = {}
    for it in range(max_iter):
        if conf == 0:
            return {v: col[v] for v in range(n)}, it
        best, moves = None, []
        for v in range(n):
            if gamma[v][col[v]] == 0:
                continue
            for c in range(k):
                if c == col[v]:
                    continue
                delta = gamma[v][c] - gamma[v][col[v]]
                if tabu.get((v, c), -1) >= it and conf + delta > 0:
                    continue                                 # tabu unless it solves
                if best is None or delta < best:
                    best, moves = delta, [(v, c)]
                elif delta == best:
                    moves.append((v, c))
        if not moves:
            continue
        v, c = rng.choice(moves)
        old = col[v]
        for w in adj[v]:
            gamma[w][old] -= 1
            gamma[w][c] += 1
        col[v] = c
        conf += best
        tabu[(v, old)] = it + int(0.6 * conf) + rng.randrange(10)
    return None, max_iter


def graceful_labels(n):
    hi, v = [], n
    while len(hi) < n // 2:
        if v != (3 * n) // 4:
            hi.append(v)
        v -= 1
    return [i // 2 if i % 2 == 0 else hi[i // 2] for i in range(n)]


def is_graceful(f):
    n = len(f)
    return len(set(f)) == n and min(f) >= 0 and max(f) <= n and \
        sorted(abs(f[i] - f[(i + 1) % n]) for i in range(n)) == list(range(1, n + 1))


def blind_map(cnf, seed):
    """canonical variable -> (blinded variable, sign) as AC17.blind draws it."""
    rng = random.Random(seed)
    nv = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, nv + 1)}
    return {v: (perm[v - 1], sg[v]) for v in range(1, nv + 1)}


def check_on_blinded(cnf, true_vars, seed):
    import experiments.claude_ac17_lineages as AC17
    blinded = AC17.blind(cnf, seed)
    mp = blind_map(cnf, seed)
    val = {}
    for v, (w, s) in mp.items():
        b = v in true_vars
        val[w] = b if s == 1 else not b
    ok = all(any(val[abs(l)] == (l > 0) for l in c) for c in blinded)
    return ok, hashlib.sha256(AC17.dimacs(blinded)).hexdigest()


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak4_queens_colouring as AK4
    import experiments.claude_ak12_graceful_cycles as AK12
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    # Q8 at 9 colours
    V, E = AK4.queens(8)
    t0 = time.process_time()
    col, nodes = tabucol(V, E, 9)
    t1 = time.process_time()
    cnf = AH4.colouring(V, E, 9)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    true_vars = {v * 9 + c + 1 for v, c in col.items()}
    ok, h = check_on_blinded(cnf, true_vars, f'ak4:blind:{ch}')
    man = json.loads(Path('experiments/results/ak4-queens-colouring/manifest.json').read_text())
    e = next(m for m in man if m['canonical_sha256'] == ch)
    rows.append(dict(instance='Q8 / 9 colours', source=e['name'], manifest_match=h == e['sha256'], tabu_iterations=nodes,
                     construct_cpu=round(t1 - t0, 3), model_checked=ok))
    # graceful cycles
    man12 = json.loads(Path('experiments/results/ak12-graceful-cycles/manifest.json').read_text())
    for n in (16, 19, 20):
        t0 = time.process_time()
        f = graceful_labels(n)
        t1 = time.process_time()
        cnf = AK12.graceful_cycle(n)
        L = n + 1
        true_vars = {v * L + f[v] + 1 for v in range(n)} | {n * L + e * n + abs(f[e] - f[(e + 1) % n]) for e in range(n)}
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        m = next((x for x in man12 if x['canonical_sha256'] == ch), None)
        seed = f'ak12:blind:{ch}' if m else f'al3:blind:{ch}'
        ok, h = check_on_blinded(cnf, true_vars, seed)
        rows.append(dict(instance=f'graceful C{n}', source=m['name'] if m else h[:16], manifest_match=(h == m['sha256']) if m else None,
                         labels=f, graceful=is_graceful(f), construct_cpu=round(t1 - t0, 4), model_checked=ok))
    all_n = {n: is_graceful(graceful_labels(n)) for n in range(3, 101) if n % 4 in (0, 3)}
    s = dict(rows=rows, construction_graceful_all_n_to_100=all(all_n.values()), checked_n=len(all_n), load=os.getloadavg())
    for r in rows:
        print(json.dumps(r), flush=True)
    print(s['construction_graceful_all_n_to_100'], s['checked_n'])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
