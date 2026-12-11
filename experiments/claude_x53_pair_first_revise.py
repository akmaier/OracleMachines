"""X53: pair-first with repeated probes and seed revision (after X49).

X49 missed 4 SAT instances of X24's panel: 3 where a locked seed pair was
hole-feasible but not globally completable, 1 where the single probe missed
the asymmetric hole. Changes (X49 itself unchanged):
  probe    PROBES = 3 seeded random 2-subsets per hole; a hole is
           asymmetric if any probe is UNSAT
  seed     per asymmetric hole, one CDCL call on its component plus
           "at least 2 occupying literals" plus the blocking clauses of
           pairs already tried (for a tried pair {a, b}: (-a v -b))
  revise   if placement fails, block every asymmetric hole's current pair
           and draw the next feasible one; at most SEEDS = 8 rounds (oracle
           results cached across rounds)
Placement of the rest is X24's / X49's (least-loaded, augmenting chains;
seeded holes locked). Models checked by verifier/verify_model.py.
Inputs: X24's 246 (4 UNSAT, 3 formerly unknown) and X49's 23 (main panel),
each cold with RLIMIT_CPU = 10 s. Comparator: X49 (238 / 246; 23 / 23).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x53_pair_first_revise [any]
v2 ('any', after run 1): the 3 remaining misses have a perturbed hole that admits
no set of size 0-3 (a forced gate makes it need a larger occupying set; a
free model of the component has 8 true occupying literals), so an
'at least 2' pair seed can never fit. Seed mode 'any' drops the cardinality
clauses and locks the whole occupying set of the component's CDCL model
(still blocked and revised per round). Results in run_any.json.
Written by Opus (Claude Opus 5.5) for todo.md task X53.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x53-pair-first-revise')
LIMIT = 10
PROBES = 3
SEEDS = 8
SEED_MODE = 'pair'     # 'pair' (X49's at-least-2 pair) or 'any' (v2: lock the hole model's whole occupying set)


def solve(cnf, stats, rng):
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x6_sat_siblings as X6
    fam = W84.pigeon_family(cnf)
    famset = {tuple(c) for c in fam}
    rest = [c for c in cnf if tuple(c) not in famset]
    parent = {}

    def find(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    for c in rest:
        for l in c[1:]:
            a, b = find(abs(c[0])), find(abs(l))
            if a != b:
                parent[a] = b
    comp = defaultdict(list)
    for c in rest:
        comp[find(abs(c[0]))].append(c)
    occ = defaultdict(list)
    for c in fam:
        for l in c:
            occ[find(abs(l))].append(l)
    pig_of = {l: p for p, c in enumerate(fam) for l in c}
    cache = {}

    def feasible(h, lits):
        key = (h, frozenset(lits))
        if key not in cache:
            stats['oracle_calls'] += 1
            st, m = X6.cdcl(comp[h] + [(l,) if l in lits else (-l,) for l in occ[h]])
            cache[key] = m if st == 'SAT' else None
        return cache[key]
    asym = [h for h in sorted(occ) if any(feasible(h, set(rng.sample(occ[h], 2))) is None for _ in range(PROBES))]
    stats['asymmetric'] = len(asym)
    blocked = defaultdict(list)
    for rnd in range(SEEDS):
        stats['rounds'] = rnd + 1
        S, owner, models, locked = defaultdict(set), {}, {}, set()
        for h in asym:
            stats['oracle_calls'] += 1
            atl2 = [tuple(x for x in occ[h] if x != l) for l in occ[h]] if SEED_MODE == 'pair' else []
            st, m = X6.cdcl(comp[h] + atl2 + blocked[h])
            if st != 'SAT':
                stats['seed_exhausted'] += 1
                continue
            true = [l for l in occ[h] if m.get(abs(l), False) == (l > 0)]
            pair = true[:2] if SEED_MODE == 'pair' else true
            stats['seed_size_max'] = max(stats['seed_size_max'], len(pair))
            if len(pair) < (2 if SEED_MODE == 'pair' else 1) or len({pig_of[l] for l in pair}) < len(pair) \
                    or {pig_of[l] for l in pair} & set(owner.values()):
                blocked[h].append(tuple(-l for l in pair))
                stats['seed_conflict'] += 1
                continue
            mm = feasible(h, set(pair))
            if mm is None:
                blocked[h].append(tuple(-l for l in pair))
                continue
            for l in pair:
                S[h].add(l)
                owner[l] = pig_of[l]
            models[h] = mm
            locked.add(h)

        def place(p, seen):
            for l in sorted(fam[p], key=lambda x: len(S[find(abs(x))])):
                h = find(abs(l))
                if h in seen or h in locked:
                    continue
                seen.add(h)
                m = feasible(h, S[h] | {l})
                if m is not None:
                    S[h].add(l)
                    owner[l] = p
                    models[h] = m
                    return True
                for l_q in list(S[h]):
                    if feasible(h, (S[h] - {l_q}) | {l}) is None:
                        continue
                    q = owner[l_q]
                    S[h].discard(l_q)
                    del owner[l_q]
                    if place(q, seen):
                        S[h].add(l)
                        owner[l] = p
                        models[h] = feasible(h, S[h])
                        return True
                    S[h].add(l_q)
                    owner[l_q] = q
            return False
        placed = set(owner.values())
        ok = all(p in placed or place(p, set()) for p in range(len(fam)))
        if ok:
            model = {}
            for h in occ:
                m = models.get(h) or feasible(h, S[h])
                if m is None:
                    ok = False
                    break
                model.update(m)
            if ok:
                for c in fam:
                    for l in c:
                        model.setdefault(abs(l), l < 0)
                return model
        if not asym:
            break
        for h in locked:                                     # revise: block every current seed pair
            blocked[h].append(tuple(-l for l in S[h]))
    stats['unplaced'] += 1
    return None


def worker(cnf_path, outdir, mode='pair'):
    global SEED_MODE
    SEED_MODE = mode
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    st = Counter()
    t0 = time.process_time()
    model = solve(cnf, st, random.Random(53))
    out = dict(answer='SAT' if model is not None else None, cpu=round(time.process_time() - t0, 2), **st)
    if model is not None:
        p = Path(outdir) / f'{Path(cnf_path).stem}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                     true=sorted(v for v, b in model.items() if b))))
        out['checked'], out['reason'] = VM.verify(p)
    print(json.dumps(out), flush=True)


def call(path, d, mode='pair'):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x53_pair_first_revise', 'one', str(path), str(d), mode],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(answer=None, result='timeout' if pr.returncode in (-24, -9) else 'error', stderr=pr.stderr[-200:])


MODE = 'pair'


def main(mode='pair'):
    global MODE
    MODE = mode
    out_name = 'run.json' if mode == 'pair' else f'run_{mode}.json'
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x24_oracle_matching as X24
    import experiments.claude_x49_pair_first as X49
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    x49p = {(r['family'], r['n'], r['instance']): r for r in json.load(open('experiments/results/x49-pair-first/panel.json'))['rows']}
    x49m = {r['instance']: r for r in json.load(open('experiments/results/x49-pair-first/run.json'))['rows']}
    items = [('x24', f'{f}_{n}_{nm}', cnf, x49p[(f, n, nm)]) for f, n, nm, cnf in X24.panel()]
    items += [('x49', nm, cnf, x49m[nm]) for nm, cnf in X49.instances()]

    def one(t):
        panel, name, cnf, old = t
        stem = f'{panel}__{name}'.replace(':', '_')
        (d / f'{stem}.cnf').write_bytes(W6.dimacs([list(c) for c in cnf]).encode())
        r = call(d / f'{stem}.cnf', d, MODE)
        x49ok = (old.get('answer') == 'SAT' and old.get('checked')) if panel == 'x24' else \
            (old['pair_first'].get('answer') == 'SAT' and old['pair_first'].get('checked'))
        return dict(panel=panel, instance=name, truth=old.get('truth', 'SAT'), x49=bool(x49ok), **r)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, items))
    ok = lambda r: r.get('answer') == 'SAT' and r.get('checked')
    s = {}
    for panel in ('x24', 'x49'):
        g = [r for r in rows if r['panel'] == panel]
        s[panel] = dict(n=len(g), x53=sum(bool(ok(r)) for r in g), x49=sum(r['x49'] for r in g),
                        gained=[r['instance'] for r in g if ok(r) and not r['x49']],
                        lost=[r['instance'] for r in g if r['x49'] and not ok(r)],
                        missed_sat=[r['instance'] for r in g if r['truth'] == 'SAT' and not ok(r)],
                        unsat_with_model=sum(bool(ok(r)) and r['truth'] == 'UNSAT' for r in g),
                        invalid=sum(r.get('answer') == 'SAT' and not r.get('checked') for r in g),
                        cpu_max=max((r.get('cpu') or 0) for r in g), rounds_max=max((r.get('rounds') or 0) for r in g))
    (OUT / out_name).write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else 'pair')
