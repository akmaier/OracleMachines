"""V96: mixed certificates -- exactly-one groups as GF(2) equations (new CNF class).

The parity principle (a perfect matching on an odd number of vertices,
encoded by exactly-one constraints per vertex) is unsatisfiable and hard for
resolution; GF(2) finds no XOR in it (no 2^(k-1) parity clauses) and counting
/ Hall find no deficient set (every vertex can be matched in isolation).
Certificate `eo_xor`: a list of exactly-one groups (literal sets); each group
must be present in the source as an at-least-one clause plus all pairwise
exclusions (-a v -b), so it implies XOR(group) = 1; the groups' equations --
variables with multiplicity mod 2, right-hand side 1 xor (#negative literals
mod 2) -- must sum to 0 = 1. Sound: a model satisfies every group's XOR
equation, so it would satisfy their sum. Sign-agnostic (negations move into
the right-hand side). Search: detect all exactly-one groups, solve with V40's
Gaussian elimination, keep the groups used.
Families (truth by construction; SAT controls cross-checked by V89 CDCL):
  K_m      complete graph, m = 5, 7, ..., 21 (UNSAT) and m even (SAT controls)
  rr_m_d   random d-regular graph on m vertices, m odd (UNSAT), d = 4, 6
  renamed  random signed renamings of both
Comparators: V67's dispatch (V89 CDCL inside), V89 CDCL alone.

Run from the repository root: python3 -m experiments.claude_v96_parity_principle
Written by Opus (Claude Opus 5.5) for todo.md task V96.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random

import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89

OUT = Path('experiments/results/claude-v96-parity-principle')


def matching_cnf(m, edges):
    var = {e: i + 1 for i, e in enumerate(edges)}
    raw = []
    for v in range(m):
        inc = [var[e] for e in edges if v in e]
        raw.append(tuple(inc))
        raw += [(-a, -b) for a, b in combinations(inc, 2)]
    return raw


def complete(m):
    return matching_cnf(m, list(combinations(range(m), 2)))


def regular(rng, m, d):
    import networkx as nx
    g = nx.random_regular_graph(d, m, seed=rng.randrange(10 ** 9))
    return matching_cnf(m, sorted(tuple(sorted(e)) for e in g.edges()))


def groups(cnf):
    cs = {frozenset(c) for c in cnf}
    out = []
    for c in cnf:
        if len(c) >= 2 and len({abs(l) for l in c}) == len(c) and \
                all(frozenset((-a, -b)) in cs for a, b in combinations(c, 2)):
            out.append(tuple(c))
    return list(dict.fromkeys(out))


def equation(g):
    return tuple(sorted(abs(l) for l in g)), 1 ^ (sum(l < 0 for l in g) & 1)


def find(cnf):
    gs = groups(cnf)
    if not gs:
        return None
    eqs = [equation(g) for g in gs]
    sel = V40.solve(eqs)
    return None if sel is None else dict(groups=[list(gs[i]) for i in sel])


def check(cnf, cert):
    cs = {frozenset(c) for c in cnf}
    acc, rhs = Counter(), 0
    for g in cert['groups']:
        if frozenset(g) not in cs or len({abs(l) for l in g}) != len(g):
            return False
        if any(frozenset((-a, -b)) not in cs for a, b in combinations(g, 2)):
            return False
        vs, b = equation(g)
        for v in vs:
            acc[v] ^= 1
        rhs ^= b
    return not any(acc.values()) and rhs == 1


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf)
    if cert is None or not check(cnf, cert):
        return None, None
    work['v96_groups'] += len(cert['groups'])
    work['step_v96_eo_xor'] += 1
    return False, None


def instances():
    rng = random.Random(96)
    out = []
    for m in range(5, 23, 2):
        out.append(('complete', m, complete(m), False))
        out.append(('complete_sat', m + 1, complete(m + 1), True))
    for d in (4, 6):
        for m in (21, 41, 81, 161):
            out.append((f'regular_d{d}', m, regular(rng, m, d), False))
    base = list(out)
    for fam, m, raw, t in base:
        out.append((fam + '_renamed', m, V88.rename([tuple(c) for c in raw], f'96:{fam}:{m}'), t))
    return out


def main():
    import experiments.claude_v67_ordered_certified as V67
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, m, raw, truth in instances():
            row = dict(family=fam, m=m, clauses=len(raw), truth=truth)
            for tag, r in (('v96', route), ('v67', V67.route), ('cdcl', V89.route)):
                t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                if tag == 'v67':
                    row['v67_step'] = next((k[5:] for k in t['work'] if k.startswith('step_')), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
        import experiments.claude_v38_cdcl_vs_union as V38
        ctl = []
        for grp, panel, name, raw, truth, *_ in V38.items():
            t = V89.safe_trial([tuple(c) for c in raw], truth, route)
            ctl.append(dict(panel=panel, truth=truth, decided=t['answer'] is not None, cpu=round(t['cpu_seconds'], 3)))
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam]
        s[fam] = dict(n=len(g), **{t: sum(r[t] for r in g) for t in ('v96', 'v67', 'cdcl')},
                      v96_max_cpu=max(r['v96_cpu'] for r in g))
    s['sat_certified'] = sum(r['v96'] for r in rows if r['truth'])
    s['controls'] = dict(n=len(ctl), decided=sum(x['decided'] for x in ctl),
                         decided_sat=sum(x['decided'] and x['truth'] for x in ctl),
                         panels=dict(Counter(x['panel'] for x in ctl if x['decided'])),
                         max_cpu=max(x['cpu'] for x in ctl))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
