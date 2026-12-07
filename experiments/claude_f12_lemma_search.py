"""F12: falsification search for F10's exhaustion lemma inside the guarded family.

Lemma (F10): every source model satisfies the router's strong kernel for SOME
joint choice of inclusion-minimal covers; equivalently, a SAT source always has
a joint choice with a SAT strong kernel. A counterexample is a SAT source whose
every joint strong kernel is UNSAT (F10's split would then answer UNSAT wrongly).

Candidates analysed first (see the result note): a model enabling a positive and
a negative type on disjoint bits defeats a single orientation variable -- but in
the guarded family the source's own seed/lock/connector tables already force one
orientation, so such sources are UNSAT (checked: [a_i]x3 + [N_i]x3, i = 2, 3).

Search: A3's graph_family with r = 4 and disagreement graphs {}, {01}, {01,12},
{01,12,20} (odd triangle), {01,23}; extra required tables drawn from the port
pool {a_0..a_3, N_0..N_3} (a_i positive half ports, N_i their negative mates):
all 120 single tables and 200 random pairs (seed 20261208) per graph, SAT seed,
canonical. For every SAT source: is some joint strong kernel SAT? For every
UNSAT source: is every joint strong kernel UNSAT (the split's verdict)?

Run from the repository root: python3 -m experiments.claude_f12_lemma_search
Written by Opus (Claude Opus 5.5) for todo.md task F12.
"""
from collections import Counter
from itertools import combinations_with_replacement
import json
import random

import experiments.cnf_two_center_router as R
from experiments.claude_a3_optimal_repair import graph_family
from experiments.claude_f10_cover_split import joint_kernels
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash

GRAPHS = {'none': [], 'edge': [(0, 1)], 'path': [(0, 1), (1, 2)], 'triangle': [(0, 1), (1, 2), (2, 0)],
          'two_edges': [(0, 1), (2, 3)]}


def main():
    r, tw = 4, 10
    stats, counterexamples = Counter(), []
    rng = random.Random(20261208)
    for gname, edges in GRAPHS.items():
        raw = graph_family([], r, edges)
        ports = half_ports(raw, tw)
        pool = {}
        for i in range(4):
            a, N = half_pair(ports, tw, i)
            pool[f'a{i}'], pool[f'N{i}'] = a, N
        names = sorted(pool)
        singles = list(combinations_with_replacement(names, 3))
        pairs = [(rng.choice(singles), rng.choice(singles)) for _ in range(200)]
        for tset in [(t,) for t in singles] + pairs:
            src = list(raw)
            for t in tset:
                src = add_table(src, [pool[n] for n in t])
            cnf = R.physical_normalize(src, Counter())
            truth = oracle(cnf)
            try:
                ks = joint_kernels(cnf)
            except Exception as e:                       # e.g. a group without the pinned premise
                stats[f'{gname}|split_error_{type(e).__name__}'] += 1
                continue
            certs = [k for k in ks if k['certificate']]
            some_sat = any(k['strong_sat'] for k in certs)
            stats[f'{gname}|{"SAT" if truth else "UNSAT"}'] += 1
            stats[f'{gname}|certificate_failures'] += len(ks) - len(certs)
            if truth and not some_sat:
                stats[f'{gname}|COUNTEREXAMPLE'] += 1
                counterexamples.append(dict(graph=gname, tables=tset, sha256=source_hash(cnf),
                                            choices=len(ks), certified=len(certs)))
            if not truth:
                stats[f'{gname}|split_refutes'] += not some_sat and len(certs) == len(ks)
    print(json.dumps(dict(stats=dict(sorted(stats.items())), counterexamples=counterexamples[:10]), indent=1))


if __name__ == '__main__':
    main()
