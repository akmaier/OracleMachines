"""A4: does one minimum cover suffice? Exhaustive minimal covers on guarded families.

Families (graph_family from A3: one private group, one fresh disagreeing bit
per edge between half-pair endpoints a_i), optionally with a GUARD: a new
required width-3 odd-parity table whose three selectors carry exactly the
demand set of a chosen endpoint, so that deleting that endpoint's type empties
a required table.
  * guarded_pair       : one edge (a0, a1), guard on a0  -> covers {a0}, {a1}
  * guarded_star_k2    : star centre a0 with leaves a1, a2, guard on a0
  * guarded_star_k7    : A1's guarded star (k = 7)
  * guarded_C6         : even cycle a0..a5, guard on a0
  * plain_C6           : even cycle a0..a5, no guard (control)
Both seeds (SAT [] and UNSAT cube), canonical and signed 612383.

Oracle: recover the disagreement graph G from the CNF (A2/A3), enumerate every
inclusion-minimal vertex cover, force it through the certified repair path
(every set-aside on a replayed contradictory walk; set-aside set must equal the
cover), and decide the router's strong and weak kernels with Z3:
SAT if strong SAT, UNSAT if weak UNSAT, else undecided.
Criterion tested: ADMISSIBLE(cover) = every required table (certificate block
with active = True) keeps at least one enabled port outside the excluded ports.
Reported per input: covers by size, decided / undecided, lost SAT witnesses
(covers that lose all strong models on a SAT source), and the confusion between
ADMISSIBLE and "strong kernel SAT".

Run from the repository root: python3 -m experiments.claude_a4_cover_choice
Written by Opus (Claude Opus 5.5) for todo.md task A4.
"""
from collections import Counter
from itertools import combinations
import json

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import FORCE, forced_complete, guarded_star
from experiments.claude_a3_optimal_repair import graph_family, recover_graph
from experiments.cnf_affine_boundary_panel import parity
from experiments.measure_cnf_completed_templates import HELD_OUT
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash


def add_guard(raw, port):
    demand = sorted({c[1] for c in raw if len(c) == 2 and c[0] == -port}, key=abs)
    top = max(abs(l) for c in raw for l in c)
    sel = [top + 1, top + 2, top + 3]
    return list(raw) + [tuple(c) for c in parity(sel, 1)] + [(-s, t) for s in sel for t in demand]


def endpoint(raw, r, i):
    twins = 2 * r + 2
    return half_pair(half_ports(raw, twins), twins, i)[0]


def families():
    def gf(edges, guard, r=8):
        def gen(seed):
            raw = graph_family(seed, r, edges)
            return add_guard(raw, endpoint(raw, r, 0)) if guard else raw
        return gen
    c6 = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)]
    return {
        'guarded_pair': gf([(0, 1)], True, r=4),
        'guarded_star_k2': gf([(0, 1), (0, 2)], True, r=4),
        'guarded_star_k7': lambda s: guarded_star(s, 8, 7)[0],
        'guarded_C6': gf(c6, True),
        'plain_C6': gf(c6, False),
    }


def minimal_covers(adj):
    nodes = list(adj)
    edges = {frozenset((u, v)) for u in adj for v in adj[u]}
    covers = []
    for k in range(len(nodes) + 1):
        for subset in combinations(nodes, k):
            s = set(subset)
            if all(e & s for e in edges) and not any(set(c) <= s for c in covers):
                covers.append(subset)
    return covers


def evaluate_cover(cnf, classes, cover):
    FORCE['ports'] = {p for t in cover for p in classes[t]}
    with X.patched():
        R.complete_template = forced_complete
        cert = R.discover(cnf, Counter(), completion=True)
        if cert is None:
            return dict(certificate=False)
        layer = R.replay(cnf, cert, Counter(), completion=True)
    set_aside = sum(len(rep) for rep in cert['repairs'] if isinstance(rep, list))
    excluded = set(cert['excluded_ports'])
    admissible = all(any(s not in excluded for s in enabled)
                     for active, enabled in cert['blocks'] if active)
    strong, weak = oracle(layer.strong), oracle(layer.weak)
    decision = 'SAT' if strong else 'UNSAT' if not weak else 'undecided'
    return dict(certificate=True, set_aside=set_aside, admissible=admissible,
                strong_sat=strong, weak_sat=weak, decision=decision)


def main():
    rows = []
    for fam, gen in families().items():
        for seed_name, seed in (('SAT', []), ('UNSAT', CUBE)):
            base = gen(seed)
            for shuffle in (None, HELD_OUT):
                source, _ = presentation(base, shuffle)
                cnf = R.physical_normalize(source, Counter())
                truth = oracle(cnf)
                assert truth == (seed_name == 'SAT')
                classes, premise, adj = recover_graph(cnf)
                covers = minimal_covers(adj)
                outcomes = []
                for cover in covers:
                    res = evaluate_cover(cnf, classes, cover)
                    res['size'] = len(cover)
                    res['ports'] = sorted(len(classes[t]) for t in cover)
                    outcomes.append(res)
                m = min(o['size'] for o in outcomes)
                mins = [o for o in outcomes if o['size'] == m]
                conf = Counter((o['admissible'], o['strong_sat']) for o in outcomes if o.get('certificate'))
                row = dict(family=fam, seed=seed_name, shuffle=shuffle, sha256=source_hash(cnf), premise=premise,
                           edges=sum(len(v) for v in adj.values()) // 2, minimal_covers=len(covers),
                           minimum_size=m, minimum_covers=len(mins),
                           minimum_decided=sum(o['decision'] != 'undecided' for o in mins),
                           all_decided=sum(o.get('decision') not in (None, 'undecided') for o in outcomes),
                           lost_sat_witness=sum(truth and not o.get('strong_sat', True) for o in outcomes),
                           admissible_vs_strong=dict((f'adm={a},strong={b}', n) for (a, b), n in conf.items()),
                           wrong=sum(o.get('decision') == ('UNSAT' if truth else 'SAT') for o in outcomes),
                           cert_failures=sum(not o.get('certificate') for o in outcomes),
                           outcomes=outcomes)
                rows.append(row)
                print(json.dumps({k: v for k, v in row.items() if k not in ('outcomes', 'sha256')}), flush=True)
    print(json.dumps(rows, indent=1, default=str))


if __name__ == '__main__':
    main()
