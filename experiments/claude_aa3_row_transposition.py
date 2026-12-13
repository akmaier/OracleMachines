"""AA3: can a blind matcher recover exactly two exchanged variable IDs per row under the old clock?

X4 exchanged whole register families; here every row has exactly one transposition of two variable IDs.
Template (Y9 interfaces, rows widened by one distinct-role variable). Row j has role variables a_j, b_j, c_j and the
row clauses (a v b), (-a v -b), (-a v c): a, b are a locally symmetric pair (the xor gadget), c has a distinct role
(implied by a). Rows are joined as in Y9:
  asym      (a_0), (-a_j v a_(j+1))                          SAT; model a = 1, b = 0, c = 1 in every row
  asym_un   asym plus (-a_(r-1))                              UNSAT; refutation: units a_1 .. a_(r-1), then empty
Conditions on the same bases (seed 'aa3:variant:pair:r:s'):
  untouched     the template's own variable IDs (rows widened to a, b, c, d with (-a v d): c and d are twins, so
                swapping them is an automorphism)
  transposed    exactly one transposition of two variable IDs per row: pair 'distinct' swaps the IDs of a_j and c_j
                (distinct roles), 'xor' those of a_j and b_j (locally symmetric pair whose symmetry c, d break), 'twin'
                those of c_j and d_j (a genuine automorphism of the formula); the map's support is checked to be exactly those two IDs per
                row (2 r IDs) before anything else is applied
  shuffled      the same transposition, then a random relabelling of all variables, random signs and a clause shuffle
The blind matcher (no map): rows are recognised from the clauses (a variable pair carrying two complementary binary
clauses, plus the one variable that occurs only in a binary clause with that pair); each row's local matches are the
signed maps of the template row (a, b, c) onto it that send the three row clauses onto the row's clauses; rows are
ordered along the interface path from an end row (both ends tried); row j's match is then the first local match whose
interface clause with the fixed row j - 1 occurs in the presentation. Recorded: local matches per row, decisions, the
first locally plausible match that failed at a shared interface (row, match), and the accepted map. The template
witness (model, or the unit-chain RUP refutation) is transported through the accepted map and checked against every
clause of the presentation (verify_certificate.check_rup for UNSAT). Each run is stopped at 10 s CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa3_row_transposition
Written by Opus (Claude Opus 5.5) for todo.md task AA3.
"""
from collections import defaultdict
from itertools import permutations, product
import json
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/aa3-row-transposition')
RS = (4, 8, 12, 16, 20, 24)
ROW = [('a', 'b'), ('-a', '-b'), ('-a', 'c'), ('-a', 'd')]
ROLES = 'abcd'
PAIRS = {'distinct': ('a', 'c'), 'xor': ('a', 'b'), 'twin': ('c', 'd')}


def var(role, j):
    return 4 * j + {'a': 1, 'b': 2, 'c': 3, 'd': 4}[role]


def lit(t, j):
    return -var(t[1:], j) if t.startswith('-') else var(t, j)


def template(variant, r):
    cl = [tuple(lit(t, j) for t in c) for j in range(r) for c in ROW]
    cl.append((var('a', 0),))
    cl += [(-var('a', j), var('a', j + 1)) for j in range(r - 1)]
    if variant == 'asym_un':
        cl.append((-var('a', r - 1),))
    return cl


def transposition(r, pair):
    x, y = PAIRS[pair]
    m = {}
    for j in range(r):
        m[var(x, j)], m[var(y, j)] = var(y, j), var(x, j)
    return m


def apply(cl, m):
    return [tuple((1 if l > 0 else -1) * m.get(abs(l), abs(l)) for l in c) for c in cl]


def shuffle(cl, seed):
    rng = random.Random(seed)
    vs = sorted({abs(l) for c in cl for l in c})
    new = list(range(1, len(vs) + 1))
    rng.shuffle(new)
    ren = {v: new[i] * (1 if rng.random() < 0.5 else -1) for i, v in enumerate(vs)}
    out = [tuple((1 if l > 0 else -1) * ren[abs(l)] for l in c) for c in cl]
    for i in range(len(out)):
        c = list(out[i])
        rng.shuffle(c)
        out[i] = tuple(c)
    rng.shuffle(out)
    return out


def rows_of(cnf):
    """Blind row recognition: xor pairs plus their single private neighbour."""
    bins = [c for c in cnf if len(c) == 2]
    bset = {frozenset(c) for c in bins}
    occ = defaultdict(list)
    for c in cnf:
        for l in c:
            occ[abs(l)].append(c)
    pairs = set()
    for c in bins:
        x, y = c
        if frozenset((-x, -y)) in bset:
            pairs.add(tuple(sorted((abs(x), abs(y)))))
    rows = []
    for x, y in sorted(pairs):
        priv = sorted({v for c in bins if (abs(c[0]) in (x, y)) != (abs(c[1]) in (x, y))
                       for v in (abs(c[0]), abs(c[1])) if v not in (x, y) and len(occ[v]) == 1})
        if len(priv) == 2:
            rows.append((x, y, priv[0], priv[1]))
    return rows


def local_matches(cset, row):
    """Signed maps of template roles (a, b, c) onto the row's variables sending the 3 row clauses onto clauses."""
    out = []
    for perm in permutations(row):
        for signs in product((1, -1), repeat=4):
            m = {r_: s * v for r_, v, s in zip(ROLES, perm, signs)}
            img = lambda t: -m[t[1:]] if t.startswith('-') else m[t]
            if all(frozenset(img(t) for t in c) in cset for c in ROW):
                out.append(m)
    return out


def match(cnf, deadline):
    cset = {frozenset(c) for c in cnf}
    rows = rows_of(cnf)
    st = dict(rows=len(rows), local_matches=sorted({len(local_matches(cset, rw)) for rw in rows}), decisions=0, first_interface_failure=None)
    cands = {rw: local_matches(cset, rw) for rw in rows}
    units = [c[0] for c in cnf if len(c) == 1]
    for start in rows:
        for m0 in cands[start]:
            if time.process_time() > deadline:
                return None, dict(st, stopped='clock')
            if m0['a'] not in units:                       # the template's unit (a_0) must be present
                continue
            order, maps, used = [start], [m0], {start}
            ok = True
            while len(order) < len(rows):
                prev = maps[-1]
                found = False
                for rw in rows:
                    if rw in used:
                        continue
                    for m in cands[rw]:
                        st['decisions'] += 1
                        if frozenset((-prev['a'], m['a'])) in cset:
                            order.append(rw)
                            maps.append(m)
                            used.add(rw)
                            found = True
                            break
                        if st['first_interface_failure'] is None:   # locally plausible (a local match) but no interface clause
                            st['first_interface_failure'] = dict(after_row=len(order) - 1, row=list(rw), match={k: v for k, v in m.items()})
                    if found:
                        break
                if not found:
                    ok = False
                    break
            if ok:
                return maps, st
    return None, dict(st, stopped='no extension')


def transport(maps, variant, cnf):
    r = len(maps)
    if variant == 'asym':
        asg = {}
        for m in maps:
            for role, val in (('a', True), ('b', False), ('c', True), ('d', True)):
                l = m[role]
                asg[abs(l)] = val if l > 0 else not val
        return all(any(asg.get(abs(l)) == (l > 0) for l in c) for c in cnf), 'model'
    lines = [[maps[j]['a']] for j in range(1, r)] + [[]]
    ok, why = VC.check_rup(VC.normalize([list(c) for c in cnf]), lines)
    return ok, 'rup'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows_out = []
    with (OUT / 'run.jsonl').open('w') as f:
        for variant in ('asym', 'asym_un'):
            for pair in PAIRS:
                for r in RS:
                    for s in range(3):
                        base = template(variant, r)
                        tm = transposition(r, pair)
                        moved = {v for v, w in tm.items() if v != w}
                        support_ok = len(moved) == 2 * r and all(len({var(PAIRS[pair][0], j), var(PAIRS[pair][1], j)} & moved) == 2 for j in range(r))
                        conds = {'untouched': base, 'transposed': apply(base, tm), 'shuffled': shuffle(apply(base, tm), f'aa3:{variant}:{pair}:{r}:{s}')}
                        for cond, cnf in conds.items():
                            if cond == 'untouched' and (pair, s) != ('distinct', 0):
                                continue                              # one untouched run per (variant, r)
                            t0 = time.process_time()
                            maps, st = match(cnf, t0 + 10)
                            row = dict(variant=variant, pair=pair, r=r, seed=s, condition=cond, map_support_checked=support_ok,
                                       cpu=round(time.process_time() - t0, 4), **{k: v for k, v in st.items() if k != 'first_interface_failure'},
                                       first_interface_failure=st.get('first_interface_failure'))
                            if maps is None:
                                row.update(result='no map')
                            else:
                                ok, kind = transport(maps, variant, cnf)
                                row.update(result='verified' if ok else 'rejected', witness=kind)
                                if cond == 'transposed':          # the accepted map against the hidden transposition, role by role
                                    t = lambda role, j: tm.get(var(role, j), var(role, j))
                                    row['recovered_transposition'] = all(maps[j][role] == t(role, j) for j in range(r) for role in ROLES)
                                    row['recovered_up_to_automorphism'] = all(maps[j]['a'] == t('a', j) and maps[j]['b'] == t('b', j)
                                                                             and {maps[j]['c'], maps[j]['d']} == {t('c', j), t('d', j)} for j in range(r))
                            rows_out.append(row)
                            f.write(json.dumps(row) + '\n')
    s = {}
    for variant in ('asym', 'asym_un'):
        for pair in PAIRS:
            for cond in ('untouched', 'transposed', 'shuffled'):
                g = [x for x in rows_out if (x['variant'], x['condition']) == (variant, cond) and (cond == 'untouched' or x['pair'] == pair)]
                if not g:
                    continue
                s[f'{variant}_{pair if cond != "untouched" else "-"}_{cond}'] = dict(
                    n=len(g), verified=sum(x['result'] == 'verified' for x in g), support_checked=all(x['map_support_checked'] for x in g),
                    local_matches=sorted({m for x in g for m in x['local_matches']}), max_decisions=max(x['decisions'] for x in g),
                    max_cpu=max(x['cpu'] for x in g), interface_failures_seen=sum(x['first_interface_failure'] is not None for x in g),
                    recovered=sum(x.get('recovered_transposition') is True for x in g) if cond == 'transposed' else None,
                    recovered_up_to_automorphism=sum(x.get('recovered_up_to_automorphism') is True for x in g) if cond == 'transposed' else None)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
