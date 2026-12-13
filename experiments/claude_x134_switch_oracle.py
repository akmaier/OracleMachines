"""X134: per-hole oracle switching for pair-first (SAT witness, after X65).

X65: a per-hole UP index answers every adder query (adder n = 96 recovered under load) but costs mto 5-10 %, because
45 k of 78 k queries there fall back to CDCL after a failed UP. Here X65's solve with one change, frozen before the
run: a hole whose UP query is undecided once is switched to X53's plain CDCL oracle for the rest of the run (its index
is no longer consulted). Everything else is X65's code (copied). Paired cold with X53 and X65 (RLIMIT_CPU = 10 s
each, the three arms in rotating order) on X61's 80 and X24's 246; models checked by verify_model.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x134_switch_oracle WORKDIR
  python3 -m experiments.claude_x134_switch_oracle one ARM CNF OUTDIR   (worker; ARM = x53, x65 or x134)
Written by Opus (Claude Opus 5.5) for todo.md task X134 (derived from X65).
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

import experiments.claude_x53_pair_first_revise as X53
import experiments.claude_x65_hole_oracle as X65

OUT = Path('experiments/results/x134-switch-oracle')
PROBES, SEEDS = X53.PROBES, X53.SEEDS
SEED_MODE = 'pair'


class HoleUP:
    """Unit propagation over one hole component with an index built once; query(units) -> 'conflict', a total
    model (dict var -> bool) satisfying every clause, or None when propagation leaves variables open."""

    def __init__(self, clauses):
        self.clauses = [tuple(c) for c in clauses]
        self.vars = sorted({abs(l) for c in self.clauses for l in c})
        self.occ = defaultdict(list)
        for i, c in enumerate(self.clauses):
            for l in c:
                self.occ[-l].append(i)                    # clauses that may become unit / empty when l is set true

    def query(self, units):
        val = {}
        queue = []
        for l in units:
            if val.get(abs(l)) == (l < 0):
                return 'conflict'
            if abs(l) not in val:
                val[abs(l)] = l > 0
                queue.append(l)
        for i, c in enumerate(self.clauses):              # initial units of the component itself
            if len(c) == 1:
                l = c[0]
                if val.get(abs(l)) == (l < 0):
                    return 'conflict'
                if abs(l) not in val:
                    val[abs(l)] = l > 0
                    queue.append(l)
        while queue:
            l = queue.pop()
            for i in self.occ[l]:
                c = self.clauses[i]
                free, sat = None, False
                nfree = 0
                for x in c:
                    v = val.get(abs(x))
                    if v is None:
                        nfree += 1
                        free = x
                    elif v == (x > 0):
                        sat = True
                        break
                if sat:
                    continue
                if nfree == 0:
                    return 'conflict'
                if nfree == 1:
                    val[abs(free)] = free > 0
                    queue.append(free)
        if len(val) < len(self.vars) and any(v not in val for v in self.vars):
            return None
        if not all(any(val.get(abs(x)) == (x > 0) for x in c) for c in self.clauses):
            return None
        return val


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

    oracles, switched = {}, set()

    def feasible(h, lits):
        key = (h, frozenset(lits))
        if key not in cache:
            stats['oracle_calls'] += 1
            if h not in oracles:
                oracles[h] = HoleUP(comp[h])
            r = None if h in switched else oracles[h].query([l if l in lits else -l for l in occ[h]])    # X134: switched holes skip UP
            if r is None and h not in switched:
                switched.add(h)
                stats['switched_holes'] += 1
            if r == 'conflict':
                stats['up_unsat'] += 1
                cache[key] = None
            elif r is not None:
                stats['up_sat'] += 1
                cache[key] = r
            else:
                stats['cdcl_fallback'] += 1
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



def worker(arm, cnf_path, outdir):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    st = Counter()
    model = {'x53': X53.solve, 'x65': X65.solve, 'x134': solve}[arm](cnf, st, random.Random(57))
    say(step='solve', **{k: v for k, v in st.items()})
    if model is None:
        say(final='unplaced')
        return
    name = Path(cnf_path).stem + '__' + arm
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p = Path(outdir) / f'{name}.model.json'
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    say(final='model' if ok else 'rejected', reason=why)


def call(arm, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x134_switch_oracle', 'one', arm, str(path), str(d)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    sv = next((e for e in ev if e.get('step') == 'solve'), {})
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), cpu=fin['cpu'] if fin else 10.0,
                oracle_calls=sv.get('oracle_calls'), up_sat=sv.get('up_sat'), up_unsat=sv.get('up_unsat'), cdcl_fallback=sv.get('cdcl_fallback'))


def main(work):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x24_oracle_matching as X24
    import experiments.claude_x61_larger_perturbations as X61
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'out').mkdir(exist_ok=True)
    items = []
    for fam, n, p, i, raw, pert in X61.instances():
        text = W6.dimacs([list(c) for c in pert]).encode()
        q = work / 'src' / f'x61_{fam}_{n}_{p}.cnf'
        q.write_bytes(text)
        items.append(dict(id=q.stem, panel='x61', family=fam, n=n, sha256=hashlib.sha256(text).hexdigest(), path=str(q)))
    for f, n, nm, cnf in X24.panel():
        text = W6.dimacs([list(c) for c in cnf]).encode()
        q = work / 'src' / f'x24_{f}_{n}_{nm}.cnf'
        q.write_bytes(text)
        items.append(dict(id=q.stem, panel='x24', family=f, n=n, sha256=hashlib.sha256(text).hexdigest(), path=str(q)))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as fh:
        for it, r in zip(items, ex.map(lambda t: {a: call(a, t[1]['path'], work / 'out') for a in [('x53', 'x65', 'x134'), ('x65', 'x134', 'x53'), ('x134', 'x53', 'x65')][t[0] % 3]}, enumerate(items))):
            row = dict({k: v for k, v in it.items() if k != 'path'}, **r)
            rows.append(row)
            fh.write(json.dumps(row) + '\n')
            fh.flush()
            print(json.dumps(dict(id=row['id'], **{a: (row[a]['result'], row[a]['cpu']) for a in ('x53', 'x65', 'x134')})), flush=True)
    ok = lambda r, a: r[a]['result'] == 'model'
    s = {}
    for pn in ('x61', 'x24'):
        for fam in sorted({r['family'] for r in rows if r['panel'] == pn}):
            for n in sorted({r['n'] for r in rows if r['panel'] == pn and r['family'] == fam}):
                g = [r for r in rows if (r['panel'], r['family'], r['n']) == (pn, fam, n)]
                allm = [r for r in g if all(ok(r, a) for a in ('x53', 'x65', 'x134'))]
                s[f'{pn}_{fam}_{n}'] = dict(n=len(g), **{a: sum(ok(r, a) for r in g) for a in ('x53', 'x65', 'x134')},
                                           **{f'cpu_{a}': round(sum(r[a]['cpu'] for r in allm), 2) for a in ('x53', 'x65', 'x134')}, shared=len(allm))
    s['rejected'] = sum(r[a]['result'] == 'rejected' for r in rows for a in ('x53', 'x65', 'x134'))
    s['errors'] = sum(r[a]['result'] == 'error' for r in rows for a in ('x53', 'x65', 'x134'))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(sys.argv[1])
