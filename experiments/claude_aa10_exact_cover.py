"""AA10: do X127's results transfer to formulas without a pigeonhole / selector generator?

Family, specified here and frozen (protocol.json committed before any input is generated):
  ec_planted   exact cover by triples: universe U = {1..u}, u divisible by 3; a hidden partition of U into triples plus
               2u/3 further random triples (seeded); variables x_T per triple; clauses: for each element, (OR of the
               triples containing it) and pairwise (-x_T v -x_T') for triples sharing it. SAT (the hidden partition).
  ec_parity    the same with u = 1 mod 3 and u random triples: UNSAT by counting (no exact cover of a set whose size is
               not divisible by 3), a parity-type obstruction with no pigeonhole generator
  col_planted  scheduling as graph 3-colouring: n jobs, slots {0, 1, 2}; one-hot per job (at least one, pairwise at most
               one); a hidden 3-colouring and random edges between different colour classes, average degree 4.2. SAT.
  col_dense    random graph G(n, p) with average degree 6 (above the 3-colourability threshold); truth from a long
               CDCL run (300 s), unknown if it does not finish
Sizes: ec u in {24, 30, 36, 42, 48} (planted) and {25, 31, 37, 43, 49} (parity); col n in {40, 50, 60, 70, 80};
one seed per base ('aa10:family:size'), 20 bases, each presented by its own bytes only.
Arms (unchanged, manifests checked): v7j (experiments/claude_x125_policy_v7i.py), v7 (experiments/claude_x105_policy_v7.py),
cold V89 CDCL; one cold process per arm per base, RLIMIT_CPU = 10 s, truth withheld. Every decision here is discovery:
no arm receives the generator or its hidden solution.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_aa10_exact_cover freeze
  python3 -m experiments.claude_aa10_exact_cover run WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task AA10.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/aa10-exact-cover')
PROTOCOL = OUT / 'protocol.json'
EC_PLANTED = (24, 30, 36, 42, 48)
EC_PARITY = (25, 31, 37, 43, 49)
COL = (40, 50, 60, 70, 80)


def exact_cover(u, ntriples, planted, seed):
    rng = random.Random(seed)
    U = list(range(1, u + 1))
    triples = []
    if planted:
        perm = U[:]
        rng.shuffle(perm)
        triples += [tuple(sorted(perm[i:i + 3])) for i in range(0, u, 3)]
    while len(triples) < (u // 3 if planted else 0) + ntriples:
        t = tuple(sorted(rng.sample(U, 3)))
        if t not in triples:
            triples.append(t)
    rng.shuffle(triples)
    cnf = []
    for e in U:
        ts = [i + 1 for i, t in enumerate(triples) if e in t]
        cnf.append(tuple(ts) if ts else ())
        cnf += [(-a, -b) for i, a in enumerate(ts) for b in ts[i + 1:]]
    return [c for c in cnf if c] + ([()] if any(not c for c in cnf) else [])


def coloring(n, planted, seed, avg_deg):
    rng = random.Random(seed)
    col = [rng.randrange(3) for _ in range(n)]
    edges = set()
    target = int(avg_deg * n / 2)
    while len(edges) < target:
        a, b = rng.sample(range(n), 2)
        if planted and col[a] == col[b]:
            continue
        edges.add((min(a, b), max(a, b)))
    x = lambda v, c: 3 * v + c + 1
    cnf = []
    for v in range(n):
        cnf.append(tuple(x(v, c) for c in range(3)))
        cnf += [(-x(v, c), -x(v, d)) for c in range(3) for d in range(c + 1, 3)]
    for a, b in sorted(edges):
        cnf += [(-x(a, c), -x(b, c)) for c in range(3)]
    return cnf


def bases():
    out = []
    for u in EC_PLANTED:
        out.append((f'ec_planted_{u}', 'ec_planted', exact_cover(u, 2 * u // 3, True, f'aa10:ec_planted:{u}'), True))
    for u in EC_PARITY:
        out.append((f'ec_parity_{u}', 'ec_parity', exact_cover(u, u, False, f'aa10:ec_parity:{u}'), False))
    for n in COL:
        out.append((f'col_planted_{n}', 'col_planted', coloring(n, True, f'aa10:col_planted:{n}', 4.2), True))
    for n in COL:
        out.append((f'col_dense_{n}', 'col_dense', coloring(n, False, f'aa10:col_dense:{n}', 6.0), None))
    return out


def freeze():
    import experiments.claude_u1_union as U
    import experiments.claude_x105_policy_v7 as X105
    import experiments.claude_x125_policy_v7i as X125
    OUT.mkdir(parents=True, exist_ok=True)
    proto = dict(task='AA10', module='experiments/claude_aa10_exact_cover.py', module_sha256=U.file_hash('experiments/claude_aa10_exact_cover.py'),
                 arms=dict(v7j=dict(module='experiments/claude_x125_policy_v7i.py', manifest_sha256=U.file_hash(str(X125.MANIFEST))),
                           v7=dict(module='experiments/claude_x105_policy_v7.py', manifest_sha256=U.file_hash(str(X105.MANIFEST))),
                           cdcl='experiments/claude_x109_local_search.py worker cdcl'),
                 families=dict(ec_planted=list(EC_PLANTED), ec_parity=list(EC_PARITY), col_planted=list(COL), col_dense=list(COL)),
                 seeds="'aa10:family:size'", budget='one cold process per arm per base, RLIMIT_CPU = 10 s, truth withheld',
                 truth='planted families SAT by construction; ec_parity UNSAT by counting; col_dense from a 300 s CDCL run (unknown if unfinished)')
    PROTOCOL.write_text(json.dumps(proto, indent=1))
    print(PROTOCOL.read_text())


def call_policy(mod, cnf, d, name):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), 'None', str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), route=(fin or {}).get('route'),
                cpu=fin['cpu'] if fin else 10.0, answer=(fin or {}).get('answer'))


def long_cdcl(path, d):
    code = ('import sys, json, resource; sys.path[:0] = [".", "verifier"]; resource.setrlimit(resource.RLIMIT_CPU, (300, 301)); '
            'import experiments.claude_x109_local_search as X; import resource as R; R.setrlimit = lambda *a, **k: None; '
            f'X.worker("cdcl", "{path}", "{d}")')
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-c', code], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return dict(result=fin['final'] if fin else 'timeout', cpu=fin['cpu'] if fin else 300.0)


def run(work):
    import experiments.claude_u1_union as U
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x105_policy_v7 as X105
    import experiments.claude_x109_local_search as X109
    import experiments.claude_x125_policy_v7i as X125
    proto = json.loads(PROTOCOL.read_text())
    assert proto['module_sha256'] == U.file_hash('experiments/claude_aa10_exact_cover.py'), 'module changed after freezing'
    for m in (X105.MANIFEST, X125.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'out').mkdir(exist_ok=True)
    items = []
    for bid, fam, cnf, truth in bases():
        text = W6.dimacs([list(c) for c in cnf]).encode()
        p = work / 'src' / f'{bid}.cnf'
        p.write_bytes(text)
        items.append(dict(id=bid, family=fam, truth=truth, clauses=len(cnf), sha256=hashlib.sha256(text).hexdigest(), path=str(p)))

    def one(t):
        i, it = t
        res = {}
        for a in (('v7j', 'v7', 'cdcl') if i % 2 == 0 else ('cdcl', 'v7', 'v7j')):
            if a == 'cdcl':
                r = X109.call('cdcl', it['path'], work / 'out')
                res[a] = dict(result={'model': 'certified', 'refutation': 'certified'}.get(r['result'], r['result']), cpu=r['cpu'],
                              answer=True if r['result'] == 'model' else (False if r['result'] == 'refutation' else None))
            else:
                res[a] = call_policy('experiments.claude_x125_policy_v7i' if a == 'v7j' else 'experiments.claude_x105_policy_v7', it['path'], work / 'out', f"{it['id']}__{a}")
        truth = it['truth']
        if truth is None:
            lc = long_cdcl(it['path'], work / 'out')
            truth = True if lc['result'] == 'model' else (False if lc['result'] == 'refutation' else None)
            res['long_cdcl'] = lc
        return dict({k: v for k, v in it.items() if k != 'path'}, truth_used=truth, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, enumerate(items)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], truth=r['truth_used'], **{a: (r[a]['result'], r[a].get('route'), r[a]['cpu']) for a in ('v7j', 'v7', 'cdcl')})), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r[a].get('answer') is not None and r['truth_used'] is not None and bool(r[a]['answer']) != r['truth_used']
    s = dict(bases=len(rows), truth=dict(sat=sum(r['truth_used'] is True for r in rows), unsat=sum(r['truth_used'] is False for r in rows),
                                        unknown=sum(r['truth_used'] is None for r in rows)),
             certified={a: sum(ok(r, a) for r in rows) for a in ('v7j', 'v7', 'cdcl')}, wrong={a: sum(wrong(r, a) for r in rows) for a in ('v7j', 'v7', 'cdcl')},
             by_family={fam: {a: sum(ok(r, a) for r in rows if r['family'] == fam) for a in ('v7j', 'v7', 'cdcl')} for fam in ('ec_planted', 'ec_parity', 'col_planted', 'col_dense')},
             v7j_not_cdcl=[r['id'] for r in rows if ok(r, 'v7j') and not ok(r, 'cdcl')], cdcl_not_v7j=[r['id'] for r in rows if ok(r, 'cdcl') and not ok(r, 'v7j')],
             v7j_not_v7=[r['id'] for r in rows if ok(r, 'v7j') and not ok(r, 'v7')], v7_not_v7j=[r['id'] for r in rows if ok(r, 'v7') and not ok(r, 'v7j')],
             routes_v7j=dict(__import__('collections').Counter(r['v7j']['route'] for r in rows if ok(r, 'v7j'))))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
