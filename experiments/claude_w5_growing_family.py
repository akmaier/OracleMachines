"""W5: identify a growing family outside the full dispatcher.

Part 1 -- classify V67's unresolved presentations by truth and observed
obstruction, with each arm alone under the full 10 CPU s:
  capacity  V74's capacity step with V81's greedy start (UNSAT side)
  cdcl      V89's CDCL (both sides)
  lift      a new structural SAT arm (below)
An UNSAT source the capacity arm decides alone was lost to the dispatch's
2 s capacity budget ('budget'); one it does not decide even alone, with
holes recognized, is 'capacity budget/proof' -- one with no holes is
'non-recognition'. A SAT source CDCL does not finish is 'CDCL budget'.
Part 2 -- the most populated class (weak PHP with an at-most-k encoding):
a growing family with paired near-misses, k = 2, 3, n = 8, 16, 32, 64,
encodings Sinz / totalizer / bubble (V62 / V72 generators), UNSAT (k*n + 1
pigeons) and SAT near-miss (k*n pigeons), original, signed-renamed and
clause-shuffled presentations; arms: V67 dispatch, capacity alone, CDCL
alone, lift, and their union. Truth by construction (pigeon counting).
The SAT lift: recover holes as V74 does (components through auxiliary
clauses), take each hole's capacity as V81's greedy unit-propagation bound,
b-match the pigeon clauses (variable-disjoint all-positive clauses) into the
holes; if every pigeon is matched, fix the matched literals true and the
other pigeon literals false and let V89's CDCL complete the auxiliaries; the
model is checked on the original clauses by trial(). Sound for SAT answers
by that check; it never answers UNSAT.

Run from the repository root:
  python3 -m experiments.claude_w5_growing_family classify
  python3 -m experiments.claude_w5_growing_family growth
Written by Opus (Claude Opus 5.5) for todo.md task W5.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v67_step_costs as C
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w5-growing-family')


def holes_of(cnf):
    """Hole components and capacities, collected by running V74's component builder with a recorder."""
    found = []

    def record(local, vs, work):
        found.append((sorted(vs), V81.greedy(local, vs)))
        return None
    saved = V74.capacity
    V74.capacity = record
    try:
        V74.find_pass(cnf, Counter())
    finally:
        V74.capacity = saved
    return found


def lift_route(raw, work):
    cnf = [tuple(c) for c in raw]
    holes = holes_of(cnf)
    work['w5_holes'] += len(holes)
    if not holes:
        return None, None
    hole_of = defaultdict(list)
    for hi, (vs, c) in enumerate(holes):
        for v in vs:
            hole_of[v].append(hi)
    pig, seen = [], set()
    for c in cnf:
        if len(c) >= 2 and all(l > 0 for l in c) and not set(c) & seen and all(hole_of[l] for l in c):
            pig.append(c)
            seen |= set(c)
    cap = {hi: c for hi, (vs, c) in enumerate(holes)}
    load, where, choice = defaultdict(set), {}, {}

    def augment(u0):
        parent, seen_h, stack = {}, set(), [u0]
        while stack:
            u = stack.pop()
            for l in pig[u]:
                for h in hole_of[l]:
                    if h in seen_h:
                        continue
                    seen_h.add(h)
                    parent[h] = (u, l)
                    if len(load[h]) < cap[h]:
                        while True:
                            u, l = parent[h]
                            prev = where.get(u)
                            load[h].add(u)
                            where[u], choice[u] = h, l
                            if prev is not None:
                                load[prev].discard(u)
                            if u == u0:
                                return True
                            h = prev
                    stack.extend(v for v in load[h] if v != u)
        return False
    if not all(augment(u) for u in range(len(pig))):
        work['w5_unmatched'] += 1
        return None, None
    true = {choice[u] for u in range(len(pig))}
    units = [(l,) if l in true else (-l,) for c in pig for l in c]
    st, out = V89.cdcl([tuple(c) for c in R.physical_normalize(cnf + units, Counter())], Counter())
    if st != 'SAT':
        work['w5_completion_failed'] += 1
        return None, None
    work['step_w5_lift'] += 1
    return True, {abs(l): out.get(abs(l), False) for c in raw for l in c}


def capacity_alone(raw, work):
    return V81.route(raw, work)


def arms():
    import experiments.claude_v67_ordered_certified as V67
    return (('dispatch', V67.route), ('capacity', capacity_alone), ('cdcl', V89.route), ('lift', lift_route))


def classify():
    import experiments.claude_v67_ordered_certified as V67
    OUT.mkdir(parents=True, exist_ok=True)
    run = json.loads((V67.OUT / 'run.json').read_text())['rows']
    rows, seen = [], set()
    for (g, p, n, raw, truth), r in zip(V67.items(), run):
        if r['decided']:
            continue
        h = source_hash(R.physical_normalize([tuple(c) for c in raw], Counter()))
        if h in seen:
            continue
        seen.add(h)
        row = dict(group=g, panel=p, name=n, truth=truth, sha256=h)
        for tag, route in arms()[1:]:
            if tag == 'capacity' and truth:
                continue
            if tag == 'lift' and not truth:
                continue
            t = V89.safe_trial([tuple(c) for c in raw], truth, route)
            row[tag] = t['answer'] is not None
            row[f'{tag}_status'] = t['status']
            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            if tag == 'lift':
                row['lift_holes'] = t['work'].get('w5_holes', 0)
        if not truth:
            row['obstruction'] = ('dispatch budget (capacity decides alone)' if row.get('capacity') else
                                  'CDCL decides alone' if row.get('cdcl') else 'open under every arm')
        else:
            row['obstruction'] = ('lift decides' if row.get('lift') else 'CDCL decides alone' if row.get('cdcl')
                                  else 'open under every arm')
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(unique=len(rows), by_class=dict(Counter((r['group'], r['panel'].split('_')[0], r['truth'], r['obstruction'])
                                                     .__str__() for r in rows)))
    (OUT / 'classify.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


def growth():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    rng = random.Random(5005)
    enc = dict(sinz=V62.wphp, totalizer=V62.wphp, bubble=V72.wphp)
    for e, gen in enc.items():
        for k in (2, 3):
            for n in (8, 16, 32, 64):
                for sat in (False, True):
                    raw = gen(k, n, sat, e)
                    if len(raw) > 600_000:
                        continue
                    pres = [('original', [tuple(c) for c in raw]),
                            ('renamed', V88.rename([tuple(c) for c in raw], f'w5:{e}:{k}:{n}:{sat}'))]
                    sh = [tuple(c) for c in raw]
                    rng.shuffle(sh)
                    pres.append(('shuffled', sh))
                    for pname, inp in pres:
                        row = dict(encoding=e, k=k, n=n, truth=sat, presentation=pname, clauses=len(raw))
                        for tag, route in arms():
                            if (tag == 'capacity' and sat) or (tag == 'lift' and not sat):
                                continue
                            t = V89.safe_trial(inp, sat, route)
                            row[tag] = t['answer'] is not None
                            row[f'{tag}_status'] = t['status']
                            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                        row['union'] = any(row.get(t, False) for t in ('dispatch', 'capacity', 'cdcl', 'lift'))
                        rows.append(row)
                        print(json.dumps(row), flush=True)
    s = {}
    for e in enc:
        for k in (2, 3):
            for sat in (False, True):
                for pname in ('original', 'renamed', 'shuffled'):
                    g = [r for r in rows if (r['encoding'], r['k'], r['truth'], r['presentation']) == (e, k, sat, pname)]
                    if g:
                        s[f'{e}|k{k}|{"SAT" if sat else "UNSAT"}|{pname}'] = {
                            'n': [r['n'] for r in g], **{t: [int(r.get(t, False)) for r in g]
                                                         for t in ('dispatch', 'capacity', 'cdcl', 'lift', 'union')}}
    (OUT / 'growth.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'classify': classify, 'growth': growth}[sys.argv[1]]()
