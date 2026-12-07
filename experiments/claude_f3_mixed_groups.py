"""F3: propagation-first on C3's MIXED groups (follow-up to R6).

R6 compiled complementary sides to literals on e_g = p_g xor q_g but declined a
group whose parity AND individual bits are constrained (2,389 inputs). Here:
  * every required table becomes 2-CNF over {p_g, q_g, e_g} exactly as in C3/R6
    (complementary side -> e literal; one value -> two bit literals; two values
    sharing a bit -> that literal; single-group tables -> C3's bit clauses, or a
    unit on e for a parity-only group);
  * each mixed group adds the 3-variable constraint e_g = p_g xor q_g;
  * FORCED literals of the current 2-CNF (l forced iff -l reaches l in the
    implication graph; sound: every model satisfies them) resolve an XOR as soon
    as one of p_g, q_g, e_g is forced: the XOR becomes a binary equivalence of
    the other two (exact under the forced value); add it and repeat to a fixpoint;
  * if the 2-CNF is UNSAT at any point -> UNSAT (implication contradiction,
    re-derived edges; each added equivalence is justified by a forced literal
    and recorded); if every mixed XOR is resolved -> 2-SAT model, every XOR
    checked, lift checked on the source; else decline `unresolved_xor`.
SAT-only arm (greedy=True): when no XOR can be resolved, fix p_g of the first
unresolved group to its value in the current 2-SAT model and continue; a model
is still checked on every source clause, and a later contradiction is a decline
(never an UNSAT claim). This is a polynomial decision heuristic, not exact.
Panel: the 2,823 C3 complementary-side inputs (R6's generator), canonical and
signed 909. Comparator: R6's parity_route. Z3 validates only.

Run from the repository root: python3 -m experiments.claude_f3_mixed_groups
Written by Opus (Claude Opus 5.5) for todo.md task F3.
"""
from collections import Counter, defaultdict
import json
import time

from experiments.claude_c1_direct_lift import two_bit_source
from experiments.claude_c3_joint_orientation import check_contradiction, table_clauses
from experiments.claude_c3_joint_orientation import two_sat as bits_two_sat
from experiments.claude_r2_safe_entry import Decline, c3_route, charged, lift, recognize
from experiments.claude_r6_parity_bits import E_BASE, complementary, panel, parity_literal, parity_route
from experiments.claude_selector_conflicts import normalize, solve
from experiments.measure_cnf_binary_block_join import presentation

SIGNED = 909


def forced(clauses, variables, meter):
    """Literals l with -l ->* l in the implication graph."""
    adj = defaultdict(list)
    for c in clauses:
        if len(c) == 1:
            adj[-c[0]].append(c[0])
        else:
            a, b = c
            adj[-a].append(b)
            adj[-b].append(a)
    out = set()
    for v in variables:
        for l in (v, -v):
            seen, stack = {-l}, [-l]
            while stack:
                u = stack.pop()
                meter['implication_visits'] += 1
                for w in adj[u]:
                    if w not in seen:
                        seen.add(w)
                        stack.append(w)
            if l in seen:
                out.add(l)
    return out


def mixed_route(cnf, meter, greedy=False):
    try:
        info, rows = recognize(cnf, meter)
    except Decline as d:
        return 'declined', str(d), None
    group_of = {s: gi for gi, g in enumerate(info) for s in g['ports']}
    kinds, tables = defaultdict(set), []
    for required, table in rows:
        if not required:
            continue
        meter['constraint_literals'] += 3
        by = defaultdict(set)
        for s in table:
            by[group_of[s]].add(info[group_of[s]]['ports'][s])
        if len(by) > 2:
            return 'declined', 'three_group_table', None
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
                cl, _ = table_clauses(table, info, group_of)
                clauses += cl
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
    pending = set(mixed)
    justification = []
    while True:
        meter['two_sat_literals'] += sum(len(c) for c in clauses)
        model, cert, _ = bits_two_sat(clauses, variables)
        if model is None:
            if meter['greedy_decisions']:
                return 'declined', 'greedy_dead_end', None    # no UNSAT claim after a decision
            check_contradiction(cert, clauses)
            return 'UNSAT', 'implication_contradiction', dict(cert, equivalences=justification)
        if not pending:
            break
        f = forced(clauses, variables, meter)
        progress = False
        for g in sorted(pending):
            p, q = info[g]['bits']
            e = E_BASE + g
            for x, (y, z) in ((p, (q, e)), (q, (p, e)), (e, (p, q))):
                val = True if x in f else False if -x in f else None
                if val is None:
                    continue
                # e = p xor q  <=>  z = y xor x  ; with x fixed: z == y (x false) or z == -y (x true)
                yy = -y if val else y
                clauses += [(-yy, z), (yy, -z)]
                justification.append(dict(group=g, forced=x if val else -x, equivalence=[yy, z]))
                meter['xor_resolved'] += 1
                pending.discard(g)
                progress = True
                break
        if not progress:
            if not greedy:
                return 'declined', 'unresolved_xor', None
            # SAT-only decision: fix p_g of the first unresolved group to its value in the current
            # 2-SAT model (never forced false, so the 2-CNF stays satisfiable at this step).
            g = min(pending)
            p = info[g]['bits'][0]
            lit = p if model[p] else -p
            clauses.append((lit,))
            meter['greedy_decisions'] += 1
            continue
    x = {v: b for v, b in model.items() if v < E_BASE}
    for g in mixed:
        p, q = info[g]['bits']
        assert model[E_BASE + g] == (x[p] != x[q])
    for g in parity_only:
        p, q = info[g]['bits']
        x[p], x[q] = False, model[E_BASE + g]
    for gi in info:
        for b in gi['bits']:
            x.setdefault(b, False)
    meter['lift_assignments'] += len(x)
    return lift(cnf, rows, x, lambda s: all(x[abs(l)] == (l > 0) for l in info[group_of[s]]['ports'][s]), meter)


def main():
    t0 = time.process_time()
    stats, costs = Counter(), Counter()
    for tables in panel():
        cnf = normalize(two_bit_source(tables))
        if c3_route(cnf, Counter())[1] != 'complementary_side':
            continue
        for shuffle in (None, SIGNED):
            src = cnf if shuffle is None else normalize(presentation(two_bit_source(tables), shuffle)[0])
            z = solve(src)[0]
            r6 = parity_route(src, Counter())[0]
            gv, greason, gcert = mixed_route(src, Counter(), greedy=True)
            if gv == 'SAT':
                assert z and all(any(gcert[abs(l)] == (l > 0) for l in c) for c in src)
            assert gv != 'UNSAT' or not z
            meter = Counter()
            verdict, reason, cert = mixed_route(src, meter)
            if verdict == 'SAT':
                assert z and all(any(cert[abs(l)] == (l > 0) for l in c) for c in src)
            elif verdict == 'UNSAT':
                assert not z
            key = 'canonical' if shuffle is None else 'signed'
            stats[f'{key}|inputs'] += 1
            stats[f'{key}|{verdict}:{reason}'] += 1
            stats[f'{key}|r6_decided'] += r6 != 'declined'
            stats[f'{key}|new_beyond_r6_{"sat" if z else "unsat"}'] += verdict != 'declined' and r6 == 'declined'
            stats[f'{key}|greedy_arm_{gv}:{greason}'] += 1
            stats[f'{key}|lost_vs_r6'] += verdict == 'declined' and r6 != 'declined'
            stats[f'{key}|remainder_{"sat" if z else "unsat"}'] += verdict == 'declined'
            costs[f'{key}|charged'] += charged(meter) + meter['implication_visits']
            costs[f'{key}|max_charged'] = max(costs[f'{key}|max_charged'], charged(meter) + meter['implication_visits'])
            costs[f'{key}|xor_resolved'] += meter['xor_resolved']
    print(json.dumps(dict(stats=dict(sorted(stats.items())), costs=dict(sorted(costs.items())),
                          cpu_seconds=round(time.process_time() - t0, 1)), indent=1))


if __name__ == '__main__':
    main()
