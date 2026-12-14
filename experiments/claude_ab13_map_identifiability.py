"""AB13: is AA3's blind row correspondence identifiable from global shuffles, as a map modulo symmetries?

AA3's matcher returns the first complete chain of local row matches. Here every signed variable map from the template to
a presentation whose image of the complete clause multiset equals the presentation (a full isomorphism) is enumerated, and
compared with the evaluator-only ground truth (the planted per-row transpositions composed with the shuffle's renaming,
recomputed from the generator's seed and never given to the enumerator):
  exact                 the isomorphism equal to the planted map
  symmetry-equivalent   the other full isomorphisms (planted map composed with a template automorphism); their number is
                        compared with |Aut(template)|, enumerated the same way on the template itself
  non-extending         local row matches (AA3.local_matches) that occur in no full isomorphism
Inputs (AA3's template and shuffle; variants asym (SAT) / asym_un (UNSAT); r = 4, 8, 12; seeds 0-1):
  untouched             no transposition, shuffled
  uniform               the same pair kind in every row: distinct (a <-> c), xor (a <-> b), twin (c <-> d)
  heterogeneous         per-row pair kinds drawn from {none, distinct, xor, twin} (seed 'ab13:het:<variant>:<r>:<s>')
  identical-bytes       per base, the untouched and the all-twin presentations with their clauses sorted canonically and
                        shuffled with one shared seed (canon_untouched / canon_twin): the twin swap is an automorphism, so
                        their bytes coincide while their planted maps differ
  non-extending is reported both per local row match (in no full isomorphism) and as dead-end partial chains (a chain of
  row matches that no remaining row extends at the next interface clause) and as interface rejections (locally plausible
  row matches tested at a chain position and rejected because the interface clause to them is absent)
Per distinct DIMACS byte string (SHA-256): presentations sharing it, their planted maps, the isomorphism count, and
whether the planted maps differ (an ambiguity witness: the map is not identifiable from the bytes, only its class).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ab13_map_identifiability
Written by Opus (Claude Opus 5.5) for todo.md task AB13.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa3_row_transposition as AA3

OUT = Path('experiments/results/ab13-map-identifiability')
KINDS = ('none', 'distinct', 'xor', 'twin')


def shuffle_with_map(cl, seed):
    """AA3.shuffle with the renaming returned (same RNG sequence, so the bytes are identical to AA3.shuffle's)."""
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
    assert out == AA3.shuffle(cl, seed)
    return out, ren


def per_row_transposition(kinds):
    m = {}
    for j, k in enumerate(kinds):
        if k == 'none':
            continue
        x, y = AA3.PAIRS[k]
        m[AA3.var(x, j)], m[AA3.var(y, j)] = AA3.var(y, j), AA3.var(x, j)
    return m


def planted_map(r, trans, ren):
    """template variable -> signed presentation variable."""
    out = {}
    for j in range(r):
        for role in AA3.ROLES:
            v = AA3.var(role, j)
            out[v] = ren[trans.get(v, v)]
    return out


def dimacs(cnf):
    nv = max(abs(l) for c in cnf for l in c)
    return (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()


def isomorphisms(tmpl, cnf, r, cap=100000):
    """All signed maps template -> cnf sending the clause multiset exactly onto cnf's (rows by AA3.rows_of, local
    matches by AA3.local_matches, chained along the interface from the unit)."""
    cset = {frozenset(c) for c in cnf}
    target = Counter(frozenset(c) for c in cnf)
    rows = AA3.rows_of(cnf)
    cands = {rw: AA3.local_matches(cset, rw) for rw in rows}
    units = {c[0] for c in cnf if len(c) == 1}
    found, used_local = [], set()

    def full(maps):
        mp = {}
        for j, m in enumerate(maps):
            for role in AA3.ROLES:
                mp[AA3.var(role, j)] = m[role]
        if len({abs(v) for v in mp.values()}) != len(mp):
            return None
        img = Counter(frozenset((1 if l > 0 else -1) * mp[abs(l)] for l in c) for c in tmpl)
        return mp if img == target else None

    dead = [0]
    rejected = [0]

    def dfs(maps, used_rows):
        if len(found) >= cap:
            return
        if len(maps) == r:
            mp = full(maps)
            if mp:
                found.append(mp)
                for j, (rw, m) in enumerate(zip(order, maps)):
                    used_local.add((rw, tuple(sorted(m.items()))))
            return
        prev = maps[-1]
        ext = 0
        for rw in rows:
            if rw in used_rows:
                continue
            for m in cands[rw]:
                if frozenset((-prev['a'], m['a'])) not in cset:
                    rejected[0] += 1                        # locally plausible row match, no interface clause to it
                    continue
                if True:
                    ext += 1
                    order.append(rw)
                    dfs(maps + [m], used_rows | {rw})
                    order.pop()
        if not ext:
            dead[0] += 1                                    # a partial chain that no row extends at the interface
    order = []
    for rw in rows:
        for m in cands[rw]:
            if m['a'] in units:
                order.append(rw)
                dfs([m], {rw})
                order.pop()
    n_local = sum(len(v) for v in cands.values())
    return found, dict(rows=len(rows), local_matches=n_local, extending_local=len(used_local), non_extending_local=n_local - len(used_local),
                       dead_end_partial_chains=dead[0], interface_rejections=rejected[0])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, groups = [], defaultdict(list)
    aut = {}
    for variant in ('asym', 'asym_un'):
        for r in (4, 8, 12):
            tmpl = AA3.template(variant, r)
            ident, _ = isomorphisms(tmpl, tmpl, r)
            aut[(variant, r)] = len(ident)
            for s in range(2):
                rng = random.Random(f'ab13:het:{variant}:{r}:{s}')
                conds = [('untouched', ['none'] * r)] + [(f'uniform_{k}', [k] * r) for k in ('distinct', 'xor', 'twin')] + \
                        [('heterogeneous', [rng.choice(KINDS) for _ in range(r)])]
                conds += [('canon_untouched', ['none'] * r), ('canon_twin', ['twin'] * r)]
                for cname, kinds in conds:
                    trans = per_row_transposition(kinds)
                    base = AA3.apply(tmpl, trans)
                    seed = f'ab13:shuffle:{variant}:{r}:{s}:{cname}'
                    if cname.startswith('canon_'):
                        # identical-bytes control: clauses sorted canonically, then one shared shuffle seed; the twin swap is
                        # an automorphism, so both give the same bytes while their planted maps differ
                        base = sorted(tuple(sorted(c)) for c in base)
                        seed = f'ab13:shuffle:{variant}:{r}:{s}:canon'
                    cnf, ren = shuffle_with_map(base, seed)
                    gt = planted_map(r, trans, ren)
                    t0 = time.process_time()
                    isos, st = isomorphisms(tmpl, cnf, r)
                    cpu = time.process_time() - t0
                    raw = dimacs(cnf)
                    h = hashlib.sha256(raw).hexdigest()
                    exact = sum(1 for mp in isos if mp == gt)
                    row = dict(variant=variant, r=r, seed=s, condition=cname, kinds=kinds, sha256=h, isomorphisms=len(isos), aut_template=aut[(variant, r)],
                               exact=exact, symmetry_equivalent=len(isos) - exact, cpu=round(cpu, 3), **st)
                    rows.append(row)
                    groups[h].append(dict(variant=variant, r=r, seed=s, condition=cname, planted=sorted(gt.items())))
                    print(json.dumps({k: v for k, v in row.items() if k != 'kinds'}), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    shared = {h: g for h, g in groups.items() if len(g) > 1}
    amb = [dict(sha256=h, presentations=[{k: v for k, v in x.items() if k != 'planted'} for x in g],
                planted_maps_differ=len({json.dumps(x['planted']) for x in g}) > 1) for h, g in shared.items()]
    witness = next((a for a in amb if a['planted_maps_differ']), None)
    if witness:
        g = shared[witness['sha256']]
        a, b = dict(g[0]['planted']), dict(g[1]['planted'])
        witness['differing_template_variables'] = [dict(var=v, map_a=a[v], map_b=b[v]) for v in sorted(a) if a[v] != b[v]][:8]
    s = dict(presentations=len(rows), distinct_byte_strings=len(groups), shared_byte_strings=len(shared),
             ambiguous_byte_strings=sum(a['planted_maps_differ'] for a in amb),
             isomorphisms_equal_aut=sum(r['isomorphisms'] == r['aut_template'] for r in rows),
             exact_found=sum(r['exact'] == 1 for r in rows), aut_by_size={f'{k[0]}:{k[1]}': v for k, v in aut.items()},
             by_condition={c: dict(n=sum(r['condition'] == c for r in rows), isomorphisms=sorted({r['isomorphisms'] for r in rows if r['condition'] == c}),
                                   exact=sum(r['exact'] for r in rows if r['condition'] == c),
                                   non_extending_local_max=max(r['non_extending_local'] for r in rows if r['condition'] == c),
                                   dead_end_partial_chains=sorted({r['dead_end_partial_chains'] for r in rows if r['condition'] == c}),
                                   interface_rejections_max=max(r['interface_rejections'] for r in rows if r['condition'] == c))
                           for c in sorted({r['condition'] for r in rows})},
             ambiguity_witness=witness)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
