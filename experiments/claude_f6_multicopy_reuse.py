"""F6: when does boundary-fixing separator reuse pay? c copies of one component (follow-up to R5).

Generator: one random 3-CNF side on `side` private variables (ratio 4.2, a
quarter of the clauses carry one literal on S = {1, 2}), then c - 1 shifted
copies (same clauses, fresh private variables) -- B2's repeated-copy scheme
extended to c copies -- under a fresh signed shuffle per input. The separator
is the planted S (mapped through the shuffle) for BOTH arms, so recognition
cost is identical and excluded; the comparison is messages only.
Arms (claude_r5_signed_reuse): direct = complete DPLL message for every
component and boundary assignment; reuse = boundary-fixing signed-bijection
discovery (WL + VF2 + clause check) against the representatives, one DPLL
message per class and boundary assignment, models transported and checked.
Grid: c in {2, 4, 8}, side in {20, 40, 60}, 4 seeds each; then the crossover
search c = 4, side in {100, 150, 200}, 2 seeds each.
Recorded: CPU of each arm, DPLL calls, accepted maps, false matches (reused
message != direct message), verdict vs Z3.

Run from the repository root: python3 -m experiments.claude_f6_multicopy_reuse
Written by Opus (Claude Opus 5.5) for todo.md task F6.
"""
from collections import Counter
from itertools import product
import json
import random
import time

import networkx as nx

import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal
from experiments.claude_r5_signed_reuse import direct, holds, messages
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash


def copies(side, c, seed):
    rng = random.Random(f'claude-f6:{side}:{c}:{seed}')
    S = [1, 2]
    clauses = set()
    while len(clauses) < int(4.2 * side):
        vs = rng.sample(range(3, side + 3), 3)
        lits = [v if rng.random() < 0.5 else -v for v in vs]
        if rng.random() < 0.25:
            s = rng.choice(S)
            lits[0] = s if rng.random() < 0.5 else -s
        clauses.add(tuple(sorted(lits, key=abs)))
    base = sorted(clauses)
    out = []
    for k in range(c):
        out += [tuple(l if abs(l) <= 2 else (l + k * side if l > 0 else l - k * side) for l in cl) for cl in base]
    return out


def main():
    rows, summary = [], Counter()
    k = 0
    grid = [(c, side, seed) for c in (2, 4, 8) for side in (20, 40, 60) for seed in range(4)]
    grid += [(4, side, seed) for side in (100, 150, 200) for seed in range(2)]      # crossover search
    for c, side, seed in grid:
        raw = copies(side, c, seed)
        source, mapping = presentation(raw, 7_000_000 + k)
        k += 1
        cnf = R.physical_normalize(source, Counter())
        sep = [abs(mapping[1]), abs(mapping[2])]
        g = primal(cnf)
        comps = [sorted(x) for x in nx.connected_components(g.subgraph(v for v in g if v not in sep))]
        comp_clauses = [[cl for cl in cnf if {abs(l) for l in cl} & set(x)] for x in comps]
        dc = Counter()
        t0 = time.process_time()
        truth_table = direct(sep, comp_clauses, dc)
        t_direct = time.process_time() - t0
        rc = Counter()
        t0 = time.process_time()
        table, reused = messages(sep, comp_clauses, 'fixed', rc)
        t_reuse = time.process_time() - t0
        false = 0
        for (i, bits), m in table.items():
            if i in reused:
                units = [(v if b else -v,) for v, b in zip(sep, bits)]
                got = m is not None and holds(comp_clauses[i] + units, m)
                false += got != (truth_table[(i, bits)] is not None)
        verdict = any(all(truth_table[(i, b)] is not None for i in range(len(comps)))
                      for b in product((False, True), repeat=2))
        assert verdict == oracle(cnf)
        row = dict(c=c, side=side, seed=seed, sha256=source_hash(cnf), components=len(comps), truth=verdict,
                   direct_cpu=round(t_direct, 4), reuse_cpu=round(t_reuse, 4),
                   direct_dpll=dc['dpll_calls'], reuse_dpll=rc['dpll_calls'],
                   accepted=rc['accepted_maps'], vf2=rc['vf2_calls'], false_matches=false)
        rows.append(row)
        print(json.dumps(row), flush=True)
        key = f'c{c}_side{side}'
        summary[f'{key}|direct_cpu'] += t_direct
        summary[f'{key}|reuse_cpu'] += t_reuse
        summary[f'{key}|accepted'] += rc['accepted_maps']
        summary[f'{key}|false'] += false
        summary[f'{key}|reuse_wins'] += t_reuse < t_direct
    summary = {kk: round(v, 3) if isinstance(v, float) else v for kk, v in sorted(summary.items())}
    print(json.dumps(dict(summary=summary, rows=rows), indent=1))


if __name__ == '__main__':
    main()
