"""R4: an admissible minimum cover whose strong kernel is UNSAT on a SAT source (coupled guards).

A4's ADMISSIBLE(cover) = every required table keeps an enabled port outside the
excluded ports. It matched strong-SAT on A4's panel. Here two guard tables are
coupled through the ORIENTATION of the private group:
  graph_family(seed, r, edges=[(0,1), (2,3), ...])  (A3: one fresh disagreeing
  bit per edge between half-pair endpoints a_i, all of positive orientation);
  for each edge (a_{2i}, a_{2i+1}) add two required width-3 odd-parity tables
      T1_i = [a_{2i}, N, N]     N = mate of a_0  (fits only the NEGATIVE orientation)
      T2_i = [a_{2i+1}, P, P]   P = a free endpoint (fits only the POSITIVE orientation)
  (each selector carries exactly the demand of the named port).
Deleting a_{2i} keeps T1_i alive through N (negative) while T2_i forces positive:
admissible, strong kernel UNSAT. Deleting a_{2i+1} keeps both alive positively.
With k edges the 2^k minimum covers are all admissible and exactly one decides.

Arms per input (both seeds, canonical and signed 612383):
  * every minimal cover forced through the certified repair path (A4's
    evaluate_cover; small-instance oracle);
  * greedy: the default repair (claude_repair_compose: greedy + reverse-delete);
  * minimum cover / minimum admissible cover: all of them, reported as counts;
  (ORIENTED admissibility -- one common orientation of the group under which
  every required table keeps a retained port -- is, for one private group,
  exactly the strong kernel's satisfiability; it is reported through
  strong_sat and discussed in the result note.)
SAT sources: a Z3 model of the ORIGINAL CNF is checked clause by clause and saved
(only for the smallest example), and the deciding cover's lift is the router's.

Run from the repository root: python3 -m experiments.claude_r4_coupled_guards
Written by Opus (Claude Opus 5.5) for todo.md task R4.
"""
from collections import Counter
import json

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.claude_a3_optimal_repair import graph_family, recover_graph
from experiments.claude_a4_cover_choice import evaluate_cover, minimal_covers
from experiments.claude_selector_conflicts import solve
from experiments.cnf_affine_boundary_panel import parity
from experiments.measure_cnf_completed_templates import HELD_OUT
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash


def demand(raw, port):
    return sorted({c[1] for c in raw if len(c) == 2 and c[0] == -port}, key=abs)


def add_table(raw, ports):
    top = max(abs(l) for c in raw for l in c)
    sel = [top + 1, top + 2, top + 3]
    return list(raw) + [tuple(c) for c in parity(sel, 1)] + \
        [(-s, t) for s, p in zip(sel, ports) for t in demand(raw, p)]


def coupled(seed, k, swap=False):
    r = max(4, 2 * k + 2)
    tw = 2 * r + 2
    raw = graph_family(seed, r, [(2 * i, 2 * i + 1) for i in range(k)])
    ports = half_ports(raw, tw)
    a = [half_pair(ports, tw, i)[0] for i in range(r)]
    N = half_pair(ports, tw, 0)[1]
    P = a[2 * k]
    for i in range(k):
        x, y = (a[2 * i + 1], a[2 * i]) if swap else (a[2 * i], a[2 * i + 1])
        raw = add_table(raw, [x, N, N])
        raw = add_table(raw, [y, P, P])
    return raw


def greedy(cnf):
    with X.patched():
        cert = R.discover(cnf, Counter(), completion=True)
        if cert is None:
            return dict(certificate=False)
        layer = R.replay(cnf, cert, Counter(), completion=True)
    excluded = set(cert['excluded_ports'])
    admissible = all(any(s not in excluded for s in en) for act, en in cert['blocks'] if act)
    strong, weak = oracle(layer.strong), oracle(layer.weak)
    return dict(certificate=True, admissible=admissible, strong_sat=strong, weak_sat=weak,
                decision='SAT' if strong else 'UNSAT' if not weak else 'undecided')


def main():
    rows, smallest = [], None
    for k in (1, 2, 3):
        for swap in (False, True):
            for seed_name, seed in (('SAT', []), ('UNSAT', CUBE)):
                base = coupled(seed, k, swap)
                for shuffle in (None, HELD_OUT):
                    source, _ = presentation(base, shuffle)
                    cnf = R.physical_normalize(source, Counter())
                    truth = oracle(cnf)
                    assert truth == (seed_name == 'SAT')
                    classes, premise, adj = recover_graph(cnf)
                    covers = minimal_covers(adj)
                    outs = []
                    for cov in covers:
                        o = evaluate_cover(cnf, classes, cov)
                        o['size'] = len(cov)
                        outs.append(o)
                    m = min(o['size'] for o in outs)
                    mins = [o for o in outs if o['size'] == m]
                    adm = [o for o in mins if o['admissible']]
                    g = greedy(cnf)
                    row = dict(k=k, swap=swap, seed=seed_name, shuffle=shuffle, sha256=source_hash(cnf),
                               clauses=len(cnf), premise=premise, minimal_covers=len(covers), minimum_size=m,
                               minimum_covers=len(mins), minimum_admissible=len(adm),
                               minimum_admissible_strong_unsat=sum(not o['strong_sat'] for o in adm),
                               minimum_deciding=sum(o['decision'] != 'undecided' for o in mins),
                               wrong=sum(o['decision'] == ('UNSAT' if truth else 'SAT') for o in outs),
                               greedy=g)
                    if truth and smallest is None and row['minimum_admissible_strong_unsat']:
                        sat, model = solve(cnf)
                        assert sat and all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)
                        smallest = dict(k=k, swap=swap, shuffle=shuffle, sha256=row['sha256'], clauses=len(cnf),
                                        source=[list(c) for c in base] if shuffle is None else None,
                                        model_true=sorted(v for v, b in model.items() if b),
                                        covers=[dict(cover=[list(t) for t in c], **o) for c, o in zip(covers, outs)])
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    summary = Counter()
    for r in rows:
        key = f"{r['seed']}"
        summary[f'{key}|inputs'] += 1
        summary[f'{key}|minimum_covers'] += r['minimum_covers']
        summary[f'{key}|minimum_admissible'] += r['minimum_admissible']
        summary[f'{key}|minimum_admissible_strong_unsat'] += r['minimum_admissible_strong_unsat']
        summary[f'{key}|minimum_deciding'] += r['minimum_deciding']
        summary[f"{key}|greedy_{r['greedy'].get('decision')}"] += 1
        summary['wrong'] += r['wrong']
    print(json.dumps(dict(summary=dict(sorted(summary.items())), smallest=smallest, rows=rows), indent=1,
                     default=str))


if __name__ == '__main__':
    main()
