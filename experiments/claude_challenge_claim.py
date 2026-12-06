"""Challenge the week's strongest claim: iterated cycle repair + reverse-delete.

Claim under test (Tue Dec 8 result): greedy one-type set-aside on each
contradictory parity walk, followed by reverse-delete, reaches the minimum
number of set-asides and decides the source.

A. Star counterexample to minimality. essential_family(seed, r) plus a star of
   k defects: the first endpoint a of half-pair 0 and the first endpoint b_j of
   half-pair j (j = 1..k) get a fresh bit z_j with (-a v z_j), (-b_j v -z_j).
   All endpoints fit the ordinary anchor's positive orientation, so every
   conflict is local to z_j; the unique minimum set-aside is {type(a)} (size 1).
   Greedy + reverse-delete returns an INCLUSION-minimal set, which may be all k
   leaves, depending on the presentation's tie-break. Measured over 10 signed
   renamings for (r, k) = (8, 7) and (16, 15), both seed verdicts; the exact
   minimum is computed by bounded-depth branching (every contradictory walk
   must lose one of its non-anchor types; iterative deepening), the analogue of
   the external watch's two-witness deletion tree.
B. Cost charging on the paired-defect family r = 2, 5, 8, 16, 32 (canonical
   SAT and UNSAT): candidate generation, recognition (type pairs, port pairs),
   joint states (parity systems), solving (kernel clauses), storage
   (certificate bytes) and checking (replay counters), with CPU time. Table
   width is fixed at 3, so growth is growing work by the same finite code.
C. External-watch prediction (5 Dec 2026, nested hole lists): on all 4,096
   three-row, four-hole 0/1 incidence matrices, the minimum number of holes
   whose deletion makes the row lists a chain under inclusion is 0 on 1,066,
   1 on 2,304 and 2 on 726. Recomputed here by exhaustive deletion.

Run from the repository root: python3 -m experiments.claude_challenge_claim
Written by Opus (Claude Opus 5.5) for todo.md task "Challenge the strongest claim".
"""
from collections import Counter
from itertools import combinations, product
import json
import time

import experiments.cnf_two_center_router as R
import experiments.claude_cycle_repair as C
import experiments.claude_repair_compose as X
from experiments.measure_cnf_completed_templates import essential_family
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation
from experiments.measure_cnf_one_type_repair import trial

RENAMINGS = tuple(range(7001, 7011))


def star_family(seed, r, k):
    raw, plan = essential_family(seed, r)
    twins = 2 * r + 2
    ports = half_ports(raw, twins)
    top = max(abs(l) for c in raw for l in c)
    a = half_pair(ports, twins, 0)[0]
    for j in range(1, k + 1):
        b = half_pair(ports, twins, j)[0]
        z = top + j
        raw.extend([(-a, z), (-b, -z)])
    return raw


CAPTURE = []


def capturing_complete(classes, anchor, size, work):
    CAPTURE.append((dict(classes), anchor, size, list(C._IDS['ids'])))
    return X.iterated_complete(classes, anchor, size, work)


def minimum_set_aside(classes, anchor, size, limit=6):
    """Exact minimum by iterative deepening over walk types (each walk loses one type)."""
    nodes = Counter()

    def search(skip, budget):
        nodes['search_nodes'] += 1
        values, cycle = C._solve(X._edges_skip(classes, anchor, size, set(skip)), size, Counter())
        if values is not None:
            positive = C._positive(values, size)
            full = (1 << size) - 1
            if all(C.ORIGINAL['misses_both'](t, (positive, full ^ positive)) for t in skip):
                return list(skip)
            return None
        if budget == 0:
            return None
        labels = []
        for e in cycle:
            if e[3] is not anchor and e[3] not in labels and e[3] not in skip:
                labels.append(e[3])
        for t in labels:
            found = search(skip + [t], budget - 1)
            if found is not None:
                return found
        return None

    for budget in range(limit + 1):
        found = search([], budget)
        if found is not None:
            return len(found), nodes['search_nodes']
    return None, nodes['search_nodes']


def star_panel():
    rows = []
    for r, k in ((8, 7), (16, 15)):
        for sat in (True, False):
            base = star_family([] if sat else CUBE, r, k)
            for seed in RENAMINGS:
                source, _ = presentation(base, seed)
                cnf = R.physical_normalize(source, Counter())
                CAPTURE.clear()
                with X.patched():
                    R.complete_template = capturing_complete
                    work = Counter()
                    cert = R.discover(cnf, work, completion=True)
                steps = sum(len(rep) for rep in (cert['repairs'] if cert else []) if isinstance(rep, list))
                classes, anchor, size, _ = max(CAPTURE, key=lambda c: len(c[0]))
                minimum, nodes = minimum_set_aside(classes, anchor, size)
                result = trial(source, sat, X.iterated_route, cutoff=True)
                rows.append(dict(r=r, k=k, sat=sat, renaming=seed, set_asides=steps if cert else None,
                                 minimum=minimum, branching_nodes=nodes, decided=result['answer'],
                                 status=result['status'], cpu_seconds=result['cpu_seconds']))
                print(json.dumps(rows[-1]), flush=True)
    return rows


def cost_panel():
    rows = []
    for r in (2, 5, 8, 16, 32):
        for sat in (True, False):
            base, _ = essential_family([] if sat else CUBE, r, paired_defects=True)
            cnf = R.physical_normalize(base, Counter())
            with X.patched():
                d = Counter()
                t0 = time.process_time()
                cert = R.discover(cnf, d, completion=True)
                t1 = time.process_time()
                rp = Counter()
                layer = R.replay(cnf, cert, rp, completion=True)
                t2 = time.process_time()
            result = trial(base, sat, X.iterated_route, cutoff=True)
            rows.append(dict(
                r=r, sat=sat, clauses=len(cnf),
                candidates=d['repair_candidates_tried'], contradictions=d['completion_contradictions'],
                recognition_type_pairs=d['bound_type_pairs'], recognition_port_pairs_avoided=d['bound_uncompressed_port_pairs'],
                peak_group_types=d['bound_peak_group_types'], parity_edge_visits=d['repair_edge_visits'],
                joint_states=d['residual_systems_solved'] + d['minimize_solves'],
                strong_kernel=len(layer.strong), weak_kernel=len(layer.weak),
                certificate_bytes=len(json.dumps(cert, default=str)),
                replay_types=rp['completion_replay_types'], replay_cycle_edges=rp['repair_replay_edges'],
                replay_inner_type_pairs=rp['inner_checked_type_pairs'],
                discover_seconds=round(t1 - t0, 3), replay_seconds=round(t2 - t1, 3),
                route_seconds=result['cpu_seconds'], decided=result['answer']))
            print(json.dumps(rows[-1]), flush=True)
    return rows


def watch_prediction():
    counts = Counter()
    for bits in range(1 << 12):
        rows = [frozenset(h for h in range(4) if bits >> (4 * i + h) & 1) for i in range(3)]
        best = None
        for k in range(5):
            for dele in combinations(range(4), k):
                d = set(dele)
                lists = [r - d for r in rows]
                if all(a <= b or b <= a for a, b in combinations(lists, 2)):
                    best = k
                    break
            if best is not None:
                break
        counts[best] += 1
    return dict(sorted(counts.items()))


def main():
    watch = watch_prediction()
    print(json.dumps(dict(watch=watch)), flush=True)
    star = star_panel()
    costs = cost_panel()
    print(json.dumps(dict(watch=watch, star=star, costs=costs), indent=1))


if __name__ == '__main__':
    main()
