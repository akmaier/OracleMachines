"""A1: make the choice of repair affect a source verdict.

Generator `guarded_star(seed, r, k)`: the star family of claude_challenge_claim
(centre a = first endpoint of half-pair 0, leaves b_1..b_k, a fresh bit z_j per
leaf with (-a v z_j), (-b_j v -z_j)) plus one NEW required width-3 table T*
whose three fresh selectors carry exactly the centre's demand set D(a) (odd
parity, so at least one selector must be on). Ports with identical demands
form one type, so the centre type now has 4 ports, and setting it aside
removes every port of T*.

For k >= 2 the unique minimum local deletion is {type(a)} (one type); the
alternative {type(b_1), ..., type(b_k)} also makes the parity completion
consistent. Each deletion set is FORCED through the iterated-repair
certificate path (every set-aside type lies on the contradictory walk of its
step, replayed by claude_repair_compose), so the router's own strong and weak
kernels are used:
  * centre deletion: strong kernel UNSAT (T* lost every port) and weak kernel
    SAT -> inconclusive; the SAT source is not decided by this repair;
  * leaf deletion: strong kernel SAT; its model lifts to the original CNF.
Also run: the greedy+reverse-delete rule (fewest ports first), the previous
portfolio (completion=True without repair), a signed copy, the UNSAT cube
control, and the exact minimum by exhaustive search over deletion sets of the
walk types. Smallest example: r = 3, k = 2.

Run from the repository root: python3 -m experiments.claude_a1_repair_verdict
Written by Opus (Claude Opus 5.5) for todo.md task A1.
"""
from collections import Counter
from itertools import combinations
import json

import experiments.cnf_two_center_router as R
import experiments.claude_cycle_repair as C
import experiments.claude_repair_compose as X
from experiments.claude_challenge_claim import star_family
from experiments.cnf_affine_boundary_panel import parity
from experiments.measure_cnf_completed_templates import HELD_OUT
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial


def guarded_star(seed, r, k):
    raw = star_family(seed, r, k)
    twins = 2 * r + 2
    ports = half_ports(raw, twins)
    a = half_pair(ports, twins, 0)[0]
    leaves = [half_pair(ports, twins, j)[0] for j in range(1, k + 1)]
    demand = sorted({c[1] for c in raw if len(c) == 2 and c[0] == -a}, key=abs)
    top = max(abs(l) for c in raw for l in c)
    sel = [top + 1, top + 2, top + 3]
    raw = list(raw) + [tuple(c) for c in parity(sel, 1)]
    raw += [(-s, t) for s in sel for t in demand]
    return raw, a, leaves


FORCE = {'ports': None}


def forced_complete(classes, anchor, size, work):
    """Iterated repair whose set-aside on each walk is taken from the forced port set."""
    wanted = {t for t, members in classes.items() if set(members) & FORCE['ports']}
    ids = C._IDS['ids']
    node = lambda x: 0 if x == size else ids[x]
    skip, steps = [], []
    while True:
        values, cycle = C._solve(X._edges_skip(classes, anchor, size, set(skip)), size, work)
        if values is not None:
            break
        labels = [e[3] for e in cycle if e[3] is not anchor and e[3] in wanted and e[3] not in skip]
        if not labels:
            X.REPAIRS.append('failed')
            return None
        t = labels[0]
        skip.append(t)
        steps.append(dict(set_aside=C.to_literals(t, ids),
                          cycle=[[node(u), node(v), o, 'anchor' if l is anchor else C.to_literals(l, ids)]
                                 for u, v, o, l in cycle]))
    positive = C._positive(values, size)
    full = (1 << size) - 1
    if not all(C.ORIGINAL['misses_both'](t, (positive, full ^ positive)) for t in skip):
        X.REPAIRS.append('failed')
        return None
    X.REPAIRS.append(steps or None)
    return positive


def forced_arm(cnf, raw_source, sat, ports):
    """Return kernel verdicts and the decision of the forced deletion set."""
    FORCE['ports'] = set(ports)
    with X.patched():
        R.complete_template = forced_complete
        cert = R.discover(cnf, Counter(), completion=True)
        if cert is None:
            return dict(certificate=False)
        layer = R.replay(cnf, cert, Counter(), completion=True)
        result = trial(raw_source, sat, lambda raw, w: R.layer_route(raw, w, completion=True), cutoff=True)
    steps = sum(len(rep) for rep in cert['repairs'] if isinstance(rep, list))
    return dict(certificate=True, set_asides=steps,
                excluded_ports=len(cert['excluded_ports']),
                strong_sat=oracle(layer.strong), weak_sat=oracle(layer.weak),
                strong_clauses=len(layer.strong), weak_clauses=len(layer.weak),
                route=result['status'], answer=result['answer'],
                direct=result['answer'] is not None and not result['work']['previous_fallbacks'],
                cpu_seconds=result['cpu_seconds'])


CAPTURE = []


def exact_minimum(cnf):
    """Enumerate deletion sets of walk types by size; return minimum size and all minimum sets."""
    def capture(classes, anchor, size, work):
        CAPTURE.append((dict(classes), anchor, size))
        return None
    CAPTURE.clear()
    with X.patched():
        R.complete_template = capture
        R.discover(cnf, Counter(), completion=True)
    classes, anchor, size = max(CAPTURE, key=lambda c: len(c[0]))
    # Candidate types: those appearing on some contradictory walk while deleting greedily.
    candidates = set()
    skip = []
    for _ in range(64):
        values, cycle = C._solve(X._edges_skip(classes, anchor, size, set(skip)), size, Counter())
        if values is not None:
            break
        labels = [e[3] for e in cycle if e[3] is not anchor]
        candidates.update(labels)
        skip.append(labels[0])
    candidates = sorted(candidates)
    full = (1 << size) - 1
    for m in range(len(candidates) + 1):
        hits = []
        for subset in combinations(candidates, m):
            values, _ = C._solve(X._edges_skip(classes, anchor, size, set(subset)), size, Counter())
            if values is None:
                continue
            positive = C._positive(values, size)
            if all(C.ORIGINAL['misses_both'](t, (positive, full ^ positive)) for t in subset):
                hits.append(subset)
        if hits:
            ports = [sorted(classes[t]) for t in hits[0]]
            return m, len(hits), [[len(classes[t]) for t in h] for h in hits], ports
    return None, 0, [], []


def run_case(seed_name, seed, r, k, shuffle):
    raw, a, leaves = guarded_star(seed, r, k)
    sat = seed_name == 'SAT'
    source, mapping = presentation(raw, shuffle)
    cnf = R.physical_normalize(source, Counter())
    assert oracle(cnf) == sat
    port = (lambda p: mapping[p]) if shuffle is not None else (lambda p: p)
    minimum, n_min, min_sizes, _ = exact_minimum(cnf)
    centre = forced_arm(cnf, source, sat, [port(a)])
    leaves_arm = forced_arm(cnf, source, sat, [port(b) for b in leaves])
    greedy = trial(source, sat, X.iterated_route, cutoff=True)
    previous = trial(source, sat, lambda raw, w: R.layer_route(raw, w, completion=True), cutoff=True)
    return dict(seed=seed_name, r=r, k=k, shuffle=shuffle, sha256=source_hash(cnf), clauses=len(raw),
                exact_minimum_types=minimum, minimum_sets=n_min, minimum_set_port_counts=min_sizes,
                centre_deletion=centre, leaf_deletion=leaves_arm,
                greedy_reverse_delete=dict(status=greedy['status'], answer=greedy['answer'],
                                           cpu_seconds=greedy['cpu_seconds']),
                previous_portfolio=dict(status=previous['status'], answer=previous['answer'],
                                        cpu_seconds=previous['cpu_seconds']))


def main():
    rows = []
    for r, k in ((3, 2), (8, 7)):
        for name, seed in (('SAT', []), ('UNSAT', CUBE)):
            for shuffle in (None, HELD_OUT):
                rows.append(run_case(name, seed, r, k, shuffle))
                x = rows[-1]
                print(json.dumps(dict(seed=name, r=r, k=k, shuffle=shuffle, min=x['exact_minimum_types'],
                                      n_min=x['minimum_sets'], centre=(x['centre_deletion'].get('strong_sat'),
                                      x['centre_deletion'].get('weak_sat'), x['centre_deletion'].get('answer')),
                                      leaves=(x['leaf_deletion'].get('strong_sat'), x['leaf_deletion'].get('weak_sat'),
                                              x['leaf_deletion'].get('answer')),
                                      greedy=x['greedy_reverse_delete']['answer'],
                                      previous=x['previous_portfolio']['status'])), flush=True)
    print(json.dumps(rows, indent=1, default=str))


if __name__ == '__main__':
    main()
