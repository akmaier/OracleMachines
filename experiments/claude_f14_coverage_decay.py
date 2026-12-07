"""F14: coverage of the polynomial selector routes on F9 reductions of random 3-SAT.

F9 proved mixed two-group selector tables NP-hard by reducing 3-SAT. Here the
reduction is applied to random 3-SAT at the threshold ratio 4.26 for
n = 10, 20, 30, 40 (20 seeds each, clauses on distinct variables), and the
polynomial routes are run on the reduced sources:
  C3 (R2 c3_route), R6 parity_route, F3 exact mixed_route, and F3's SAT-only
  heuristic (greedy decisions; SAT answers are checked models, never UNSAT).
Truth: Z3 on the reduced source, which must equal Z3 on phi.
Prediction tested: UNSAT coverage collapses first as n grows.

Run from the repository root: python3 -m experiments.claude_f14_coverage_decay
Written by Opus (Claude Opus 5.5) for todo.md task F14.
"""
from collections import Counter
import json
import random
import time

from experiments.cnf_affine_boundary_panel import parity
from experiments.claude_f3_mixed_groups import mixed_route
from experiments.claude_f9_mixed_hardness import reduce
from experiments.claude_r2_safe_entry import c3_route
from experiments.claude_r6_parity_bits import parity_route
from experiments.claude_selector_conflicts import normalize, solve


def source(tables):
    """claude_c1_direct_lift.two_bit_source with selectors placed above every bit variable
    (two_bit_source starts selectors at 100, which collides with groups >= 50)."""
    groups = max(g for t in tables for g, _ in t)
    raw, nxt = [], 2 * groups + 1
    for table in tables:
        sel = list(range(nxt, nxt + len(table)))
        nxt += len(table)
        raw.extend(tuple(c) for c in parity(sel, 1))
        for s_, (g, (b1, b2)) in zip(sel, table):
            raw.append((-s_, (2 * g - 1) * (1 if b1 else -1)))
            raw.append((-s_, (2 * g) * (1 if b2 else -1)))
    return raw


def random_3sat(n, seed):
    rng = random.Random(f'claude-f14:{n}:{seed}')
    m = round(4.26 * n)
    return [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3)) for _ in range(m)]


def main():
    stats = Counter()
    rows = []
    for n in (10, 20, 30, 40):
        for seed in range(20):
            phi = random_3sat(n, seed)
            truth = solve([tuple(c) for c in phi])[0]
            cnf = normalize(source(reduce(phi, n)))
            assert solve(cnf)[0] == truth
            v = 'SAT' if truth else 'UNSAT'
            row = dict(n=n, seed=seed, truth=truth, clauses=len(cnf))
            for name, fn in (('c3', lambda c: c3_route(c, Counter())), ('r6', lambda c: parity_route(c, Counter())),
                             ('f3_exact', lambda c: mixed_route(c, Counter())),
                             ('f3_greedy_sat', lambda c: mixed_route(c, Counter(), greedy=True))):
                t0 = time.process_time()
                verdict, reason, cert = fn(cnf)
                cpu = time.process_time() - t0
                if verdict == 'SAT':
                    assert truth and all(any(cert[abs(l)] == (l > 0) for l in c) for c in cnf)
                elif verdict == 'UNSAT':
                    assert not truth
                row[name] = verdict
                row[f'{name}_cpu'] = round(cpu, 3)
                stats[f'n{n}|{v}|{name}_decided'] += verdict != 'declined'
            stats[f'n{n}|{v}|inputs'] += 1
            rows.append(row)
            print(json.dumps(row), flush=True)
    print(json.dumps(dict(stats=dict(sorted(stats.items())), rows=rows), indent=1))


if __name__ == '__main__':
    main()
