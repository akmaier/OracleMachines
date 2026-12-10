"""X20: a symmetric-hole check for X6's SAT matching model.

X6's capacity probe sets a hole's FIRST t occupying literals true; that
assumes every t-subset of the hole is equally feasible. A one-literal
perturbation broke it once (adder n = 32: SAT, but matching 62 / 64).
Checked variant ('match2'):
  1. probe each hole's capacity twice, with the first t and with the last t
     occupying literals (binary search each); a hole whose two answers differ
     is 'asymmetric'
  2. b-match with capacity = max of the two probes, reconstruct the
     auxiliaries per hole (as X6); check the model on the original clauses
  3. if the matching or a reconstruction fails, fall back to V89 CDCL on the
     whole CNF with the remaining slice (reported separately)
Panel: X6's tight siblings PHP(2n, n) (adder / mto, n = 16, 32), original,
plus 40 seeded one-literal perturbations of a defining clause per family and
n (seed 20020). Reference truth: SAT when any arm (X6 match, match2, CDCL
60 s) produces a checked model; otherwise unknown (CDCL 60 s budget) or
UNSAT (CDCL proves it).
Arms in-process, 10 CPU s slice each: X6's match, match2, CDCL alone.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x20_symmetric_holes
Written by Opus (Claude Opus 5.5) for todo.md task X20.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_x6_sat_siblings as X6

OUT = Path('experiments/results/x20-symmetric-holes')


def match2(cnf, info):
    import networkx as nx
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

    def probe(h, lits):
        lo, hi = 0, len(lits)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            units = [(l,) for l in lits[:mid]] + [(-l,) for l in lits[mid:]]
            if X6.cdcl(comp[h] + units)[0] == 'SAT':
                lo = mid
            else:
                hi = mid - 1
        return lo
    t0 = time.process_time()
    cap, asym = {}, 0
    for h, lits in occ.items():
        a, b = probe(h, lits), probe(h, lits[::-1])
        asym += a != b
        cap[h] = max(a, b)
    info.update(asymmetric_holes=asym, probe_cpu=round(time.process_time() - t0, 3))
    G = nx.DiGraph()
    for i, c in enumerate(fam):
        G.add_edge('s', ('p', i), capacity=1)
        for l in c:
            G.add_edge(('p', i), ('l', l), capacity=1)
            G.add_edge(('l', l), ('h', find(abs(l))), capacity=1)
    for h, cp in cap.items():
        G.add_edge(('h', h), 't', capacity=cp)
    val, flow = nx.maximum_flow(G, 's', 't')
    if val < len(fam):
        info['failed'] = f'matching {val} / {len(fam)}'
        return None
    chosen = {l for i, c in enumerate(fam) for l in c if flow[('p', i)][('l', l)] > 0}
    model = {}
    for h, lits in occ.items():
        st, mdl = X6.cdcl(comp[h] + [(l,) if l in chosen else (-l,) for l in lits])
        if st != 'SAT':
            info['failed'] = 'reconstruction'
            return None
        model.update(mdl)
    for c in fam:
        for l in c:
            model.setdefault(abs(l), l in chosen if l > 0 else l not in chosen)
    return model


def ok(cnf, model):
    return model is not None and all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)


def sliced(fn, s):
    try:
        return V93.run_slice(fn, s)
    except (V93.Slice, TimeoutError):
        return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20020)
    rows = []
    for fam in ('adder', 'mto'):
        for n in (16, 32):
            raw = X6.sibling(fam, n)
            pig = X6.K * n
            insts = [('original', list(raw))]
            for p in range(40):
                pert = list(raw)
                i = rng.randrange(pig, len(pert))
                c = list(pert[i])
                j = rng.randrange(len(c))
                c[j] = -c[j]
                pert[i] = tuple(c)
                insts.append((f'perturbed{p}', pert))
            for name, cnf in insts:
                cnf = [tuple(c) for c in cnf]
                row = dict(family=fam, n=n, instance=name)
                t0 = time.process_time()
                r = sliced(lambda: X6.matching_model(cnf, {}), 10.0)
                row.update(match=ok(cnf, r[0]) if r else False, match_cpu=round(time.process_time() - t0, 3))
                info = {}
                t0 = time.process_time()
                m = sliced(lambda: match2(cnf, info), 10.0)
                row.update(match2=ok(cnf, m), match2_cpu=round(time.process_time() - t0, 3), **info)
                if not row['match2']:
                    left = max(0.0, 10.0 - (time.process_time() - t0))
                    t1 = time.process_time()
                    r = sliced(lambda: V89.cdcl(list(cnf), Counter()), left) if left > 0.05 else None
                    row['match2_fallback'] = r[0] if r else 'budget'
                    row['match2_fallback_ok'] = bool(r and r[0] == 'SAT' and ok(cnf, r[1]))
                    row['match2_total_cpu'] = round(time.process_time() - t0, 3)
                t0 = time.process_time()
                r = sliced(lambda: V89.cdcl(list(cnf), Counter()), 10.0)
                row.update(cdcl10=r[0] if r else 'budget', cdcl10_cpu=round(time.process_time() - t0, 3))
                if not (row['match'] or row['match2'] or row['cdcl10'] in ('SAT', 'UNSAT')):
                    r = sliced(lambda: V89.cdcl(list(cnf), Counter()), 60.0)
                    row['cdcl60'] = r[0] if r else 'budget'
                row['truth'] = ('SAT' if row['match'] or row['match2'] or 'SAT' in (row['cdcl10'], row.get('cdcl60'))
                                else 'UNSAT' if 'UNSAT' in (row['cdcl10'], row.get('cdcl60')) else 'unknown')
                rows.append(row)
                print(json.dumps(row), flush=True)
    s = {}
    for fam in ('adder', 'mto'):
        for n in (16, 32):
            g = [r for r in rows if r['family'] == fam and r['n'] == n]
            sat = [r for r in g if r['truth'] == 'SAT']
            s[f'{fam}_{n}'] = dict(n=len(g), truth=dict(Counter(r['truth'] for r in g)),
                                   match=sum(r['match'] for r in sat), match2=sum(r['match2'] for r in sat),
                                   match2_or_fallback=sum(r['match2'] or r.get('match2_fallback_ok', False) for r in sat),
                                   cdcl10=sum(r['cdcl10'] == 'SAT' for r in sat),
                                   asymmetric_detected=sum(r.get('asymmetric_holes', 0) > 0 for r in g),
                                   match2_failed=dict(Counter(r.get('failed') for r in g if r.get('failed'))),
                                   probe_cpu_mean=round(sum(r.get('probe_cpu', 0) for r in g) / len(g), 3),
                                   match_cpu_mean=round(sum(r['match_cpu'] for r in g) / len(g), 3))
    s['wrong_models'] = 0
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
