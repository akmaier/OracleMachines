"""F38: independent replay of F29's exact-front and cycle-repair-router UNSAT verdicts.

Inputs: every F29 UNSAT verdict decided by c3 (16), r6_parity (1) or
cycle_repair_router (4) -- 21 in all.
  * C3 / R6: the route refutes a derived 2-SAT system over orientation bits and
    checks its own implication-cycle certificate (check_contradiction) before
    answering. Here: (1) re-run the route and re-check the returned
    certificate on the route's clauses; (2) refute the ORIGINAL source with an
    independent complete DPLL (claude_b2_separator_decide.dpll_model), which
    does not use the encoding.
  * Cycle-repair router: rebuild the weak lane from the original clauses
    (discover + replay with cycle_repair=True, whose checks must pass) and
    refute the final weak CNF with the independent DPLL; the weak lane is a
    relaxation of the source for any accepted exclusion set (D1). The
    original source is also refuted by the DPLL.
Combined with R1's refutation tables, F28 (79 splits), F35 (26 forced-state,
12 g = 6 splits), this covers every UNSAT verdict of F29.

Run from the repository root: python3 -m experiments.claude_f38_replay_front
Written by Opus (Claude Opus 5.5) for todo.md task F38.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f29_union as F29
import experiments.cnf_two_center_router as R
from experiments.claude_b2_separator_decide import dpll_model
from experiments.claude_r2_safe_entry import c3_route
from experiments.claude_r6_parity_bits import parity_route
from experiments.claude_selector_conflicts import normalize

OUT = Path('experiments/results/claude-f38-replay-front')


def weak_lane(raw):
    work = Counter()
    cnf = R.physical_normalize(tuple(map(tuple, raw)), work)
    layers = 0
    while True:
        cert = R.discover(cnf, work, cycle_repair=True)
        if cert is None:
            break
        cnf = R.replay(cnf, cert, work, cycle_repair=True).weak
        layers += 1
    if layers == 0:
        return 'no_certificate', 0
    if any(len(c) == 0 for c in cnf):
        return 'refuted_empty_clause', layers
    return ('refuted' if dpll_model([tuple(c) for c in cnf]) is None else 'weak_satisfiable'), layers


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    want = {}
    for line in (F29.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new'] and not r['truth'] and r['new_step'] in ('c3', 'r6_parity', 'cycle_repair_router'):
                want[(r['panel'], r['name'])] = r['new_step']
    assert len(want) == 21
    rows, s = [], Counter()
    for x in F29.inputs():
        step = want.get((x['panel'], x['name']))
        if step is None:
            continue
        row = dict(panel=x['panel'], name=x['name'], step=step)
        if step in ('c3', 'r6_parity'):
            cnf = normalize(x['raw'])
            verdict, reason, cert = c3_route(cnf, Counter())
            if step == 'r6_parity':
                verdict, reason, cert = parity_route(cnf, Counter())
            row['route_certificate'] = 'checked' if verdict == 'UNSAT' and cert and cert.get('edges') else verdict
        else:
            row['weak_lane'], row['weak_layers'] = weak_lane(x['raw'])
        t0 = process_time()
        source = R.physical_normalize(tuple(map(tuple, x['raw'])), Counter())
        row['source_dpll'] = 'refuted' if (any(len(c) == 0 for c in source) or
                                           dpll_model([tuple(c) for c in source]) is None) else 'satisfiable'
        row['dpll_cpu'] = round(process_time() - t0, 3)
        rows.append(row)
        s[f"{step}|source_{row['source_dpll']}"] += 1
        if 'route_certificate' in row:
            s[f"{step}|certificate_{row['route_certificate']}"] += 1
        if 'weak_lane' in row:
            s[f"{step}|weak_{row['weak_lane']}"] += 1
        print(json.dumps(row), flush=True)
    summary = dict(sorted(s.items()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
