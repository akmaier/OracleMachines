"""F5: exact fixpoint of 2-SAT equivalences and GF(2) elimination for 2-CNF + XOR (follow-up to F3).

System (C3 two-group tables, as compiled in F3): 2-CNF over {p_g, q_g, e_g} plus
one XOR row e_g + p_g + q_g = 0 per mixed group (parity-only groups use e only).
Fixpoint, each step sound (every source model satisfies every derived fact):
  1. 2-SAT on the current clauses; UNSAT -> source UNSAT;
  2. forced literals (-l ->* l) and literal equivalences (strongly connected
     components of the implication graph: x and y in one SCC => x == y);
  3. substitute into every XOR row: forced variables become constants, each
     variable is replaced by its SCC representative with sign (rhs flips);
     repeated variables cancel mod 2;
  4. Gaussian elimination over GF(2) to reduced row echelon form;
     a row 0 = 1 -> UNSAT; a row with one variable -> unit; a row with two
     variables -> binary equivalence (two clauses); every such derived fact is
     recorded with the rows it came from;
  5. add the new units / equivalences to the 2-CNF and repeat until nothing
     new is derived.
Outcome: UNSAT at step 1 or 4 (derivation saved and replayed); SAT when every
XOR row has been eliminated to 0 = 0 relative to the 2-CNF facts (then every
2-SAT model satisfies the XORs; checked) and the lift holds on all source
clauses; otherwise declined `stuck_fixpoint` (rows of >= 3 variables remain).
Second arm (probing=True): when stuck, failed-literal probing of depth one --
for each literal l, run the same fixpoint on clauses + (l); if it derives UNSAT,
-l is implied (sound) and is added; restart. Polynomial: <= 2n fixpoints per
learned literal.
The probing arm runs on all 1,585
inputs (an earlier version looped by re-learning forced literals; forced variables are now skipped).
Panel: F3's 1,585 exact-arm declines (canonical and signed 909), including the
UNSAT index 7719. Comparator: F3 exact arm. Z3 validates only.

Run from the repository root: python3 -m experiments.claude_f5_xor_fixpoint
Written by Opus (Claude Opus 5.5) for todo.md task F5.
"""
from collections import Counter, defaultdict
import json
import time

import networkx as nx

from experiments.claude_c1_direct_lift import two_bit_source
from experiments.claude_c3_joint_orientation import table_clauses
from experiments.claude_c3_joint_orientation import two_sat as bits_two_sat
from experiments.claude_f3_mixed_groups import mixed_route
from experiments.claude_r2_safe_entry import Decline, c3_route, lift, recognize
from experiments.claude_r6_parity_bits import E_BASE, complementary, panel, parity_literal
from experiments.claude_selector_conflicts import normalize, solve
from experiments.measure_cnf_binary_block_join import presentation

SIGNED = 909


def compile_system(cnf, meter):
    info, rows = recognize(cnf, meter)
    group_of = {s: gi for gi, g in enumerate(info) for s in g['ports']}
    kinds, tables = defaultdict(set), []
    for required, table in rows:
        if not required:
            continue
        by = defaultdict(set)
        for s in table:
            by[group_of[s]].add(info[group_of[s]]['ports'][s])
        if len(by) > 2:
            raise Decline('three_group_table')
        tables.append((table, by))
        for g, vals in by.items():
            if len(by) == 1:
                kinds[g].add('parity' if complementary(vals) else 'bit')
            else:
                kinds[g].add('parity' if len(vals) == 2 and complementary(vals) else 'bit')
    parity_only = {g for g, k in kinds.items() if k == {'parity'}}
    mixed = {g for g, k in kinds.items() if k == {'parity', 'bit'}}
    clauses = []
    for table, by in tables:
        if len(by) == 1:
            (g, vals), = by.items()
            if g in parity_only:
                if len(vals) == 2:
                    clauses.append((parity_literal(g, vals, info),))
            else:
                clauses += table_clauses(table, info, group_of)[0]
            continue
        sides = []
        for g, vals in by.items():
            if len(vals) == 2 and complementary(vals):
                sides.append([parity_literal(g, vals, info)])
            elif len(vals) == 1:
                sides.append(sorted(next(iter(vals))))
            else:
                sides.append(sorted(frozenset.intersection(*vals)))
        clauses += [(a, b) for a in sides[0] for b in sides[1]]
    variables = sorted({b for g in info for b in g['bits']} | {E_BASE + g for g in parity_only | mixed})
    xors = [(frozenset((E_BASE + g, *info[g]['bits'])), 0) for g in sorted(mixed)]
    return info, rows, group_of, parity_only, mixed, clauses, variables, xors


def implication_graph(clauses, variables):
    g = nx.DiGraph()
    for v in variables:
        g.add_nodes_from((v, -v))
    for c in clauses:
        a, b = (c[0], c[0]) if len(c) == 1 else c
        g.add_edge(-a, b)
        g.add_edge(-b, a)
    return g


def facts(clauses, variables):
    """Representative literal for every variable (or True/False if forced)."""
    g = implication_graph(clauses, variables)
    comp = {}
    for i, scc in enumerate(nx.strongly_connected_components(g)):
        for n in scc:
            comp[n] = i
    rep_of_comp = {}
    for v in variables:                                  # smallest variable in an SCC represents it
        for l in (v, -v):
            rep_of_comp.setdefault(comp[l], l)
    value = {}
    for v in variables:
        if nx.has_path(g, -v, v):
            value[v] = True
        elif nx.has_path(g, v, -v):
            value[v] = False
    rep = {v: rep_of_comp[comp[v]] for v in variables}
    return value, rep


def gauss(rows):
    """rows: list of (set of vars, rhs). Returns RREF rows."""
    rows = [(set(vs), r) for vs, r in rows]
    out = []
    while rows:
        vs, r = rows.pop()
        for pv, (pvs, pr) in out:
            if pv in vs:
                vs ^= pvs
                r ^= pr
        if not vs:
            if r:
                return None
            continue
        pivot = min(vs)
        new_out = []
        for pv, (pvs, pr) in out:
            if pivot in pvs:
                pvs, pr = pvs ^ vs, pr ^ r
            new_out.append((pv, (pvs, pr)))
        out = new_out + [(pivot, (vs, r))]
    return [x for _, x in out]


def closure(clauses, variables, xors, meter):
    """Run the fixpoint. Returns ('UNSAT', reason, derivation) / ('SAT', model, derivation) / ('stuck', None, derivation)."""
    clauses = list(clauses)
    derivation = []
    while True:
        meter['rounds'] += 1
        model, cert, _ = bits_two_sat(clauses, variables)
        if model is None:
            return 'UNSAT', 'two_sat_contradiction', derivation
        value, rep = facts(clauses, variables)
        reduced = []
        for vs, r in xors:
            nv, nr = set(), r
            for v in vs:
                if v in value:
                    nr ^= value[v]
                    continue
                lit = rep[v]
                if lit < 0:
                    nr ^= 1
                nv ^= {abs(lit)}
            reduced.append((nv, nr))
        ech = gauss(reduced)
        meter['gauss_rows'] += len(reduced)
        if ech is None:
            return 'UNSAT', 'gf2_contradiction', derivation
        new = []
        for vs, r in ech:
            if len(vs) == 1:
                (v,) = vs
                c = [(v if r else -v,)]
            elif len(vs) == 2:
                a, b = sorted(vs)
                bb = -b if r else b                      # a xor b = r
                c = [(-a, bb), (a, -bb)]
            else:
                continue
            new += [tuple(cl) for cl in c if tuple(cl) not in clauses]
        if new:
            clauses += new
            derivation.append(new)
            continue
        if any(len(vs) >= 3 for vs, _ in ech):
            return 'stuck', clauses, derivation
        return 'SAT', model, derivation


def fixpoint_route(cnf, meter, probing=False):
    try:
        info, rows, group_of, parity_only, mixed, clauses, variables, xors = compile_system(cnf, meter)
    except Decline as d:
        return 'declined', str(d), None
    probes = []
    while True:
        status, data, derivation = closure(clauses, variables, xors, meter)
        if status == 'UNSAT':
            return 'UNSAT', data, dict(derived=derivation, failed_literals=probes)
        if status == 'SAT':
            model = data
            break
        if not probing:
            return 'declined', 'stuck_fixpoint', None
        clauses = data
        learned = None
        decided, _ = facts(clauses, variables)           # skip forced variables: re-learning them loops
        for v in variables:                              # failed-literal probing, depth one
            if v in decided:
                continue
            for l in (v, -v):
                meter['probes'] += 1
                if closure(clauses + [(l,)], variables, xors, meter)[0] == 'UNSAT':
                    learned = -l
                    break
            if learned is not None:
                break
        if learned is None:
            return 'declined', 'stuck_after_probing', None
        probes.append(learned)
        clauses = clauses + [(learned,)]
    x = {v: b for v, b in model.items() if v < E_BASE}
    for vs, r in xors:
        assert sum(model[v] for v in vs) % 2 == r
    for g in parity_only:
        p, q = info[g]['bits']
        x[p], x[q] = False, model[E_BASE + g]
    for gi in info:
        for b in gi['bits']:
            x.setdefault(b, False)
    return lift(cnf, rows, x, lambda s: all(x[abs(l)] == (l > 0) for l in info[group_of[s]]['ports'][s]), meter)


PROBE_SAMPLE = set()


def main():
    global PROBE_SAMPLE
    import random
    stuck = [i for i, tables in enumerate(panel())
             if c3_route(normalize(two_bit_source(tables)), Counter())[1] == 'complementary_side'
             and mixed_route(normalize(two_bit_source(tables)), Counter())[0] == 'declined']
    PROBE_SAMPLE = set(stuck)
    t0 = time.process_time()
    stats, special = Counter(), None
    for i, tables in enumerate(panel()):
        cnf = normalize(two_bit_source(tables))
        if c3_route(cnf, Counter())[1] != 'complementary_side':
            continue
        if mixed_route(cnf, Counter())[0] != 'declined':
            continue
        for shuffle in (None, SIGNED):
            src = cnf if shuffle is None else normalize(presentation(two_bit_source(tables), shuffle)[0])
            assert mixed_route(src, Counter())[0] == 'declined'
            z = solve(src)[0]
            key = 'canonical' if shuffle is None else 'signed'
            pm = Counter()
            if i != 7719 and i not in PROBE_SAMPLE:
                pv, preason, pcert = 'skipped', 'not_in_probe_sample', None
            else:
                pv, preason, pcert = fixpoint_route(src, pm, probing=True)
            if pv == 'SAT':
                assert z and all(any(pcert[abs(l)] == (l > 0) for l in c) for c in src)
            elif pv == 'UNSAT':
                assert not z
            stats[f'{key}|probing:{pv}:{preason}'] += 1
            stats[f'{key}|probing_max_probes'] = max(stats[f'{key}|probing_max_probes'], pm['probes'])
            meter = Counter()
            verdict, reason, cert = fixpoint_route(src, meter)
            if verdict == 'SAT':
                assert z and all(any(cert[abs(l)] == (l > 0) for l in c) for c in src)
            elif verdict == 'UNSAT':
                assert not z
            stats[f'{key}|inputs'] += 1
            stats[f'{key}|{"sat" if z else "unsat"}'] += 1
            stats[f'{key}|{verdict}:{reason}'] += 1
            stats[f'{key}|max_rounds'] = max(stats[f'{key}|max_rounds'], meter['rounds'])
            if i == 7719 and shuffle is None:
                special = dict(index=i, tables=tables, verdict=verdict, reason=reason,
                               probing=dict(verdict=pv, reason=preason, certificate=pcert if pv == 'UNSAT' else None))
    print(json.dumps(dict(stats=dict(sorted(stats.items())), index_7719=special,
                          cpu_seconds=round(time.process_time() - t0, 1)), indent=1, default=str))


if __name__ == '__main__':
    main()
