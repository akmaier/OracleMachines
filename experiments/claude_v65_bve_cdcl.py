"""V65: bounded variable elimination before CDCL (a measured alternative).

Pure-Python CDCL (V36) dominates the dispatch's CPU. `preprocess` applies
  * subsumption (forward, clause-by-clause with occurrence lists), and
  * bounded variable elimination: v is eliminated when pos(v) + neg(v) <=
    MAX_OCC, every non-tautological resolvent has <= MAX_LEN literals, and
    there are no more resolvents than removed clauses;
then V36's CDCL runs on the reduced formula.
Proof: each resolvent is RUP with respect to the clauses it came from, and
the reduced formula is a subset of original + resolvents, so
  resolvents (in elimination order) + CDCL's proof
is a RUP refutation of the ORIGINAL formula; it is checked by V18 against the
original. SAT: eliminated variables are assigned in reverse elimination order
to satisfy their removed clauses; trial() checks the model on the original.
Inputs: V48's budget misses (585), a seeded sample of 300 of its CDCL-decided
inputs, and V49's random 3-CNF (n = 100-300, 5 seeds). Comparator: V36 alone.
10 CPU s each via trial().

Run from the repository root: python3 -m experiments.claude_v65_bve_cdcl
Written by Opus (Claude Opus 5.5) for todo.md task V65.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v36_cdcl_rup as V36
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import clause
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v65-bve-cdcl')
MAX_OCC = 10
MAX_LEN = 20
SAMPLE = 300


def preprocess(cnf, work):
    cls = {i: frozenset(c) for i, c in enumerate(cnf)}
    occ = defaultdict(set)
    for i, c in cls.items():
        for l in c:
            occ[l].add(i)
    nxt = [len(cnf)]

    def remove(i):
        for l in cls[i]:
            occ[l].discard(i)
        del cls[i]

    def add(c):
        i = nxt[0]
        nxt[0] += 1
        cls[i] = c
        for l in c:
            occ[l].add(i)
        return i
    # subsumption: for each clause, look for supersets through its rarest literal
    for i in sorted(cls, key=lambda i: len(cls[i])):
        if i not in cls:
            continue
        c = cls[i]
        rare = min(c, key=lambda l: len(occ[l]))
        for j in list(occ[rare]):
            if j != i and j in cls and len(cls[j]) >= len(c) and c <= cls[j]:
                remove(j)
                work['v65_subsumed'] += 1
    lemmas, elim = [], []
    vs = sorted({abs(l) for c in cls.values() for l in c}, key=lambda v: len(occ[v]) * len(occ[-v]))
    for v in vs:
        P, N = list(occ[v]), list(occ[-v])
        if not P and not N:
            continue
        if len(P) + len(N) > MAX_OCC:
            continue
        res, ok = [], True
        for i in P:
            for j in N:
                r = (cls[i] - {v}) | (cls[j] - {-v})
                if any(-l in r for l in r):
                    continue
                if len(r) > MAX_LEN:
                    ok = False
                    break
                res.append(r)
            if not ok or len(res) > len(P) + len(N):
                ok = False
                break
        if not ok:
            continue
        removed = [cls[i] for i in P + N]
        for i in P + N:
            remove(i)
        for r in dict.fromkeys(res):
            lemmas.append(tuple(sorted(r)))
            add(r)
            if not r:
                elim.append((v, removed))
                return [()], lemmas, elim
        elim.append((v, removed))
        work['v65_eliminated'] += 1
    return [tuple(sorted(c)) for c in cls.values()], lemmas, elim


def route(raw, work):
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    reduced, lemmas, elim = preprocess(cnf, work)
    work['v65_lemmas'] += len(lemmas)
    if () in reduced:
        status, out = 'UNSAT', []
    elif not reduced:
        status, out = 'SAT', {}
    else:
        status, out = V36.cdcl(reduced, work)
    if status == 'SAT':
        model = dict(out)
        for v, removed in reversed(elim):
            model[v] = False
            if not all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in removed):
                model[v] = True
        work['step_v65_sat'] += 1
        return True, {abs(l): model.get(abs(l), False) for c in raw for l in c}
    proof = lemmas + [tuple(c) for c in out]
    if not proof or proof[-1] != ():
        proof.append(())
    if not V18.check(cnf, proof)[0]:
        work['v65_proof_rejected'] += 1
        return None, None
    work['v65_proof_lines'] += len(proof)
    work['step_v65_unsat'] += 1
    return False, None


def items():
    import experiments.claude_v48_ordered_certified as V48
    run = {(r['group'], r['name']): r for r in json.loads((V48.OUT / 'run.json').read_text())['rows']}
    xs = V48.items()
    miss = [x for x in xs if not run[(x[0], x[2])]['decided']]
    cdcl = [x for x in xs if run[(x[0], x[2])]['step'] in ('v36_cdcl_sat', 'v36_cdcl_unsat')]
    rng = random.Random(65)
    out = [('v48_miss',) + x for x in miss] + [('v48_cdcl',) + x for x in rng.sample(cdcl, SAMPLE)]
    import experiments.claude_v42_certified as V42
    rng = random.Random(49)                       # V49's instances, regenerated
    for n in (100, 150, 200, 250, 300):
        for s in range(5):
            raw = [clause(rng, list(range(1, n + 1))) for _ in range(round(4.26 * n))]
            out.append(('v49', 'random', '4.26', f'random_{n}_{s}', raw, None))
    v49 = {r['name']: r['truth'] for r in json.loads(Path('experiments/results/claude-v49-fast-cdcl/run.json')
                                                     .read_text())['rows']}
    return [(s, g, p, n, raw, v49.get(n) if s == 'v49' else t) for s, g, p, n, raw, t in out]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for src, g, p, n, raw, truth in items():
            if truth is None:
                continue
            row = dict(source=src, group=g, panel=p, name=n, truth=truth)
            for tag, r in (('v36', V36.route), ('v65', route)):
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_lines'] = t['work'].get('v36_proof_lines', 0) + t['work'].get('v65_proof_lines', 0)
                if tag == 'v65':
                    row.update(eliminated=t['work'].get('v65_eliminated', 0), subsumed=t['work'].get('v65_subsumed', 0),
                               rejected=t['work'].get('v65_proof_rejected', 0))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for src in ('v48_miss', 'v48_cdcl', 'v49'):
        g = [r for r in rows if r['source'] == src]
        s[src] = dict(n=len(g), v36=sum(r['v36'] for r in g), v65=sum(r['v65'] for r in g),
                      only_v36=sum(r['v36'] and not r['v65'] for r in g), only_v65=sum(r['v65'] and not r['v36'] for r in g),
                      cpu_both=dict(v36=round(sum(r['v36_cpu'] for r in g if r['v36'] and r['v65']), 1),
                                    v65=round(sum(r['v65_cpu'] for r in g if r['v36'] and r['v65']), 1)),
                      proof_rejected=sum(r['rejected'] for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
