"""F7: two repaired groups -- per-group oriented covers joined by orientation 2-SAT (follow-up to F4).

Finding that motivates it: on the disjoint union of two coupled-guard sources
(each decided alone by F4), the F4 dispatcher runs out of budget -- F1 recovered
only the first group (discover stops at the first failed completion).

Route:
  1. capture EVERY group: discover runs with a completion hook that records
     (classes, anchor) and continues with the greedy completion (or the anchor
     when greedy fails), so all groups and all required blocks are seen;
  2. per group g and orientation o in {+, -}: F1's rule restricted to the
     group's INTRA tables (tables whose ports lie in g or outside every group):
     forced keeps, Konig cover, counted branching -> cover X_g(o) or infeasible;
  3. CROSS tables (ports in two groups): satisfied by (g, o) iff a port of the
     table has an o-type of g that X_g(o) keeps (ports outside every group
     satisfy it outright). Each cross table becomes a clause over the
     orientation Booleans o_g (True = '+'); a clause with more than two
     literals -> decline; infeasible (g, o) -> unit;
  (second arm `state_route`: group states = (orientation, inclusion-minimal
  cover) feasible on intra tables, joint search over their product against
  the cross tables, router fallback with minimum covers when none fits)
  4. 2-SAT over o_g; SAT -> force the union of the chosen covers through the
     certified repair path and let the ROUTER decide kernels and lift
     (layer_route(completion=True) under forced_complete). If the orientation
     2-SAT is UNSAT, force the per-group minimum covers and let the router's
     weak bound try to refute (no UNSAT claim from the orientation system).
Panel: two copies of A3's single-edge group (both orientations free) or a
coupled-guard group (k = 1, orientation forced) plus a free group; required
cross tables [x_A, y_B, y_B] with x, y in {a0, a1, N, P} (a0, a1 the edge
endpoints, positive; N the mate of a0, negative-only; P a free positive
endpoint): every single cross table and every pair (136 sets) per base, SAT
seed, canonical and signed 612383. Comparator: the F4 dispatcher on the single-
table sets and on the plain disjoint union. Truth by Z3; every SAT model is
checked by trial().

Run from the repository root: python3 -m experiments.claude_f7_two_groups
Written by Opus (Claude Opus 5.5) for todo.md task F7.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
import time

import networkx as nx

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
import experiments.claude_f4_union as F4
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a3_optimal_repair import graph_family
from experiments.claude_c3_joint_orientation import two_sat as lit_two_sat
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f1_oriented_cover import min_vertex_cover
from experiments.claude_r4_coupled_guards import add_table, coupled
from experiments.measure_cnf_completed_templates import HELD_OUT
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial


def capture_all(cnf):
    got = []

    def hook(classes, anchor, size, work):
        got.append((dict(classes), tuple(anchor), size))
        r = X.iterated_complete(classes, anchor, size, work)
        return r if r is not None else anchor[0]
    with X.patched():
        R.complete_template = hook
        cert = R.discover(cnf, Counter(), completion=True)
    return got, cert


def group_structure(classes, anchor):
    apos, aneg = anchor
    support = apos | aneg
    orient, norm, adj = {}, {}, defaultdict(set)
    for (pos, neg) in classes:
        if not ((pos | neg) & support):
            return None
        plus = not (pos & aneg) and not (neg & apos)
        minus = not (pos & apos) and not (neg & aneg)
        if plus:
            orient[(pos, neg)] = '+'
        elif minus:
            orient[(pos, neg)] = '-'
        else:
            continue
        norm[(pos, neg)] = (pos, neg) if plus else (neg, pos)
    keys = list(orient)
    for i, u in enumerate(keys):
        for v in keys[i + 1:]:
            (pu, nu), (pv, nv) = norm[u], norm[v]
            if (pu & nv) or (nu & pv):
                adj[u].add(v)
                adj[v].add(u)
    return dict(classes=classes, orient=orient, adj=adj)


def cover_for(st, tables, port_type, gi, o, counts):
    """F1's rule for one group and one orientation on its intra tables; returns a cover or None."""
    G = set(st['adj']) | {v for vs in st['adj'].values() for v in vs}
    forced, branch = set(), []
    for t in tables:
        mine = [port_type[p][1] for p in t if p in port_type and port_type[p][0] == gi]
        if len(mine) < len(t):                         # an outside port satisfies the table
            continue
        elig = {x for x in mine if st['orient'].get(x) == o}
        if not elig:
            return None
        if elig - G:
            continue
        if len(elig) == 1:
            forced |= elig
        else:
            branch.append(sorted(elig))
    best = None
    for pick in product(*branch) if branch else [()]:
        counts['choices_examined'] += 1
        keep = forced | set(pick)
        if any(v in st['adj'][u] for u in keep for v in keep):
            continue
        deleted = {v for u in keep for v in st['adj'][u]}
        cover = min_vertex_cover(G - keep - deleted, st['adj'], counts)
        if cover is None:
            continue
        if best is None or len(deleted | cover) < len(best):
            best = deleted | cover
    return best


def joint_route(raw, work):
    cnf = R.physical_normalize(raw, Counter())
    groups, cert = capture_all(cnf)
    if cert is None or not groups:
        return None, None
    sts = [group_structure(c, a) for c, a, _ in groups]
    if any(s is None for s in sts):
        work['premise_fails'] += 1
        return None, None
    port_type = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
    tables = [set(en) for act, en in cert['blocks'] if act]
    intra = defaultdict(list)
    cross = []
    for t in tables:
        gs = {port_type[p][0] for p in t if p in port_type}
        if len(gs) <= 1:
            for g in gs:
                intra[g].append(t)
        elif any(p not in port_type for p in t):
            continue                                   # an outside port satisfies it
        else:
            cross.append(t)
    covers = {(gi, o): cover_for(st, intra[gi], port_type, gi, o, work)
              for gi, st in enumerate(sts) for o in '+-'}
    clauses = []
    lit = lambda gi, o: (gi + 1) if o == '+' else -(gi + 1)
    for gi in range(len(sts)):
        for o in '+-':
            if covers[(gi, o)] is None:
                clauses.append((-lit(gi, o),))
    for t in cross:
        sat_by = set()
        for gi, o in covers:
            X_ = covers[(gi, o)]
            if X_ is None:
                continue
            if any(port_type[p][0] == gi and sts[gi]['orient'].get(port_type[p][1]) == o
                   and port_type[p][1] not in X_ for p in t):
                sat_by.add(lit(gi, o))
        if any(-l in sat_by for l in sat_by):
            continue                                   # satisfied in both orientations of one group
        if not sat_by:
            work['cross_table_unsatisfiable'] += 1
            return None, None
        if len(sat_by) > 2:
            work['cross_clause_too_wide'] += 1
            return None, None
        clauses.append(tuple(sorted(sat_by)))
    work['cross_tables'] += len(cross)
    model, _, _ = lit_two_sat(clauses, list(range(1, len(sts) + 1)))
    if model is None:
        work['orientation_2sat_unsat'] += 1
        chosen = {gi: min((c for c in (covers[(gi, '+')], covers[(gi, '-')]) if c is not None), key=len, default=set())
                  for gi in range(len(sts))}
    else:
        chosen = {gi: covers[(gi, '+' if model[gi + 1] else '-')] for gi in range(len(sts))}
    FORCE['ports'] = {p for gi, X_ in chosen.items() for t in X_ for p in sts[gi]['classes'][t]}
    with X.patched():
        R.complete_template = forced_complete
        return R.layer_route(raw, work, completion=True)


def kept_ok(st, port_type, gi, o, X_, t):
    return any(port_type[p][0] == gi and st['orient'].get(port_type[p][1]) == o and port_type[p][1] not in X_
               for p in t if p in port_type)


def state_route(raw, work):
    """Second arm: group STATES = (orientation, inclusion-minimal cover) feasible on intra tables;
    joint search over the product of states for the cross tables; router fallback, never a decline claim."""
    cnf = R.physical_normalize(raw, Counter())
    groups, cert = capture_all(cnf)
    if cert is None or not groups:
        return None, None
    sts = [group_structure(c, a) for c, a, _ in groups]
    if any(s is None for s in sts):
        return None, None
    port_type = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
    tables = [set(en) for act, en in cert['blocks'] if act]
    intra, cross = defaultdict(list), []
    for t in tables:
        gs = {port_type[p][0] for p in t if p in port_type}
        if any(p not in port_type for p in t):
            continue
        (intra[next(iter(gs))] if len(gs) == 1 else cross).append(t)
    states = []
    for gi, st in enumerate(sts):
        covers = [set(c) for c in minimal_covers(st['adj'])] or [set()]
        ok = [(o, X_) for o in '+-' for X_ in covers
              if all(kept_ok(st, port_type, gi, o, X_, t) for t in intra[gi])]
        ok.sort(key=lambda s_: len(s_[1]))
        work['group_states'] += len(ok)
        states.append(ok)
    choice = None
    for combo in product(*states):
        work['joint_states_tried'] += 1
        if all(any(kept_ok(sts[gi], port_type, gi, o, X_, t) for gi, (o, X_) in enumerate(combo)) for t in cross):
            choice = combo
            break
    if choice is None:
        work['no_joint_state'] += 1
        choice = [min(s_, key=lambda x: len(x[1])) if s_ else ('+', set()) for s_ in states]
    FORCE['ports'] = {p for gi, (o, X_) in enumerate(choice) for t in X_ for p in sts[gi]['classes'][t]}
    with X.patched():
        R.complete_template = forced_complete
        return R.layer_route(raw, work, completion=True)


def endpoints(raw, r):
    tw = 2 * r + 2
    ports = half_ports(raw, tw)
    a = [half_pair(ports, tw, i)[0] for i in range(r)]
    return dict(a0=a[0], a1=a[1], N=half_pair(ports, tw, 0)[1], P=a[2])


def shift(raw, off):
    return [tuple(l + off if l > 0 else l - off for l in c) for c in raw]


def bases():
    plain = graph_family([], 4, [(0, 1)])
    out = {}
    for name, A in (('free_free', plain), ('coupled_free', coupled([], 1))):
        off = max(abs(l) for c in A for l in c)
        B = shift(plain, off)
        pa = endpoints(A, 4)
        pb = {k: (v + off if v > 0 else v - off) for k, v in endpoints(plain, 4).items()}
        out[name] = (A + B, pa, pb)
    return out


def main():
    names = ['a0', 'a1', 'N', 'P']
    kinds = [(x, y) for x in names for y in names]
    rows, summary = [], Counter()
    for base_name, (raw0, pa, pb) in bases().items():
        sets = [(k,) for k in kinds] + list(combinations(kinds, 2))
        for tset in [()] + sets:
            raw = list(raw0)
            for x, y in tset:
                raw = add_table(raw, [pa[x], pb[y], pb[y]])
            for shuffle in (None, HELD_OUT):
                source, _ = presentation(raw, shuffle)
                cnf = R.physical_normalize(source, Counter())
                truth = oracle(cnf)
                new = trial(source, truth, joint_route, cutoff=True)
                st_arm = trial(source, truth, state_route, cutoff=True)
                summary[f'{base_name}|{"SAT" if truth else "UNSAT"}|states_{st_arm["status"]}'] += 1
                row = dict(base=base_name, tables=['%s_A/%s_B' % k for k in tset], shuffle=shuffle,
                           sha256=source_hash(cnf), truth=truth, f7=new['status'], f7_cpu=round(new['cpu_seconds'], 3),
                           states=st_arm['status'], states_cpu=round(st_arm['cpu_seconds'], 3),
                           joint_states_tried=st_arm['work']['joint_states_tried'],
                           no_joint_state=st_arm['work']['no_joint_state'],
                           orientation_unsat=new['work']['orientation_2sat_unsat'],
                           cross_tables=new['work']['cross_tables'])
                if len(tset) <= 1:
                    old = trial(source, truth, F4.new_route, cutoff=True)
                    row['f4'] = old['status']
                    row['f4_cpu'] = round(old['cpu_seconds'], 3)
                    summary[f'{base_name}|f4_{old["status"]}'] += 1
                rows.append(row)
                print(json.dumps(row), flush=True)
                v = 'SAT' if truth else 'UNSAT'
                summary[f'{base_name}|{v}|inputs'] += 1
                summary[f'{base_name}|{v}|f7_{new["status"]}'] += 1
                summary[f'{base_name}|orientation_unsat'] += row['orientation_unsat'] > 0
    print(json.dumps(dict(summary=dict(sorted(summary.items())), rows=rows), indent=1))


if __name__ == '__main__':
    main()
