"""V31: a new class of original CNFs -- k-colourings of chained cliques.

Graph: L cliques in a path; consecutive cliques share t vertices (t = 1, 2;
a separator of width t*k colour variables in the CNF). Clique size s:
  sat    -- every clique has s = k (colourable: colour each clique, shared
            vertices keep their colours since t < k);
  unsat  -- one clique (seeded position) has s = k + 1 (not k-colourable);
  pert   -- a 'sat' graph plus L random edges between non-adjacent cliques
            (truth by Z3; destroys the chain's separators).
CNF: x[v][c] for vertex v, colour c; per vertex (x_v1 v ... v x_vk) and
(-x_vc v -x_vd); per edge and colour (-x_uc v -x_vc).
Parameters: L in {4, 8, 16, 32}, k in {3, 4}, t in {1, 2}, one seed each per
kind; every base also as one signed shuffle (seed 9,000,000 + index).
Routes (each through trial(), 10 CPU s): F114; V16's composite (recursion,
then F114); V21's composite (orientation step, then F114). Truth by Z3.
Frozen before inspection (manifest with hashes; F114 / V3 / V13 hashes
excluded).

Run from the repository root:
  python3 -m experiments.claude_v31_clique_chains --freeze   (once; commit)
  python3 -m experiments.claude_v31_clique_chains
Written by Opus (Claude Opus 5.5) for todo.md task V31.
"""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_f114_union as F114
import experiments.claude_v13_tuned_panel as V13
import experiments.claude_v3_transfer_panel as V3
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v31-clique-chains')
MANIFEST = OUT / 'manifest.json'
SEED = 20261214


def chain_graph(rng, L, k, t, big=None):
    nxt = iter(range(10 ** 6))
    cliques, prev = [], []
    for i in range(L):
        s = k + 1 if i == big else k
        verts = prev + [next(nxt) for _ in range(s - len(prev))]
        cliques.append(verts)
        prev = verts[-t:]
    edges = {tuple(sorted(e)) for c in cliques for e in combinations(c, 2)}
    return cliques, edges


def colouring(nverts, edges, k):
    x = lambda v, c: v * k + c + 1
    raw = [tuple(x(v, c) for c in range(k)) for v in range(nverts)]
    raw += [(-x(v, a), -x(v, b)) for v in range(nverts) for a, b in combinations(range(k), 2)]
    raw += [(-x(u, c), -x(v, c)) for u, v in sorted(edges) for c in range(k)]
    return raw


def bases():
    rng = random.Random(SEED)
    out = []
    for L in (4, 8, 16, 32):
        for k in (3, 4):
            for t in (1, 2):
                for kind in ('sat', 'unsat', 'pert'):
                    big = rng.randrange(L) if kind == 'unsat' else None
                    cliques, edges = chain_graph(rng, L, k, t, big)
                    nv = max(v for c in cliques for v in c) + 1
                    if kind == 'pert':
                        for _ in range(L):
                            i, j = sorted(rng.sample(range(L), 2))
                            if j - i < 2:
                                continue
                            edges.add(tuple(sorted((rng.choice(cliques[i]), rng.choice(cliques[j])))))
                    out.append(dict(family=f'{kind}_k{k}_t{t}', size=L, name=f'{kind}_L{L}_k{k}_t{t}',
                                    raw=colouring(nv, edges, k)))
    return out


def inputs():
    excl = {r['sha256'] for r in json.loads(F114.MANIFEST.read_text())['inputs']}
    excl |= {r['sha256'] for r in json.loads(V3.MANIFEST.read_text())['inputs']}
    excl |= {r['sha256'] for r in json.loads(V13.MANIFEST.read_text())['inputs']}
    xs, excluded = [], []
    for i, b in enumerate(bases()):
        raw = [tuple(c) for c in b['raw']]
        for shuffle in (None, 9_000_000 + i):
            src = raw if shuffle is None else [tuple(c) for c in presentation(raw, shuffle)[0]]
            h = source_hash(R.physical_normalize(src, Counter()))
            if h in excl:
                excluded.append(dict(name=b['name'], shuffle=shuffle))
                continue
            xs.append(dict(family=b['family'], size=b['size'], base=b['name'], shuffle=shuffle, raw=src, sha256=h,
                           name=b['name'] + ('' if shuffle is None else f'_s{shuffle}')))
    return xs, excluded


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs, excluded = inputs()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, budget_cpu_seconds=10,
        routes=['F114', 'V16 composite', 'V21 composite'], excluded=excluded,
        inputs=[dict(family=x['family'], size=x['size'], base=x['base'], shuffle=x['shuffle'], name=x['name'],
                     sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]), indent=1))
    print(f'froze {len(xs)} presentations, excluded {len(excluded)}')


def run():
    import experiments.claude_v16_recursive_separators as V16
    import experiments.claude_v21_orientation_route as V21
    man = json.loads(MANIFEST.read_text())
    xs, _ = inputs()
    assert [(x['name'], x['sha256']) for x in xs] == [(r['name'], r['sha256']) for r in man['inputs']]
    routes = (('f114', F114.route), ('v16', V16.composite), ('v21', V21.composite))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            truth = oracle(R.physical_normalize(x['raw'], Counter()))
            row = dict(family=x['family'], size=x['size'], base=x['base'], name=x['name'], truth=truth)
            for tag, route in routes:
                t = trial([tuple(c) for c in x['raw']], truth, route, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_status'] = t['status']
                row[f'{tag}_step'] = next((k[5:] for k in t['work'] if k.startswith('step_')
                                           and not k.startswith('step_detail')), None)
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    summary = {}
    for tag in ('f114', 'v16', 'v21'):
        by = defaultdict(list)
        for r in rows:
            by[(r['family'], r['base'])].append(r)
        s = Counter()
        for (fam, _), rs in by.items():
            v = 'SAT' if rs[0]['truth'] else 'UNSAT'
            n = sum(r[tag] for r in rs)
            s[f'{fam.split("_")[0]}|{v}|{["none", "one", "both"][n]}'] += 1
        firsts = {}
        for fam in sorted({r['family'] for r in rows}):
            bad = sorted(r['size'] for r in rows if r['family'] == fam and not r[tag])
            firsts[fam] = bad[0] if bad else None
        summary[tag] = dict(unique=dict(sorted(s.items())), first_not_decided=firsts,
                            steps=dict(Counter(r[f'{tag}_step'] for r in rows if r[tag])))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
