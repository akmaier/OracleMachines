"""X39: explicit certificates for X21's binomial-PHP and scheduling residual.

X21 labelled six one-clock-open W6 sources 'no construction':
  v61 wphp_2_12, wphp_3_8, wphp_4_5     weak PHP with the binomial at-most-k
                                        (every (k+1)-subset of a hole forbidden)
  v61 / v62 sched_4_200, sched_4_400, sched_subset_4_400
                                        jobs with 3 machines each, machines of
                                        capacity k (binomial), a planted Hall
                                        violator
From the clauses only:
  pigeons  the positive clauses on distinct variables (job / pigeon clauses)
  holes    every variable lies in one pigeon clause; holes are the groups of
           variables sharing negative clauses (connected through the
           all-negative (k+1)-clauses); capacity k = clause length - 1
  violator b-matching by max flow (networkx); if it cannot place every
           pigeon, Konig's alternating reachability from an unmatched
           pigeon gives a pigeon set S whose holes H have k |H| < |S|
  proof    capacity_hall over S and H, in two modes: 'subsets' (the
           verifier checks that every (k+1)-subset clause of the hole is in
           the source -- exactly the binomial encoding; no proof lines) and,
           for the PHP sources, 'w78' (W78's generic UP-k-exclusive proof,
           identical holes sharing it by `ref`); a variable in no capacity
           clause is its own hole of capacity 1 (subsets mode, trivially)
Each certificate is checked by the standalone verifier on the source's
bytes from W6's prepared directory; CPU of construction and check.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x39_binomial_sched W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X39.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_w78_short_up_k as W78
import experiments.claude_w98_unflip as W98

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x39-binomial-sched')


def certificate(cnf, mode='subsets'):
    import networkx as nx
    pig = [c for c in cnf if all(l > 0 for l in c) and len(set(c)) == len(c)]
    neg = [c for c in cnf if all(l < 0 for l in c)]
    if not pig or not neg or len(pig) + len(neg) != len(cnf):
        return None, 'not a pigeon / binomial structure'
    parent = {}

    def find(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    for c in neg:
        for l in c[1:]:
            a, b = find(-c[0]), find(-l)
            if a != b:
                parent[a] = b
    hole_cls = defaultdict(list)
    for c in neg:
        hole_cls[find(-c[0])].append(c)
    hole_lits = defaultdict(set)
    for c in pig:
        for l in c:
            if l in parent:                               # occurs in some negative (capacity) clause
                hole_lits[find(l)].add(l)
    cap = {h: len(cls[0]) - 1 for h, cls in hole_cls.items()}
    for c in pig:                                     # a variable in no capacity clause: its own hole of capacity 1
        for l in c:
            if l not in parent:
                hole_lits[('free', l)].add(l)
                cap[('free', l)] = 1
    G = nx.DiGraph()
    for i, c in enumerate(pig):
        G.add_edge('s', ('p', i), capacity=1)
        for l in c:
            G.add_edge(('p', i), ('h', find(l) if l in parent else ('free', l)), capacity=1)
    for h in cap:
        G.add_edge(('h', h), 't', capacity=cap[h])
    val, flow = nx.maximum_flow(G, 's', 't')
    if val == len(pig):
        return None, 'all pigeons placed (no violator)'
    R = nx.DiGraph()                                  # residual graph
    for u, nbrs in flow.items():
        for v, f in nbrs.items():
            c = G[u][v]['capacity']
            if c - f > 0:
                R.add_edge(u, v)
            if f > 0:
                R.add_edge(v, u)
    reach = nx.descendants(R, 's') | {'s'}
    S = [i for i in range(len(pig)) if ('p', i) in reach]
    H = [h for h in cap if ('h', h) in reach]
    if sum(cap[h] for h in H) >= len(S):
        return None, 'Konig set not violated'
    pigeons = [list(pig[i]) for i in S]
    holes = []
    for h in H:
        vs = sorted(hole_lits[h])
        if mode == 'subsets' or isinstance(h, tuple):   # every (c + 1)-subset clause is in the source (none needed for c = |vs|)
            holes.append(dict(lits=vs, c=cap[h], subsets=True))
        else:
            local = [list(c) for c in hole_cls[h]]
            holes.append(dict(lits=vs, c=cap[h], local=local, counter='sequential', proof=W78.proof(vs, local, cap[h])))
    return dict(kind='capacity_hall', pigeons=pigeons, holes=W98.dedupe(holes)), dict(S=len(S), H=len(H), capacity=sum(cap[h] for h in H))


def main(w6dir):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    x21 = json.loads(Path('experiments/results/x21-open-census/run.json').read_text())['rows']
    targets = [r for r in x21 if r['name'] in ('wphp_2_12', 'wphp_3_8', 'wphp_4_5', 'sched_4_200', 'sched_4_400', 'sched_subset_4_400')]
    rows = []
    for r in targets:
        text = (Path(w6dir) / 'src' / f'{r["id"]}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(text)]
        for mode in (('w78', 'subsets') if r['name'].startswith('wphp') else ('subsets',)):
          t0 = time.process_time()
          cert, info = certificate(cnf, mode)
          build = round(time.process_time() - t0, 2)
          row = dict(id=r['id'], name=r['name'], mode=mode, clauses=len(cnf), build_cpu=build)
          if cert is None:
              row.update(result='declined', reason=info)
          else:
              (d / f'{r["id"]}.cnf').write_bytes(text)
              p = d / f'{r["id"]}.cert.json'
              p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
              t0 = time.process_time()
              ok, why = VC.verify(p)
              row.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t0, 2), **info,
                         proof_lines=sum(len(h.get('proof', [])) for h in cert['holes']),
                         proof_holes=sum('proof' in h for h in cert['holes']), holes=len(cert['holes']))
          rows.append(row)
          print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
