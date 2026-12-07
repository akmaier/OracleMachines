"""B2: decide across a verified small separator; positive controls and the archive exclusion.

B1 found no separator of size <= 2 in the 61 non-selector misses (primal
connectivity kappa = minimum degree >= 4). B2 therefore builds positive
controls at the same sizes (32, 64, 100 variables) and shows which structural
condition excludes the archive.

Controls control(seed, n, sep, repeat): two random 3-CNF sides on private
variables, ratio 4.0 per side, joined only through a separator S of size sep
(1 or 2): a quarter of each side's clauses replace one literal by a literal on
S. With repeat=True the second side is a shifted copy of the first (same
clauses, private variables renamed), the repeated-component case.
Signed presentation 612383 is applied to every control (and canonical).

New arm (the rule), charged against ten CPU seconds:
  1. recognition from the raw CNF: articulation points, else a balanced
     two-variable separator (exhaustive pair search as in B1);
  2. components of the primal graph minus S;
  3. reuse: two components are identified only through a CHECKED bijection:
     the order-preserving map of their sorted private variables, fixing S,
     must map one clause set exactly onto the other (signs kept);
  4. exact messages: for each assignment of S and each distinct component,
     SAT/UNSAT of the component's clauses under that assignment, by a small
     complete DPLL (claude_overlap_frontier.dpll); cached;
  5. decision: SAT if some S-assignment makes every component SAT; the model
     is the union of component models (lifted through the bijection for reused
     components) and is checked on all original clauses; UNSAT if every
     S-assignment has an UNSAT component; the refutation table (assignment ->
     refuted component) is re-checked by Z3 component by component.
Counted: message table rows, distinct messages computed, reuse hits, peak
stored entries, recognition seconds, total seconds.

Baselines (same budget): the router portfolio layer_route(completion=True) and
the block-forest join bridge_portfolio.

Run from the repository root: python3 -m experiments.claude_b2_separator_decide
Written by Opus (Claude Opus 5.5) for todo.md task B2.
"""
from collections import Counter
from itertools import product
import json
import random
import time

import networkx as nx

import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal, two_separators
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

BUDGET = 10.0
SIGNED = 612383


def control(seed, n, sep, repeat):
    rng = random.Random(f'claude-b2:{seed}:{n}:{sep}:{repeat}')
    side = (n - sep) // 2
    S = list(range(1, sep + 1))

    def make_side(offset):
        clauses = set()
        m = int(4.0 * side)
        while len(clauses) < m:
            vs = rng.sample(range(offset + 1, offset + side + 1), 3)
            lits = [v if rng.random() < 0.5 else -v for v in vs]
            if rng.random() < 0.25:
                s = rng.choice(S)
                lits[0] = s if rng.random() < 0.5 else -s
            clauses.add(tuple(sorted(lits, key=abs)))
        return sorted(clauses)
    a = make_side(sep)
    if repeat:
        b = [tuple(l if abs(l) <= sep else (l + side if l > 0 else l - side) for l in c) for c in a]
    else:
        b = make_side(sep + side)
    return a + b


def dpll_model(cnf):
    """Complete DPLL returning a model dict or None (independent of Z3)."""
    clauses = [frozenset(c) for c in cnf]

    def simplify(cls, lit):
        out = []
        for c in cls:
            if lit in c:
                continue
            if -lit in c:
                c = c - {-lit}
                if not c:
                    return None
            out.append(c)
        return out

    def solve(cls, assign):
        while True:
            if cls is None:
                return None
            if not cls:
                return assign
            unit = next((c for c in cls if len(c) == 1), None)
            if unit is None:
                break
            lit = next(iter(unit))
            assign = assign | {lit}
            cls = simplify(cls, lit)
        occ = Counter(l for c in cls for l in c)
        lit = max(occ, key=lambda l: (occ[l] + occ[-l], occ[l], -abs(l)))
        return solve(simplify(cls, lit), assign | {lit}) or solve(simplify(cls, -lit), assign | {-lit})
    return solve(clauses, frozenset())


def separator_route(raw, counts):
    t0 = time.process_time()
    cnf = R.physical_normalize(raw, Counter())
    g = primal(cnf)
    arts = sorted(nx.articulation_points(g))
    if arts:
        sep = arts[:1]
    else:
        bal = [s for s, sizes in two_separators(g) if min(sizes) >= 2]
        if not bal:
            counts['recognition_seconds'] = time.process_time() - t0
            return None, 'no_separator', None
        sep = list(bal[0])
    counts['recognition_seconds'] = round(time.process_time() - t0, 3)
    h = g.subgraph(v for v in g.nodes if v not in sep)
    comps = [sorted(c) for c in nx.connected_components(h)]
    comp_clauses = [[c for c in cnf if {abs(l) for l in c} & set(comp)] for comp in comps]
    # Reuse through a checked order-preserving bijection fixing the separator.
    rep, maps = [], []
    for i, comp in enumerate(comps):
        found = None
        for j in rep:
            if len(comps[j]) != len(comp):
                continue
            bij = dict(zip(comp, comps[j]))
            mapped = {tuple(sorted(((bij.get(abs(l), abs(l))) * (1 if l > 0 else -1) for l in c), key=abs))
                      for c in comp_clauses[i]}
            counts['bijection_checks'] += 1
            if mapped == {tuple(sorted(c, key=abs)) for c in comp_clauses[j]}:
                found = (j, bij)
                break
        if found is None:
            rep.append(i)
            maps.append((i, None))
        else:
            maps.append(found)
            counts['reuse_hits'] += 1
    messages = {}
    table = []
    for bits in product((False, True), repeat=len(sep)):
        units = [(v if b else -v,) for v, b in zip(sep, bits)]
        row = []
        for i in range(len(comps)):
            j, bij = maps[i]
            key = (j, bits)
            if key not in messages:
                messages[key] = dpll_model(comp_clauses[j] + units)
                counts['messages_computed'] += 1
            counts['table_rows'] += 1
            row.append(messages[key] is not None)
        table.append((bits, row))
        counts['peak_stored'] = max(counts['peak_stored'], len(messages))
    for bits, row in table:
        if all(row):
            model = {v: b for v, b in zip(sep, bits)}
            for i in range(len(comps)):
                j, bij = maps[i]
                m = messages[(j, bits)]
                inverse = {v: k for k, v in bij.items()} if bij else None
                for l in m:
                    v = abs(l)
                    if v in sep:
                        continue
                    model[inverse[v] if inverse else v] = l > 0
            for c in cnf:
                for l in c:
                    model.setdefault(abs(l), False)
            assert all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf), 'lifted model fails'
            return True, 'separator_sat', dict(separator=sep, components=[len(c) for c in comps], model=model)
    # UNSAT: every assignment has a refuted component; re-check each with Z3.
    for bits, row in table:
        i = row.index(False)
        units = [(v if b else -v,) for v, b in zip(sep, bits)]
        assert not oracle(comp_clauses[i] + units), 'refutation table entry fails'
    return False, 'separator_unsat', dict(separator=sep, components=[len(c) for c in comps])


def main():
    rows = []
    for n in (32, 64, 100):
        for sep in (1, 2):
            for repeat in (False, True):
                for seed in range(4):
                    base = control(seed, n, sep, repeat)
                    for shuffle in (None, SIGNED):
                        source, _ = presentation(base, shuffle)
                        cnf = R.physical_normalize(source, Counter())
                        truth = oracle(cnf)
                        counts = Counter()
                        t0 = time.process_time()
                        answer, reason, info = separator_route(source, counts)
                        seconds = time.process_time() - t0
                        assert answer is None or answer == truth
                        base_router = trial(source, truth, lambda r, w: R.layer_route(r, w, completion=True), cutoff=True)
                        base_forest = trial(source, truth, bridge_portfolio, cutoff=True)
                        rows.append(dict(n=n, sep=sep, repeat=repeat, seed=seed, shuffle=shuffle,
                                         sha256=source_hash(cnf), clauses=len(cnf), truth=truth,
                                         new=dict(answer=answer, reason=reason, info=info,
                                                  seconds=round(seconds, 3), within_budget=seconds <= BUDGET,
                                                  **dict(counts)),
                                         router=base_router['status'], router_answer=base_router['answer'],
                                         forest=base_forest['status'], forest_answer=base_forest['answer']))
                        r = rows[-1]
                        print(json.dumps(dict(n=n, sep=sep, repeat=repeat, seed=seed, shuffle=shuffle, truth=truth,
                                              new=reason, s=r['new']['seconds'], reuse=counts['reuse_hits'],
                                              msgs=counts['messages_computed'], router=r['router'],
                                              forest=r['forest'])), flush=True)
    summary = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        new = r['new']['answer'] is not None and r['new']['within_budget']
        old = r['router_answer'] is not None or r['forest_answer'] is not None
        summary[f'{v}|inputs'] += 1
        summary[f'{v}|new'] += new
        summary[f'{v}|baseline'] += old
        summary[f'{v}|overlap'] += new and old
        summary[f'{v}|combined'] += new or old
    print(json.dumps(dict(summary=dict(sorted(summary.items())), rows=rows), indent=1, default=str))


if __name__ == '__main__':
    main()
