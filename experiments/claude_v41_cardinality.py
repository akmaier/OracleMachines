"""V41: cardinality (pigeonhole) reasoning with a checked counting certificate.

Certificate (P, H):
  P -- all-positive source clauses ("pigeons"), pairwise variable-disjoint;
  H -- "holes": sets of variables, each pairwise excluded by negative binary
       source clauses (-a v -b), covering every variable of every pigeon
       exactly once;
  |P| > |H|.
Soundness: each pigeon needs a true variable; the pigeons' variables are
distinct, so at least |P| of them are true; each hole holds at most one true
variable, so at most |H| are true -- contradiction.
Search: pigeons = positive clauses; two pigeons conflict if every variable of
each has an excluded partner in the other; a greedy clique over conflicting
pigeons (seeded from each pigeon, capped) gives P; holes by greedy clique
cover of P's variables in the exclusion graph, at most one variable per pigeon
in a hole (a pigeon's own at-most-one clauses would otherwise swallow it);
seeds by conflict degree, clique growth by common-neighbour count; accept
if |P| > |H|.
check(): independent re-verification of every condition on the source.
Inputs: PHP(n+1, n) for n = 2 … 20; V31's clique colourings; every input of
V38's panels as false-positive controls (trial() checks truth).

Run from the repository root: python3 -m experiments.claude_v41_cardinality
Written by Opus (Claude Opus 5.5) for todo.md task V41.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path

import experiments.claude_v38_cdcl_vs_union as V38
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import php
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v41-cardinality')
SEEDS = 64


def find(cnf):
    excl = defaultdict(set)
    for c in cnf:
        if len(c) == 2 and c[0] < 0 and c[1] < 0:
            a, b = -c[0], -c[1]
            excl[a].add(b)
            excl[b].add(a)
    pig = [tuple(sorted(c)) for c in cnf if len(c) >= 2 and all(l > 0 for l in c)]
    if not pig or not excl:
        return None
    pig = list(dict.fromkeys(pig))

    def conflict(p, q):
        if set(p) & set(q):
            return False
        return all(excl[v] & set(q) for v in p) and all(excl[v] & set(p) for v in q)

    nb = {i: [j for j in range(len(pig)) if j != i and conflict(pig[i], pig[j])] for i in range(len(pig))} \
        if len(pig) <= 2000 else None
    if nb is None:
        return None
    order = sorted(range(len(pig)), key=lambda i: -len(nb[i]))
    for start in order[:SEEDS]:
        P = [start]
        for j in sorted(nb[start], key=lambda j: -len(set(nb[j]) & set(nb[start]))):
            if all(j in nb[i] for i in P):
                P.append(j)
        if len(P) < 2:
            continue
        owner = {v: i for i in P for v in pig[i]}
        holes = []
        for v in sorted(owner):
            for h in holes:
                if all(u in excl[v] and owner[u] != owner[v] for u in h):
                    h.append(v)
                    break
            else:
                holes.append([v])
        P = [pig[i] for i in P]
        if len(P) > len(holes):
            return dict(pigeons=[list(p) for p in P], holes=holes)
    return None


def check(cnf, cert):
    clauses = {frozenset(c) for c in cnf}
    P, H = cert['pigeons'], cert['holes']
    seen = set()
    for p in P:
        if frozenset(p) not in clauses or any(v <= 0 for v in p) or set(p) & seen:
            return False
        seen |= set(p)
    covered = [v for h in H for v in h]
    if sorted(covered) != sorted(seen):
        return False
    for h in H:
        for i, a in enumerate(h):
            for b in h[i + 1:]:
                if frozenset((-a, -b)) not in clauses:
                    return False
    return len(P) > len(H)


def route(raw, work):
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    cert = find(cnf)
    if cert is None:
        return None, None
    if not check(cnf, cert):
        work['v41_check_failed'] += 1
        return None, None
    work['v41_pigeons'] += len(cert['pigeons'])
    work['v41_holes'] += len(cert['holes'])
    work['step_v41_cardinality'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for n in range(2, 21):
            t = trial(php(n + 1, n), False, route, cutoff=True)
            row = dict(group='php', name=f'php_{n + 1}_{n}', truth=False, decided=t['answer'] is not None,
                       cpu=round(t['cpu_seconds'], 3), pigeons=t['work']['v41_pigeons'], holes=t['work']['v41_holes'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            print(json.dumps(row), flush=True)
        for grp, panel, name, raw, truth, union, ucpu in V38.items():
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            row = dict(group=grp, panel=panel, name=name, truth=truth, decided=t['answer'] is not None,
                       cpu=round(t['cpu_seconds'], 3), pigeons=t['work']['v41_pigeons'],
                       holes=t['work']['v41_holes'], status=t['status'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            if row['decided']:
                print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        s[f'{r["group"]}|inputs'] += 1
        s[f'{r["group"]}|decided'] += r['decided']
        s[f'{r["group"]}|budget'] += r.get('status') == 'budget'
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(sorted(s.items())), rows=rows), indent=1))
    print(json.dumps(dict(sorted(s.items())), indent=1))


if __name__ == '__main__':
    main()
