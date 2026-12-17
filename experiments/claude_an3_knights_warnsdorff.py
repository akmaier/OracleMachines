"""AN3: SAT recovery for AM4's knight's-tour misses (n = 6, 7; also n = 5) by Warnsdorff's heuristic -- move to the
unvisited neighbour with the fewest onward moves, ties broken by a seeded random order, restarting from the next start
cell / seed on a dead end -- the tour written as AM4's model (p(v, t) true iff cell v is visited at step t), mapped
through AC17.blind's signed permutation (seed 'am4:blind:' + canonical hash) and checked on every blinded clause
(sha256 = AM4's manifest).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an3_knights_warnsdorff
Written by Opus (Claude Opus 5.5) for todo.md task AN3.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/an3-knights-warnsdorff')


def warnsdorff(n, seed='an3'):
    N = n * n
    nb = {}
    for r in range(n):
        for c in range(n):
            nb[r * n + c] = [(r + dr) * n + (c + dc) for dr, dc in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1))
                             if 0 <= r + dr < n and 0 <= c + dc < n]
    tries = 0
    for attempt in range(1000):
        rng = random.Random(f'{seed}:{attempt}')
        start = attempt % N
        path, seen = [start], {start}
        while len(path) < N:
            cand = [w for w in nb[path[-1]] if w not in seen]
            if not cand:
                break
            rng.shuffle(cand)
            w = min(cand, key=lambda w: sum(1 for u in nb[w] if u not in seen))
            path.append(w)
            seen.add(w)
        tries += 1
        if len(path) == N:
            return path, tries
    return None, tries


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_am4_knights_tour as AM4
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['canonical_sha256']: m for m in json.loads(Path('experiments/results/am4-knights-tour/manifest.json').read_text())}
    rows = []
    for n in (5, 6, 7):
        t0 = time.process_time()
        path, tries = warnsdorff(n)
        t1 = time.process_time()
        cnf = AM4.tour(n)
        N = n * n
        true_vars = {v * N + t + 1 for t, v in enumerate(path)}
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        seed = f'am4:blind:{ch}'
        blinded = AC17.blind(cnf, seed)
        rng = random.Random(seed)
        nv = max(abs(l) for c in cnf for l in c)
        perm = list(range(1, nv + 1))
        rng.shuffle(perm)
        sg = {v: rng.choice((1, -1)) for v in range(1, nv + 1)}
        val = {perm[v - 1]: ((v in true_vars) if sg[v] == 1 else (v not in true_vars)) for v in range(1, nv + 1)}
        ok = all(any(val[abs(l)] == (l > 0) for l in c) for c in blinded)
        m = man[ch]
        rows.append(dict(n=n, tour_found=path is not None, restarts=tries, tour=path, search_cpu=round(t1 - t0, 4), source=m['name'],
                         manifest_match=hashlib.sha256(AC17.dimacs(blinded)).hexdigest() == m['sha256'], model_blinded_ok=ok,
                         total_cpu=round(time.process_time() - t0, 3)))
        print(json.dumps({k: v for k, v in rows[-1].items() if k != 'tour'}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
