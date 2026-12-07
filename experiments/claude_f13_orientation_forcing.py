"""F13: machine-check ORIENTATION FORCING per family member (premise of F10's lemma, from F12).

Orientation forcing for a repaired group: every source model fits the anchor or
its complement on the anchor support. For each member, every group the router
completes is captured with its bit variables (C._IDS['ids']) and its anchor;
Z3 is asked for a source model with
    not(all anchor literals true) and not(all anchor literals false)
on the anchor support (second, weaker check: can one model enable a
'+'-type port and a '-'-type port of the same group?). UNSAT = orientation forcing holds for that group (a
certificate-free but independent machine check per instance). SAT = a model
that fits neither -- the premise fails there (reported with the support split).

Members (SAT and UNSAT seeds, canonical and signed 612383):
  graph_family r = 4 with graphs none/edge/path/triangle/two edges, plus the
  extra tables [a_i]x3 and [N_i]x3 that F12 used; essential_family paired
  r = 2, 5, 8; prism side 3 r = 2, 4; coupled guards k = 1, 2; guarded star k = 7.

Run from the repository root: python3 -m experiments.claude_f13_orientation_forcing
Written by Opus (Claude Opus 5.5) for todo.md task F13.
"""
from collections import Counter
import json

import z3

import experiments.cnf_two_center_router as R
import experiments.claude_cycle_repair as C
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import guarded_star
from experiments.claude_a3_optimal_repair import graph_family
from experiments.claude_f7_two_groups import group_structure
from experiments.claude_r4_coupled_guards import add_table, coupled
from experiments.measure_cnf_completed_templates import HELD_OUT, essential_family
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_occurrence_elimination import prism_seed
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash


def capture_groups(cnf):
    got = []

    def hook(classes, anchor, size, work):
        got.append((tuple(anchor), size, list(C._IDS['ids']), dict(classes)))
        r = X.iterated_complete(classes, anchor, size, work)
        return r if r is not None else anchor[0]
    with X.patched():
        R.complete_template = hook
        R.discover(cnf, Counter(), completion=True)
    return got


def forcing_holds(cnf, anchor, size, ids):
    pos, neg = anchor
    lits = [ids[j] for j in range(size) if pos >> j & 1] + [-ids[j] for j in range(size) if neg >> j & 1]
    v = {}
    x = lambda l: v.setdefault(abs(l), z3.Bool(f'x{abs(l)}')) if l > 0 else z3.Not(v.setdefault(abs(l), z3.Bool(f'x{abs(l)}')))
    s = z3.Solver()
    for c in cnf:
        s.add(z3.Or([x(l) for l in c]))
    s.add(z3.Not(z3.And([x(l) for l in lits])))
    s.add(z3.Not(z3.And([z3.Not(x(l)) for l in lits])))
    return s.check() == z3.unsat, len(lits)


def mixed_enabling_possible(cnf, anchor, classes):
    """Weaker premise: can a source model enable a '+'-type port and a '-'-type port of one group at once?"""
    st = group_structure(classes, anchor)
    if st is None:
        return None
    plus = [p for t, ps in classes.items() if st['orient'].get(t) == '+' for p in ps]
    minus = [p for t, ps in classes.items() if st['orient'].get(t) == '-' for p in ps]
    if not plus or not minus:
        return False
    v = {}
    x = lambda l: v.setdefault(abs(l), z3.Bool(f'x{abs(l)}')) if l > 0 else z3.Not(v.setdefault(abs(l), z3.Bool(f'x{abs(l)}')))
    s = z3.Solver()
    for c in cnf:
        s.add(z3.Or([x(l) for l in c]))
    s.add(z3.Or([x(p) for p in plus]))
    s.add(z3.Or([x(p) for p in minus]))
    return s.check() == z3.sat


def members():
    out = {}
    for sname, seed in (('sat', []), ('unsat', CUBE)):
        for gname, edges in (('none', []), ('edge', [(0, 1)]), ('path', [(0, 1), (1, 2)]),
                             ('triangle', [(0, 1), (1, 2), (2, 0)]), ('two_edges', [(0, 1), (2, 3)])):
            raw = graph_family(seed, 4, edges)
            out[f'graph_{gname}_{sname}'] = raw
            ports = half_ports(raw, 10)
            a, N = half_pair(ports, 10, 3)
            out[f'graph_{gname}_aN_{sname}'] = add_table(add_table(raw, [a, a, a]), [N, N, N])
        for r in (2, 5, 8):
            out[f'paired_r{r}_{sname}'] = essential_family(seed, r, paired_defects=True)[0]
        for k in (1, 2):
            out[f'coupled_k{k}_{sname}'] = coupled(seed, k)
        out[f'guarded_star_k7_{sname}'] = guarded_star(seed, 8, 7)[0]
    for charge in (True, False):
        for r in (2, 4):
            out[f'prism3_r{r}_{"sat" if charge else "unsat"}'] = essential_family(prism_seed(3, charge), r,
                                                                                  paired_defects=True)[0]
    return out


def main():
    rows, stats = [], Counter()
    for name, raw in members().items():
        for shuffle in (None, HELD_OUT):
            source, _ = presentation(raw, shuffle)
            cnf = R.physical_normalize(source, Counter())
            truth = oracle(cnf)
            groups = capture_groups(cnf)
            res = [forcing_holds(cnf, a, s, ids) for a, s, ids, _ in groups]
            holds = all(h for h, _ in res)
            mixed = [mixed_enabling_possible(cnf, a, cl) for a, _, _, cl in groups]
            row = dict(member=name, shuffle=shuffle, sha256=source_hash(cnf), truth=truth, groups=len(groups),
                       anchor_literals=[n for _, n in res], forcing_holds=holds,
                       mixed_enabling_possible=mixed)
            rows.append(row)
            print(json.dumps(row), flush=True)
            key = 'SAT' if truth else 'UNSAT'
            stats[f'{key}|inputs'] += 1
            stats[f'{key}|forcing_holds'] += holds
            stats[f'{key}|no_group'] += not groups
            stats[f'{key}|mixed_enabling_possible'] += any(mixed)
    print(json.dumps(dict(stats=dict(sorted(stats.items())), rows=rows), indent=1))


if __name__ == '__main__':
    main()
