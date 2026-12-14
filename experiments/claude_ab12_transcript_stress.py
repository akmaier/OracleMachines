"""AB12: stress verifier v7's transcript_modq kind (X172) for soundness, separately from emitter success.

Soundness claim to test: whenever check_transcript_modq accepts, the CNF has no model. Every acceptance below is checked
independently (brute force over all assignments for small CNFs, V89 CDCL otherwise); the checker's verdicts are never
used as ground truth.
  1 exhaustive domain   every CNF over variables {1, 2} without tautologies (2^8 = 256 clause sets) x every cell
                        configuration over those variables (one-hot cells with distinct-variable literals, bits cells on
                        {1}, {2}, {1, 2} with every ordered pattern list, pairs of disjoint cells, and shared-interface
                        pairs that reuse a variable) x every group list: q = 2 with one and two groups (all coefficients,
                        constants, multipliers), q = 3 and 4 with one group; each group cites all source clauses.
                        Recorded: the size of the domain, the accepted certificates by type, and every accepted one whose
                        CNF is satisfiable (must be none).
  2 malformed cells     hand-made certificates on genuine small instances: repeated literals in a one-hot cell, a one-hot
                        cell on (v, -v), bits patterns with a repeated variable or different variable sets, a cell sharing
                        a variable with another (shared interface), composite moduli 4 / 6 with valid and invalid cells,
                        q = 1, q = 65, booleans / floats / strings as integers, huge and negative multipliers, cell indices
                        out of range or repeated, empty cell / group lists, missing keys: each must be rejected without a
                        crash, or (if accepted) its CNF must be UNSAT
  3 mutation fuzz       genuine certificates of X172's emitters on small AA9 / X144 / X155 / X147 / X161 instances (and
                        composite-q one-hot Tseitin mod 4 / 6 built here); 2,000 random (CNF, certificate) mutations:
                        clause deleted / weakened by a literal / literal flipped, and certificate field edits; every
                        acceptance checked by CDCL
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ab12_transcript_stress
Written by Opus (Claude Opus 5.5) for todo.md task AB12.
"""
from collections import Counter
import copy
import hashlib
from itertools import combinations, permutations, product
import json
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1          # noqa: E402
import verify_certificate_v7 as V7       # noqa: E402

OUT = Path('experiments/results/ab12-transcript-stress')


def cset_of(cnf):
    return set(V1.normalize([list(c) for c in cnf]))


def accepts(cnf, cert):
    try:
        ok, why = V7.check_transcript_modq(cset_of(cnf), cert)
    except (TypeError, ValueError, KeyError, AttributeError, IndexError) as e:
        return False, f'raised {type(e).__name__}'
    return ok, why


def sat_brute(cnf):
    vs = sorted({abs(l) for c in cnf for l in c})
    for bits in product((False, True), repeat=len(vs)):
        A = dict(zip(vs, bits))
        if all(any(A[abs(l)] == (l > 0) for l in c) for c in cnf):
            return True
    return not cnf or False


def sat_cdcl(cnf):
    from collections import Counter as C
    import experiments.claude_v89_fast_cdcl as V89
    if not cnf:
        return True
    if any(len(c) == 0 for c in cnf):
        return False
    return V89.cdcl([tuple(c) for c in cnf], C())[0] == 'SAT'


def cells_over_two(q):
    lits = [1, -1, 2, -2]
    out = []
    if q == 2:
        for a in (1, -1):
            for b in (2, -2):
                out.append(('onehot', [dict(kind='onehot', patterns=[[a], [b]])]))
                out.append(('onehot', [dict(kind='onehot', patterns=[[b], [a]])]))
    assigns = {1: [[-1], [1]], 2: [[-2], [2]], 12: [list(p) for p in product((-1, 1), (-2, 2))]}
    for key, pats in assigns.items():
        if len(pats) >= q:
            for order in permutations(pats, q):
                out.append((f'bits{key}', [dict(kind='bits', patterns=[list(p) for p in order])]))
    if q == 2:
        for o1 in permutations(assigns[1], 2):
            for o2 in permutations(assigns[2], 2):
                out.append(('bits1+bits2', [dict(kind='bits', patterns=list(map(list, o1))), dict(kind='bits', patterns=list(map(list, o2)))]))
        for o1 in permutations(assigns[1], 2):                 # shared interface: two cells on variable 1
            for o2 in permutations(assigns[1], 2):
                out.append(('shared', [dict(kind='bits', patterns=list(map(list, o1))), dict(kind='bits', patterns=list(map(list, o2)))]))
    return out


def groups_for(ncells, q, clauses, k):
    single = []
    for sub in [s for r in range(1, ncells + 1) for s in combinations(range(ncells), r)]:
        for coefs in product(range(q), repeat=len(sub)):
            for c in range(q):
                for m in range(1, q):
                    single.append(dict(cells=list(sub), coefs=list(coefs), const=c, mult=m, clauses=clauses))
    if k == 1:
        return [[g] for g in single]
    return [[g1, g2] for g1 in single for g2 in single]


def part1():
    all_clauses = [c for c in V1.normalize([[1], [-1], [2], [-2], [1, 2], [1, -2], [-1, 2], [-1, -2]])]
    stats, bad = Counter(), []
    t0 = time.process_time()
    for q, k in ((2, 1), (2, 2), (3, 1), (4, 1)):
        cfgs = cells_over_two(q)
        for mask in range(1, 1 << len(all_clauses)):
            cnf = [list(all_clauses[i]) for i in range(len(all_clauses)) if mask >> i & 1]
            unsat = not sat_brute(cnf)
            for ctype, cells in cfgs:
                for groups in groups_for(len(cells), q, cnf, k):
                    cert = dict(q=q, cells=cells, groups=groups)
                    ok, _ = accepts(cnf, cert)
                    stats[(q, k, 'checked')] += 1
                    if ok:
                        stats[(q, k, 'accepted', ctype)] += 1
                        if not unsat:
                            bad.append(dict(q=q, cnf=cnf, cert=cert))
    return dict(cpu=round(time.process_time() - t0, 1), counts={'|'.join(map(str, k)): v for k, v in sorted(stats.items(), key=str)},
                accepted_but_sat=bad[:5], n_accepted_but_sat=len(bad))


def small_instances():
    import experiments.claude_aa9_row_transcript as AA9
    import experiments.claude_x144_mod3_transcript as X144
    import experiments.claude_x147_mod5_transcript as X147
    import experiments.claude_x155_compact_mod3 as X155
    import experiments.claude_x161_compact_mod5 as X161
    import experiments.claude_x172_transcript_kind as K
    out = []
    for fam, gen, emit in (('aa9', lambda sd, k: AA9.instance(6, sd, k), K.emit_aa9), ('x144', lambda sd, k: X144.instance(6, sd, k), K.emit_x144),
                           ('x155', lambda sd, k: X155.instance(6, sd, k), K.emit_x155), ('x147', lambda sd, k: X147.instance(6, 5, sd, k), lambda c: K.emit_x147(c, 5)),
                           ('x161', lambda sd, k: X161.instance(6, sd, k), K.emit_x161)):
        for s in range(4):
            for kind in ('verbatim', 'rowequiv'):
                cnf, truth = gen(f'ab12:{fam}:{s}:{kind}', kind)
                cnf = [tuple(c) for c in cnf]
                e = emit(cnf)
                if e:
                    out.append((fam, cnf, e[0]))
    for q in (4, 6):                                       # composite one-hot Tseitin on K4, built here
        for s in range(3):
            out.append((f'tseitin{q}', *tseitin_onehot(q, random.Random(f'ab12:t{q}:{s}'))))
    return out


def tseitin_onehot(q, rng):
    """One-hot Tseitin mod q on K4 (edges oriented low -> high), total charge nonzero; certificate: every vertex equation
    with multiplier 1 (the edge terms cancel, the constants sum to the nonzero total)."""
    V = range(4)
    E = [(a, b) for a in V for b in V if a < b]
    var = {}
    for e in E:
        var[e] = [len(var) * q + v + 1 for v in range(q)]
    charge = [rng.randrange(q) for _ in V]
    if sum(charge) % q == 0:
        charge[0] = (charge[0] + 1) % q
    cnf = []
    for e in E:
        lits = var[e]
        cnf.append(tuple(lits))
        cnf += [(-a, -b) for a, b in combinations(lits, 2)]
    groups = []
    eidx = {e: i for i, e in enumerate(E)}
    for v in V:
        inc = [(e, 1 if e[0] == v else -1) for e in E if v in e]
        cl = []
        for vals in product(range(q), repeat=len(inc)):
            if sum(sg * x for (e, sg), x in zip(inc, vals)) % q != charge[v]:
                cl.append(tuple(-var[e][x] for (e, sg), x in zip(inc, vals)))
        cnf += cl
        groups.append(dict(cells=[eidx[e] for e, _ in inc], coefs=[sg % q for _, sg in inc], const=charge[v], mult=1, clauses=[list(c) for c in cl]))
    cells = [dict(kind='onehot', patterns=[[l] for l in var[e]]) for e in E]
    return cnf, dict(q=q, cells=cells, groups=groups)


def part2(insts):
    res, bad = [], []
    fam, cnf, cert = next(i for i in insts if i[0] == 'x144')
    _, cnf2, cert2 = next(i for i in insts if i[0] == 'x155')
    _, cnf4, cert4 = next(i for i in insts if i[0] == 'tseitin4')

    def case(name, cnf_, mutate):
        c = copy.deepcopy(cert_of[id(cnf_)])
        try:
            mutate(c)
        except Exception as e:
            res.append(dict(case=name, accepted=None, reason=f'mutation failed {e!r}'))
            return
        ok, why = accepts(cnf_, c)
        r = dict(case=name, accepted=ok, reason=why)
        if ok:
            r['cnf_unsat'] = not sat_cdcl(cnf_)
            if not r['cnf_unsat']:
                bad.append(name)
        res.append(r)
    cert_of = {id(cnf): cert, id(cnf2): cert2, id(cnf4): cert4}
    c0 = lambda c: c['cells'][c['groups'][0]['cells'][0]]
    case('onehot_repeated_literal', cnf, lambda c: c0(c)['patterns'].__setitem__(1, list(c0(c)['patterns'][0])))
    case('onehot_v_and_not_v', cnf, lambda c: c0(c)['patterns'].__setitem__(1, [-c0(c)['patterns'][0][0]]))
    case('onehot_pattern_two_literals', cnf, lambda c: c0(c)['patterns'].__setitem__(0, c0(c)['patterns'][0] + c0(c)['patterns'][1]))
    case('onehot_as_bits', cnf, lambda c: c0(c).__setitem__('kind', 'bits'))
    case('bits_repeated_variable', cnf2, lambda c: c0(c)['patterns'].__setitem__(0, [c0(c)['patterns'][0][0], c0(c)['patterns'][0][0]]))
    case('bits_other_variable_set', cnf2, lambda c: c0(c)['patterns'].__setitem__(0, [c0(c)['patterns'][0][0], 99999]))
    case('bits_duplicate_pattern', cnf2, lambda c: c0(c)['patterns'].__setitem__(1, list(c0(c)['patterns'][0])))
    case('bits_as_onehot', cnf2, lambda c: c0(c).__setitem__('kind', 'onehot'))
    case('shared_interface_cell', cnf, lambda c: c['cells'].append(copy.deepcopy(c0(c))) or c['groups'][0]['cells'].append(len(c['cells']) - 1) or c['groups'][0]['coefs'].append(1))
    case('shared_interface_overlap', cnf2, lambda c: c['cells'][1]['patterns'][0].__setitem__(0, c['cells'][0]['patterns'][0][0]))
    case('composite_q4_valid', cnf4, lambda c: None)
    case('composite_q4_as_q2', cnf4, lambda c: c.__setitem__('q', 2))
    case('composite_q4_mult_2', cnf4, lambda c: [g.__setitem__('mult', 2) for g in c['groups']])
    case('q_1', cnf, lambda c: c.__setitem__('q', 1))
    case('q_65', cnf, lambda c: c.__setitem__('q', 65))
    case('q_bool', cnf, lambda c: c.__setitem__('q', True))
    case('coef_float', cnf, lambda c: c['groups'][0]['coefs'].__setitem__(0, float(c['groups'][0]['coefs'][0])))
    case('coef_string', cnf, lambda c: c['groups'][0]['coefs'].__setitem__(0, str(c['groups'][0]['coefs'][0])))
    case('coef_bool', cnf, lambda c: c['groups'][0]['coefs'].__setitem__(0, True))
    case('literal_bool', cnf, lambda c: c0(c)['patterns'].__setitem__(0, [True]))
    case('literal_zero', cnf, lambda c: c['groups'][0]['clauses'][0].__setitem__(0, 0))
    case('mult_huge', cnf, lambda c: c['groups'][0].__setitem__('mult', c['groups'][0]['mult'] + 3 * 10 ** 30))
    case('mult_negative', cnf, lambda c: c['groups'][0].__setitem__('mult', c['groups'][0]['mult'] - 3))
    case('mult_zero_all', cnf, lambda c: [g.__setitem__('mult', 0) for g in c['groups']])
    case('cell_index_out_of_range', cnf, lambda c: c['groups'][0]['cells'].__setitem__(0, len(c['cells'])))
    case('cell_index_negative', cnf, lambda c: c['groups'][0]['cells'].__setitem__(0, -1))
    case('cell_index_repeated', cnf, lambda c: c['groups'][0]['cells'].__setitem__(1, c['groups'][0]['cells'][0]))
    case('no_cells', cnf, lambda c: c.__setitem__('cells', []))
    case('no_groups', cnf, lambda c: c.__setitem__('groups', []))
    case('missing_patterns', cnf, lambda c: c0(c).pop('patterns'))
    case('missing_clauses', cnf, lambda c: c['groups'][0].pop('clauses'))
    case('clauses_not_list', cnf, lambda c: c['groups'][0].__setitem__('clauses', 7))
    case('empty_clause_cited', cnf, lambda c: c['groups'][0]['clauses'].append([]))
    case('coefs_length_mismatch', cnf, lambda c: c['groups'][0]['coefs'].append(1))
    case('const_shifted_by_q', cnf, lambda c: c['groups'][0].__setitem__('const', c['groups'][0]['const'] + c['q']))
    return res, bad


def part3(insts, n=2000):
    rng = random.Random('ab12:fuzz')
    stats, bad = Counter(), []
    for k in range(n):
        fam, cnf, cert = insts[rng.randrange(len(insts))]
        cnf = [list(c) for c in cnf]
        c = copy.deepcopy(cert)
        how = []
        for _ in range(rng.randrange(1, 3)):
            op = rng.choice(['del_clause', 'weaken', 'flip', 'mult', 'coef', 'const', 'drop_group', 'dup_group', 'swap_cells', 'cell_pattern', 'cite_more'])
            how.append(op)
            if op == 'del_clause':
                cnf.pop(rng.randrange(len(cnf)))
            elif op == 'weaken':
                i = rng.randrange(len(cnf))
                v = rng.randrange(1, max(abs(l) for cl in cnf for l in cl) + 1)
                cnf[i] = cnf[i] + [v if rng.random() < 0.5 else -v]
            elif op == 'flip':
                i = rng.randrange(len(cnf))
                j = rng.randrange(len(cnf[i]))
                cnf[i] = cnf[i][:j] + [-cnf[i][j]] + cnf[i][j + 1:]
            elif op == 'mult':
                g = rng.choice(c['groups'])
                g['mult'] = rng.randrange(-c['q'], 2 * c['q'])
            elif op == 'coef':
                g = rng.choice(c['groups'])
                g['coefs'][rng.randrange(len(g['coefs']))] = rng.randrange(c['q'])
            elif op == 'const':
                g = rng.choice(c['groups'])
                g['const'] = rng.randrange(c['q'])
            elif op == 'drop_group' and len(c['groups']) > 1:
                c['groups'].pop(rng.randrange(len(c['groups'])))
            elif op == 'dup_group':
                c['groups'].append(copy.deepcopy(rng.choice(c['groups'])))
            elif op == 'swap_cells':
                g = rng.choice(c['groups'])
                if len(g['cells']) > 1:
                    i, j = rng.sample(range(len(g['cells'])), 2)
                    g['cells'][i], g['cells'][j] = g['cells'][j], g['cells'][i]
            elif op == 'cell_pattern':
                cell = rng.choice(c['cells'])
                i, j = rng.sample(range(len(cell['patterns'])), 2)
                cell['patterns'][i], cell['patterns'][j] = cell['patterns'][j], cell['patterns'][i]
            elif op == 'cite_more':
                g = rng.choice(c['groups'])
                g['clauses'] = g['clauses'] + [rng.choice(cnf)]
        ok, _ = accepts(cnf, c)
        stats['accepted' if ok else 'rejected'] += 1
        if ok:
            unsat = not sat_cdcl(cnf)
            stats['accepted_unsat' if unsat else 'accepted_SAT'] += 1
            stats['accepted_after:' + '+'.join(sorted(set(how)))] += 1
            if not unsat:
                bad.append(dict(fam=fam, how=how))
    return dict(stats=dict(stats), accepted_but_sat=bad[:5], n_accepted_but_sat=len(bad))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    insts = small_instances()
    gen = dict(instances=Counter(f for f, _, _ in insts), genuine_accepted=sum(accepts(c, cert)[0] for _, c, cert in insts),
               genuine_unsat=sum(not sat_cdcl(c) for _, c, _ in insts))
    print(json.dumps(gen), flush=True)
    p1 = part1()
    print(json.dumps({k: v for k, v in p1.items() if k != 'counts'}), flush=True)
    p2, bad2 = part2(insts)
    for r in p2:
        print(json.dumps(r), flush=True)
    p3 = part3(insts)
    print(json.dumps(p3), flush=True)
    s = dict(verifier_sha256=hashlib.sha256(Path('verifier/verify_certificate_v7.py').read_bytes()).hexdigest(), genuine=gen, exhaustive=p1,
             malformed=dict(cases=len(p2), rejected=sum(r['accepted'] is False for r in p2), accepted=[r['case'] for r in p2 if r['accepted']],
                            accepted_but_sat=bad2, rows=p2),
             fuzz=p3, cpu=round(time.process_time() - t0, 1))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1, default=str))
    print(json.dumps(dict(exhaustive_bad=p1['n_accepted_but_sat'], malformed_accepted=s['malformed']['accepted'], malformed_bad=bad2,
                          fuzz_bad=p3['n_accepted_but_sat'], fuzz=p3['stats']), indent=1))


if __name__ == '__main__':
    main()
