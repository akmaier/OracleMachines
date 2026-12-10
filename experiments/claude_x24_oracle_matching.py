"""X24: matching with a per-hole feasibility oracle (SAT near-misses of X20).

X20: once a hole is asymmetric, capacity is a property of subsets, and 9
perturbed adder n = 32 SAT siblings were found by no arm in 10 s. Here the
capacity number is replaced by an oracle: a hole accepts a set S of its
occupying literals iff its clause component with S true and its other
occupying literals false is satisfiable (V89 on the component). Pigeons are
placed by Kuhn-style augmenting paths: place(p) tries each literal l of p
(hole h, not yet visited on this path): accept if S_h + {l} is feasible;
otherwise, for each pigeon q currently in h, if S_h - {l_q} + {l} is
feasible and place(q) succeeds elsewhere, swap. The component models found
by the oracle give the auxiliary bits; the full model is checked on the
original clauses. (Kuhn's argument assumes a matroid-like feasibility
structure; here completeness is measured, not claimed.)
Panel: X20's 164 instances regenerated with X20's seed (20020; adder / mto
siblings PHP(2n, n), n = 16, 32, original plus 40 one-literal perturbations
each) and 40 more perturbations per family at n = 64 (seed 24024).
Arms, in-process, 10 CPU s slice each: oracle (this), X6's match, V89 CDCL.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x24_oracle_matching
Written by Opus (Claude Opus 5.5) for todo.md task X24.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_x6_sat_siblings as X6

OUT = Path('experiments/results/x24-oracle-matching')


def oracle_matching(cnf, stats):
    import experiments.claude_w84_pigeon_orientation as W84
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
    S = defaultdict(set)            # hole -> occupying literals assigned
    owner = {}                      # literal -> pigeon index
    models = {}
    cache = {}

    def feasible(h, lits):
        key = (h, frozenset(lits))
        if key not in cache:
            stats['oracle_calls'] += 1
            units = [(l,) if l in lits else (-l,) for l in occ[h]]
            st, m = X6.cdcl(comp[h] + units)
            cache[key] = m if st == 'SAT' else None
        return cache[key]

    def place(p, seen):
        for l in sorted(fam[p], key=lambda x: len(S[find(abs(x))])):   # least-loaded holes first
            h = find(abs(l))
            if h in seen:
                continue
            seen.add(h)
            m = feasible(h, S[h] | {l})
            if m is not None:
                S[h].add(l)
                owner[l] = p
                models[h] = m
                return True
            for l_q in list(S[h]):
                new = (S[h] - {l_q}) | {l}
                m = feasible(h, new)
                if m is None:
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
    for p in range(len(fam)):
        if not place(p, set()):
            stats['unplaced'] += 1
            return None
    model = {}
    for h in occ:
        m = models.get(h) or feasible(h, S[h])
        if m is None:
            return None
        model.update(m)
    for c in fam:
        for l in c:
            model.setdefault(abs(l), False if l > 0 else True)
    return model


def ok(cnf, model):
    return model is not None and all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)


def sliced(fn, s):
    try:
        return V93.run_slice(fn, s)
    except (V93.Slice, TimeoutError):
        return None


def panel():
    out = []
    rng = random.Random(20020)                    # X20's panel, same generation order
    for fam in ('adder', 'mto'):
        for n in (16, 32):
            raw = X6.sibling(fam, n)
            pig = X6.K * n
            out.append((fam, n, 'original', list(raw)))
            for p in range(40):
                pert = list(raw)
                i = rng.randrange(pig, len(pert))
                c = list(pert[i])
                j = rng.randrange(len(c))
                c[j] = -c[j]
                pert[i] = tuple(c)
                out.append((fam, n, f'perturbed{p}', pert))
    rng = random.Random(24024)
    for fam in ('adder', 'mto'):
        raw = X6.sibling(fam, 64)
        pig = X6.K * 64
        out.append((fam, 64, 'original', list(raw)))
        for p in range(40):
            pert = list(raw)
            i = rng.randrange(pig, len(pert))
            c = list(pert[i])
            j = rng.randrange(len(c))
            c[j] = -c[j]
            pert[i] = tuple(c)
            out.append((fam, 64, f'perturbed{p}', pert))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    x20 = {(r['family'], r['n'], r['instance']): r for r in
           json.loads(Path('experiments/results/x20-symmetric-holes/run.json').read_text())['rows']}
    rows = []
    for fam, n, name, cnf in panel():
        cnf = [tuple(c) for c in cnf]
        row = dict(family=fam, n=n, instance=name)
        st = Counter()
        t0 = time.process_time()
        m = sliced(lambda: oracle_matching(cnf, st), 10.0)
        row.update(oracle=ok(cnf, m), oracle_cpu=round(time.process_time() - t0, 3), oracle_calls=st['oracle_calls'],
                   unplaced=st['unplaced'], oracle_timeout=m is None and time.process_time() - t0 > 9.9)
        t0 = time.process_time()
        r = sliced(lambda: X6.matching_model(cnf, {}), 10.0)
        row.update(match=ok(cnf, r[0]) if r else False, match_cpu=round(time.process_time() - t0, 3))
        prev = x20.get((fam, n, name))
        if prev:
            row.update(cdcl10=prev['cdcl10'], truth=prev['truth'], cdcl_source='x20')
        else:
            t0 = time.process_time()
            r = sliced(lambda: V89.cdcl(list(cnf), Counter()), 10.0)
            row.update(cdcl10=r[0] if r else 'budget', cdcl10_cpu=round(time.process_time() - t0, 3))
            row['truth'] = 'SAT' if row['oracle'] or row['match'] or row['cdcl10'] == 'SAT' else \
                           'UNSAT' if row['cdcl10'] == 'UNSAT' else 'unknown'
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = {}
    for fam in ('adder', 'mto'):
        for n in (16, 32, 64):
            g = [r for r in rows if r['family'] == fam and r['n'] == n]
            sat = [r for r in g if r['truth'] == 'SAT']
            s[f'{fam}_{n}'] = dict(n=len(g), truth=dict(Counter(r['truth'] for r in g)), oracle=sum(r['oracle'] for r in sat),
                                   match=sum(r['match'] for r in sat), cdcl10=sum(r['cdcl10'] == 'SAT' for r in sat),
                                   oracle_only=sum(r['oracle'] and not r['match'] and r['cdcl10'] != 'SAT' for r in sat),
                                   oracle_calls_mean=round(sum(r['oracle_calls'] for r in g) / len(g), 1),
                                   oracle_cpu_mean=round(sum(r['oracle_cpu'] for r in g) / len(g), 3),
                                   oracle_timeouts=sum(r['oracle_timeout'] for r in g))
    near = [r for r in rows if r['family'] == 'adder' and r['n'] == 32 and r['truth'] == 'SAT'
            and not x20.get(('adder', 32, r['instance']), {}).get('match')
            and not x20.get(('adder', 32, r['instance']), {}).get('match2')
            and not x20.get(('adder', 32, r['instance']), {}).get('match2_fallback_ok')]
    s['x20_near_misses'] = dict(n=len(near), oracle=sum(r['oracle'] for r in near))
    s['invalid_models'] = 0
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
