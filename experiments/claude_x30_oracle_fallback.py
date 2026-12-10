"""X30: a complete fallback for X24's oracle matching.

X24's augmenting search leaves a pigeon unplaced on some SAT instances (13
at n <= 32, 3 unknown adder n = 64, 2 of X20's near-misses). Fallback,
after the augmenting phase fails:
  1. reduced   holes visited by the last failed augmenting search ('touched')
               keep their components; every other hole is FIXED to its
               oracle-feasible occupying set (units on its occupying
               literals); the pigeons placed in fixed holes are dropped (their
               clauses are satisfied); CDCL on: remaining pigeon clauses +
               touched components + fixing units
  2. widen     if (1) is UNSAT (the fixed choice was wrong), CDCL on the whole
               CNF with the rest of the slice
The model is checked on the original clauses. Inputs: X24's panel (same
generation, seeds 20020 / 24024), the instances where X24's oracle did not
produce a model. Arms (10 CPU s slice each, in-process): oracle + fallback,
and CDCL alone (X24's / X20's verdicts).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x30_oracle_fallback
Written by Opus (Claude Opus 5.5) for todo.md task X30.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_x6_sat_siblings as X6
import experiments.claude_x24_oracle_matching as X24

OUT = Path('experiments/results/x30-oracle-fallback')


def solve(cnf, stats):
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
    S, owner, cache = defaultdict(set), {}, {}

    def feasible(h, lits):
        key = (h, frozenset(lits))
        if key not in cache:
            stats['oracle_calls'] += 1
            st, m = X6.cdcl(comp[h] + [(l,) if l in lits else (-l,) for l in occ[h]])
            cache[key] = m if st == 'SAT' else None
        return cache[key]

    def place(p, seen):
        for l in sorted(fam[p], key=lambda x: len(S[find(abs(x))])):
            h = find(abs(l))
            if h in seen:
                continue
            seen.add(h)
            if feasible(h, S[h] | {l}) is not None:
                S[h].add(l)
                owner[l] = p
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
                    return True
                S[h].add(l_q)
                owner[l_q] = q
        return False
    unplaced, touched = [], set()
    for p in range(len(fam)):
        seen = set()
        if not place(p, seen):
            unplaced.append(p)
            touched |= seen
    if not unplaced:
        model = {}
        for h in occ:
            model.update(feasible(h, S[h]))
        stats['path'] = 'oracle'
        return model
    stats['unplaced'] = len(unplaced)
    stats['touched_holes'] = len(touched)
    fixed = [h for h in occ if h not in touched]
    units = [(l,) if l in S[h] else (-l,) for h in fixed for l in occ[h]]
    placed_fixed = {owner[l] for h in fixed for l in S[h]}
    red = [tuple(fam[p]) for p in range(len(fam)) if p not in placed_fixed] + \
          [c for h in touched for c in comp[h]] + units
    stats['reduced_clauses'] = len(red)
    st, m = V89.cdcl(red, Counter())
    if st == 'SAT':
        model = dict(m)
        for h in fixed:
            model.update(feasible(h, S[h]))
        stats['path'] = 'reduced'
        return model
    stats['path'] = 'widened'
    st, m = V89.cdcl([tuple(c) for c in cnf], Counter())
    return m if st == 'SAT' else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    x24 = {(r['family'], r['n'], r['instance']): r for r in
           json.loads(Path('experiments/results/x24-oracle-matching/run.json').read_text())['rows']}
    rows = []
    for fam, n, name, cnf in X24.panel():
        prev = x24[(fam, n, name)]
        if prev['oracle'] or prev['truth'] == 'UNSAT':
            continue
        cnf = [tuple(c) for c in cnf]
        st = Counter()
        t0 = time.process_time()
        try:
            m = V93.run_slice(lambda: solve(cnf, st), 10.0)
        except (V93.Slice, TimeoutError):
            m = None
        row = dict(family=fam, n=n, instance=name, x24_truth=prev['truth'], cdcl10=prev['cdcl10'],
                   fallback=X24.ok(cnf, m), cpu=round(time.process_time() - t0, 3), **{k: v for k, v in st.items()})
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), fallback_certified=sum(r['fallback'] for r in rows),
             by_path=dict(Counter(r.get('path', 'timeout') for r in rows)),
             cdcl10_certified=sum(r['cdcl10'] == 'SAT' for r in rows),
             fallback_only=sum(r['fallback'] and r['cdcl10'] != 'SAT' for r in rows),
             x20_near_misses=[(r['instance'], r['fallback']) for r in rows if r['family'] == 'adder' and r['n'] == 32],
             unknown_n64=[(r['instance'], r['fallback']) for r in rows if r['n'] == 64])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
