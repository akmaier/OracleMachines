"""V81: a faster capacity search at 200k+ clauses (a measured alternative).

Profile (V72's bubble k = 4, n = 64, 244k clauses; V74's route, 98 s
outside the budget): 89 s in V68.direct_proof, i.e. ~74k RUP tests, because
the capacity search tries c = 1, 2, ... upward and every c below the true
capacity is a SATISFIABLE problem whose candidate sweep (both counters) fails
in full. Normalization and Engine construction are minor.
Alternative: start at the greedy bound m = the number of hole variables that
can be set true one by one without a unit-propagation conflict on the hole's
local clauses (m <= the true capacity is not guaranteed -- UP may miss
conflicts -- but any proved c is sound, and for UP-complete encodings m is
the capacity). Try the direct proof at c = m (both counters); on failure fall
back to V68's upward search. If the whole route finds no certificate (greedy
capacities can be loose, so the counting fails), V74's route runs again with
the upward search. First run without that retry: run_first.json. Minimality is not needed for soundness; a loose
capacity only weakens the counting, and the certificate is checked as before.
Inputs: V62's and V72's frozen panels (hashes checked). Comparator: V74's
capacity route on the same inputs. 10 CPU s each via trial().

Run from the repository root: python3 -m experiments.claude_v81_fast_capacity
Written by Opus (Claude Opus 5.5) for todo.md task V81.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v68_direct_proofs as V68
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v74_single_clause_holes as V74
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v81-fast-capacity')


def greedy(local, vs):
    e = V18.Engine([tuple(c) for c in R.physical_normalize(local, Counter())])
    chosen = []
    for v in vs:
        if not e.assumptions_conflict(chosen + [v]):
            chosen.append(v)
    return len(chosen)


def fast_capacity(local, vs, work):
    m = greedy(local, vs)
    if 1 <= m < len(vs):
        for counter in ('sequential', 'tree'):
            p = V68.direct_proof(local, vs, m, counter, work, fallback=False)
            if p is not None:
                work['v81_greedy_hit'] += 1
                return m, counter, p
    work['v81_greedy_miss'] += 1
    return V68.capacity(local, vs, work)


def route(raw, work):
    saved = V74.capacity
    V74.capacity = fast_capacity
    try:
        a, m = V74.route(raw, work)
    finally:
        V74.capacity = saved
    if a is None:                               # greedy capacities may be loose (UP-incomplete encodings, e.g.
        work['v81_fallback'] += 1               # the adder's XOR bits): retry with V68's upward search
        return V74.route(raw, work)
    return a, m


def safe_trial(raw, truth, r):
    """trial() whose CPU timer can fire during its own cleanup when a route returns at the limit."""
    try:
        return trial(raw, truth, r, cutoff=True)
    except TimeoutError:
        return dict(answer=None, status='budget', cpu_seconds=10.0, work=Counter())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    panels = [('v62', f, k, n, raw, t, m) for (f, k, n, raw, t), m in
              zip(V62.instances(), json.loads(V62.MANIFEST.read_text())['inputs'])]
    panels += [('v72', f, k, n, raw, t, m) for (f, k, n, raw, t), m in
               zip(V72.instances(), json.loads(V72.MANIFEST.read_text())['inputs'])]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for src, f, k, n, raw, truth, m in panels:
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            row = dict(panel=src, family=f, k=k, size=n, truth=truth, clauses=len(raw))
            for tag, r in (('v74', V74.route), ('v81', route)):
                t = safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for src in ('v62', 'v72'):
        g = [r for r in rows if r['panel'] == src and not r['truth']]
        both = [r for r in g if r['v74'] and r['v81']]
        s[src] = dict(unsat=len(g), v74=sum(r['v74'] for r in g), v81=sum(r['v81'] for r in g),
                      only_v74=[f"{r['family']}_{r['k']}_{r['size']}" for r in g if r['v74'] and not r['v81']],
                      only_v81=[f"{r['family']}_{r['k']}_{r['size']}" for r in g if r['v81'] and not r['v74']],
                      cpu_both=dict(v74=round(sum(r['v74_cpu'] for r in both), 1),
                                    v81=round(sum(r['v81_cpu'] for r in both), 1)),
                      sat_certified=sum(r['v81'] for r in rows if r['panel'] == src and r['truth']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
