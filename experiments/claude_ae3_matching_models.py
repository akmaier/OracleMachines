"""AE3: SAT recovery of AD5's six undecided W6 wphp SAT sources (02535 subset_5_4, 02583 sinz_5_64, 02807 bubble_4_64,
02871 order_4_64, 02895 adder_3_64, 02903 adder_4_64) by a direct matching model.

Route:
  parse      verify_model.read_dimacs (one parse)
  structure  X60.holes_of: the pigeon family (W84) and the holes (pigeon literals per hole + the hole's local clauses);
             if that yields < 2 holes or an indivisible count, a fallback: all-positive variable-disjoint clauses as
             pigeons, components of the other clauses as holes (needed when encoding clauses are longer than pigeon
             clauses, as for 'subset')
  matching   capacity k per hole = #pigeons / #holes (a SAT wphp has exactly k n pigeons); pigeon i takes the hole of
             its literal that has room, in pigeon order (holes filled round robin); its other pigeon literals are false
  holes      per hole: its local clauses with the hole's pigeon literals fixed as units, solved by V89 CDCL (small: one
             hole's encoding); its model fixes the hole's auxiliaries
  check      the assembled model on every clause of the original bytes (separately timed)
Every number is CPU at host load ~19 (AD9). No source's truth label is used by the route.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae3_matching_models W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AE3.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/ae3-matching-models')
IDS = ('02535', '02583', '02807', '02871', '02895', '02903')


def positive_family_holes(cnf):
    """Fallback when W84 picks the wrong family (encoding clauses longer than the pigeon clauses, e.g. 'subset'):
    pigeons = the all-positive clauses if they are variable-disjoint; holes = connected components of the remaining
    clauses over variables, each hole's literals = the pigeon literals in its component."""
    from collections import defaultdict
    fam = [c for c in cnf if all(l > 0 for l in c)]
    seen = set()
    for c in fam:
        if {abs(l) for l in c} & seen:
            return [], []
        seen |= {abs(l) for l in c}
    parent = {}

    def find(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    famset = set(map(tuple, fam))
    rest = [c for c in cnf if tuple(c) not in famset]
    for c in rest:
        for l in c[1:]:
            a, b = find(abs(c[0])), find(abs(l))
            if a != b:
                parent[a] = b
    lits, local = defaultdict(list), defaultdict(list)
    for c in fam:
        for l in c:
            lits[find(abs(l))].append(l)
    for c in rest:
        local[find(abs(c[0]))].append(list(c))
    return fam, [dict(lits=lits[h], local=local[h]) for h in sorted(lits)]


def route(raw):
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x60_shape_classes as X60
    st = {}
    t = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    st['parse'] = round(time.process_time() - t, 3)
    t = time.process_time()
    fam, holes = X60.holes_of(cnf)
    st['structure_rule'] = 'X60'
    if not fam or not holes or len(fam) % len(holes) or len(holes) < 2:
        fam, holes = positive_family_holes(cnf)
        st['structure_rule'] = 'positive_family'
    st['structure'] = round(time.process_time() - t, 3)
    if not fam or not holes or len(fam) % len(holes):
        return None, st, cnf, 'structure: no pigeon / hole split with divisible count'
    k = len(fam) // len(holes)
    t = time.process_time()
    hole_of = {}
    for hi, h in enumerate(holes):
        for l in h['lits']:
            hole_of[l] = hi
    load = Counter()
    model = {}
    for p in fam:
        choice = None
        for l in sorted(p, key=lambda l: (load[hole_of.get(l, -1)], hole_of.get(l, -1))):
            hi = hole_of.get(l)
            if hi is not None and load[hi] < k:
                choice = l
                break
        if choice is None:
            return None, st, cnf, 'matching: no hole with room'
        load[hole_of[choice]] += 1
        for l in p:
            model[abs(l)] = (l > 0) if l == choice else (l < 0)
    st['matching'] = round(time.process_time() - t, 3)
    t = time.process_time()
    for h in holes:
        units = [[l if model[abs(l)] == (l > 0) else -l] for l in h['lits'] if abs(l) in model]
        stt, m = V89.cdcl([list(c) for c in h['local']] + units, Counter())
        if stt != 'SAT':
            return None, st, cnf, 'hole: local encoding UNSAT under the matching'
        for v, b in m.items():
            if v not in model:
                model[v] = b
    st['holes'] = round(time.process_time() - t, 3)
    st['k'], st['pigeons'], st['holes_n'] = k, len(fam), len(holes)
    return model, st, cnf, 'ok'


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    rows = []
    load0 = os.getloadavg()
    for i in IDS:
        raw = (Path(w6) / 'src' / f'{i}.cnf').read_bytes()
        model, st, cnf, why = route(raw)
        row = dict(id=i, truth=srcs[i]['truth'], mb=round(len(raw) / 1e6, 2), why=why, **st)
        row['route_cpu'] = round(sum(st.get(x, 0) for x in ('parse', 'structure', 'matching', 'holes')), 3)
        if model is not None:
            t = time.process_time()
            row['model_satisfies'] = all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
            row['check'] = round(time.process_time() - t, 3)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(rows=rows, recovered=sum(bool(r.get('model_satisfies')) for r in rows), within_10s=sum(bool(r.get('model_satisfies')) and r['route_cpu'] <= 10 for r in rows),
             load=[load0, os.getloadavg()])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}))


if __name__ == '__main__':
    main(sys.argv[1])
