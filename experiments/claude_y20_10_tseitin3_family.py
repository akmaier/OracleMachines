"""Y20-10: scaling of the Z3 Tseitin family (W20-03: 03281 `tseitin3_d4_renamed_80` is an oriented mod-3 Tseitin formula on
a 4-regular graph, certified by the union's transcript_onehot3 in about 1 s). GENERATOR, PANEL AND PROTOCOL FROZEN HERE
BEFORE ANY RUN; manifest committed before evaluation.
Generator (W20-03's structure, seeded random.Random('y20-10:' + n + ':' + s)): a random 4-regular simple graph on n
vertices (configuration model, retried until simple and connected); per edge e one one-hot group of 3 variables
(at-least-one + pairwise exclusions), value t_e in Z3; a random orientation (+1 at one end, -1 at the other); per vertex
v a charge r_v with sum_v r_v = 1 (mod 3), so the system sum_{e at v} s_{v,e} t_e = r_v is UNSAT; per vertex the
3^4 - 3^3 = 54 clauses forbidding each value tuple with the wrong signed sum; then 'renamed' as W6's: every variable's
polarity flipped with probability 1/2 and variables permuted, then blinded as AC17 (seed 'y20-10:blind:' + hash).
Panel: n = 40, 80, 160, 320, 640 vertices, two seeds each (10 sources, all UNSAT by construction: the charges sum to 1
mod 3). At n = 80 the clause profile equals 03281's exactly (4,960 clauses: 4,320 / 480 / 160 of length 4 / 2 / 3).
Evaluate: v7k23 (experiments.claude_x257_cdcl_first), one AE6.call each (10 s clock), v11 replay; route / CPU per size;
first miss. Also: which W6 sources the union decides by transcript_onehot3 / transcript_modq is read from Y20-18's run
(C7 sample) and W6's names (lineage tseitin3*).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_y20_10_tseitin3_family generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-10.
"""
from itertools import product
import hashlib
import json
import os
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/y20-10-tseitin3-family')


def graph(n, rng):
    while True:
        stubs = [v for v in range(n) for _ in range(4)]
        rng.shuffle(stubs)
        E = [tuple(sorted(stubs[i:i + 2])) for i in range(0, len(stubs), 2)]
        if any(a == b for a, b in E) or len(set(E)) != len(E):
            continue
        adj = {v: set() for v in range(n)}
        for a, b in E:
            adj[a].add(b)
            adj[b].add(a)
        seen, st = {0}, [0]
        while st:
            u = st.pop()
            for w in adj[u] - seen:
                seen.add(w)
                st.append(w)
        if len(seen) == n:
            return E


def tseitin3(n, seed):
    rng = random.Random(f'y20-10:{n}:{seed}')
    E = graph(n, rng)
    var = lambda e, t: 3 * e + t + 1
    cnf = []
    for e in range(len(E)):
        cnf.append([var(e, 0), var(e, 1), var(e, 2)])
        for a in range(3):
            for b in range(a + 1, 3):
                cnf.append([-var(e, a), -var(e, b)])
    sign = {}
    for e, (a, b) in enumerate(E):
        s = rng.choice((1, -1))
        sign[(a, e)], sign[(b, e)] = s, -s
    r = [rng.randrange(3) for _ in range(n)]
    r[-1] = (1 - sum(r[:-1])) % 3
    inc = {v: [e for e, ab in enumerate(E) if v in ab] for v in range(n)}
    for v in range(n):
        es = inc[v]
        for t in product(range(3), repeat=len(es)):
            if sum(sign[(v, e)] * x for e, x in zip(es, t)) % 3 != r[v]:
                cnf.append([-var(e, x) for e, x in zip(es, t)])
    nv = 3 * len(E)
    flip = [rng.random() < 0.5 for _ in range(nv + 1)]
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    ren = lambda l: (perm[abs(l) - 1] * (-1 if flip[abs(l)] else 1)) * (1 if l > 0 else -1)
    return [[ren(l) for l in c] for c in cnf]


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    man = []
    for n in (40, 80, 160, 320, 640):
        for seed in (0, 1):
            cnf = [tuple(c) for c in tseitin3(n, seed)]
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            raw = AC17.dimacs(AC17.blind(cnf, f'y20-10:blind:{ch}'))
            h = hashlib.sha256(raw).hexdigest()
            (d / f'{h[:16]}.cnf').write_bytes(raw)
            man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, n=n, seed=seed, truth=False, n_clauses=len(cnf)))
            print(json.dumps(man[-1]), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    rows = []
    for m in json.loads((OUT / 'manifest.json').read_text()):
        r = AE6.call('experiments.claude_x257_cdcl_first', work / 'src' / f"{m['name']}.cnf", certs, m['name'])
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, m['name'], verifier='verifier/verify_certificate_v11.py')
        rows.append(dict(m, load=round(os.getloadavg()[0], 1), **r))
        print(json.dumps(rows[-1]), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    miss = sorted({r['n'] for r in rows if not ok(r)})
    (OUT / 'eval.json').write_text(json.dumps(dict(decided=sum(ok(r) for r in rows), sources=len(rows), first_miss_n=miss[0] if miss else None,
                                                   wrong=[r['name'] for r in rows if ok(r) and r.get('answer') is not False], rows=rows), indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
