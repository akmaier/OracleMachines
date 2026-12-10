"""X6: is the SAT side equally reusable? Tight feasible siblings of W112 / W111.

Siblings: weak PHP(kn, n) -- exactly the available capacity (each hole takes
k) -- under W112's adder (V72 / W89 encoding) and W111's modulo totalizer
(p = 2), k = 2, n = 8 .. 64; presentations: original, one signed renaming
(V88.rename), and a one-literal perturbation (one literal of one defining
clause of one hole flipped; satisfiability is then whatever it is -- CDCL
with a long slice is the reference).
Matching-based model, from the clauses only (no generator data):
  1. pigeons   W84.pigeon_family (longest clauses on disjoint variables);
               an occupying literal = the literal as it appears there
  2. holes     connected components of the other clauses over variables;
               each pigeon literal belongs to the component of its variable
  3. capacity  per hole, the largest t such that the component with t of its
               occupying literals true (in pigeon order) and the rest false
               is satisfiable (V89 on the component; binary search)
  4. matching  b-matching pigeons -> holes within capacities (max flow)
  5. aux bits  per hole, V89 on the component with its occupying literals
               fixed by the matching (the 'reconstruction')
  6. check     verify_model on the original bytes
Arms: the matching model in-process (CPU per phase), V89 CDCL alone (10 s),
and the matching model cold (fresh process, RLIMIT_CPU = 10 s, model check
included). Reported: which phase consumes the budget.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x6_sat_siblings
Written by Opus (Claude Opus 5.5) for todo.md task X6.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x6-sat-siblings')
K = 2


def sibling(fam, n):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_w89_adder_tree_counter as W89
    import experiments.claude_w111_modulo_totalizer as W111
    m = K * n
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local = W89.adder_tree_k(vs, K, fresh)[0] if fam == 'adder' else W111.mto(vs, K, 2, fresh)[0]
        raw += [tuple(c) for c in local]
    return raw


def cdcl(clauses):
    import experiments.claude_v89_fast_cdcl as V89
    return V89.cdcl([tuple(c) for c in clauses], Counter())


def matching_model(cnf, phases):
    import networkx as nx
    import experiments.claude_w84_pigeon_orientation as W84
    t = time.process_time()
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
    comp_cls = defaultdict(list)
    for c in rest:
        comp_cls[find(abs(c[0]))].append(c)
    occ = defaultdict(list)                         # hole -> occupying literals, in pigeon order
    for c in fam:
        for l in c:
            occ[find(abs(l))].append(l)
    phases['recover'] = round(time.process_time() - t, 3)
    t = time.process_time()
    cap = {}
    for h, lits in occ.items():
        lo, hi = 0, len(lits)                      # largest t with the first t literals true satisfiable
        while lo < hi:
            mid = (lo + hi + 1) // 2
            units = [(l,) for l in lits[:mid]] + [(-l,) for l in lits[mid:]]
            if cdcl(comp_cls[h] + units)[0] == 'SAT':
                lo = mid
            else:
                hi = mid - 1
        cap[h] = lo
    phases['capacity'] = round(time.process_time() - t, 3)
    t = time.process_time()
    G = nx.DiGraph()
    for i, c in enumerate(fam):
        G.add_edge('s', ('p', i), capacity=1)
        for l in c:
            G.add_edge(('p', i), ('l', l), capacity=1)
            G.add_edge(('l', l), ('h', find(abs(l))), capacity=1)
    for h, cp in cap.items():
        G.add_edge(('h', h), 't', capacity=cp)
    val, flow = nx.maximum_flow(G, 's', 't')
    phases['matching'] = round(time.process_time() - t, 3)
    if val < len(fam):
        return None, f'matching {val} / {len(fam)}'
    t = time.process_time()
    chosen = {l for i, c in enumerate(fam) for l in c if flow[('p', i)][('l', l)] > 0}
    model = {}
    for h, lits in occ.items():
        units = [(l,) if l in chosen else (-l,) for l in lits]
        st, mdl = cdcl(comp_cls[h] + units)
        if st != 'SAT':
            phases['reconstruct'] = round(time.process_time() - t, 3)
            return None, 'reconstruction'
        model.update(mdl)
    for c in fam:
        for l in c:
            model.setdefault(abs(l), l in chosen if l > 0 else l not in chosen)
    phases['reconstruct'] = round(time.process_time() - t, 3)
    return model, None


def worker(cnf_path, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    phases = {}
    model, why = matching_model(cnf, phases)
    print(json.dumps(dict(phases=phases, cpu=round(time.process_time(), 3))), flush=True)
    if model is None:
        print(json.dumps(dict(result='declined', reason=why)), flush=True)
        return
    t = time.process_time()
    p = Path(outdir) / f'{name}.model.json'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                 true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    print(json.dumps(dict(result='certified' if ok else 'rejected', reason=why, check=round(time.process_time() - t, 3),
                          cpu=round(time.process_time(), 3))), flush=True)


def main():
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w6_cold_union as W6
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    rows = []
    for fam in ('adder', 'mto'):
        for n in (8, 16, 32, 64):
            raw = sibling(fam, n)
            rng = random.Random(f'x6:{fam}:{n}')
            pert = list(raw)
            pig = n * K
            i = rng.randrange(pig, len(pert))
            c = list(pert[i])
            j = rng.randrange(len(c))
            c[j] = -c[j]
            pert[i] = tuple(c)
            for pres, cnf in (('original', raw), ('renamed', V88.rename(raw, f'x6:{fam}:{n}')), ('perturbed', pert)):
                name = f'{fam}_{n}_{pres}'
                text = W6.dimacs([list(c) for c in cnf]).encode()
                (d / f'{name}.cnf').write_bytes(text)
                row = dict(family=fam, n=n, m=K * n, presentation=pres, clauses=len(cnf))
                phases = {}
                t0 = time.process_time()
                model, why = matching_model([tuple(c) for c in cnf], phases)
                row.update(match_phases=phases, match_cpu=round(time.process_time() - t0, 3), match_reason=why)
                if model is not None:
                    row['match_model_ok'] = all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
                t0 = time.process_time()
                try:
                    res = V93.run_slice(lambda: V89.cdcl([tuple(c) for c in cnf], Counter()), 10.0)
                except (V93.Slice, TimeoutError):
                    res = None
                row.update(cdcl10=res[0] if res else 'budget', cdcl10_cpu=round(time.process_time() - t0, 3))
                if res is None:
                    try:
                        res = V93.run_slice(lambda: V89.cdcl([tuple(c) for c in cnf], Counter()), 120.0)
                    except (V93.Slice, TimeoutError):
                        res = None
                    row['cdcl120'] = res[0] if res else 'budget'
                pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x6_sat_siblings', 'one',
                                     str(d / f'{name}.cnf'), str(d), f'{name}_cold'], capture_output=True, text=True)
                ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
                fin = next((e for e in ev if 'result' in e), None)
                ph = next((e for e in ev if 'phases' in e), None)
                row.update(cold=fin['result'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
                           cold_cpu=(fin.get('cpu') or (ph or {}).get('cpu')) if fin else None, cold_reason=fin.get('reason') if fin else None, cold_phases=ph['phases'] if ph else None,
                           cold_check=fin.get('check') if fin else None)
                rows.append(row)
                print(json.dumps(row), flush=True)
    s = {}
    for pres in ('original', 'renamed', 'perturbed'):
        g = [r for r in rows if r['presentation'] == pres]
        s[pres] = dict(n=len(g), match_ok=sum(bool(r.get('match_model_ok')) for r in g),
                       cdcl10=sum(r['cdcl10'] == 'SAT' for r in g), cold=sum(r['cold'] == 'certified' for r in g),
                       declined=dict(Counter(r['match_reason'] for r in g if r['match_reason'])))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main()
