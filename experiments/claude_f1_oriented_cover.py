"""F1: choose the repair cover by ORIENTED admissibility (follow-up to R4).

One private group, A2's pinned premise. Every retained type has a fixed
orientation (+ if its anchor-support literals agree with the anchor, - if they
all disagree). A cover X (vertex cover of the normalized disagreement graph G)
is ORIENTED-ADMISSIBLE for o in {+, -} iff every required table keeps a port
that is either outside the group's classes, or of a type t not in X whose
orientation is o (types outside G are never deleted).

Selection (no SAT call on the choice):
  for o in (+, -):
    * tables already satisfied by an outside port or an eligible type outside G
      impose nothing;
    * a table whose eligible o-types inside G are exactly {t} FORCES t to be kept:
      K = forced keeps; K must be independent in G (else o fails); N(K) is
      deleted;
    * a table with no eligible o-type at all fails o;
    * tables with >= 2 eligible o-types inside G: branch over which one is kept
      (counted; the only exponential part);
    * the rest: minimum vertex cover of G - K - N(K) by Konig (bipartite) or
      brute force (<= 16 vertices), plus N(K);
  pick the smaller cover over both orientations; tie -> '+'.
The chosen cover is then forced through the certified repair path (A1's
forced_complete), the strong/weak kernels are decided by Z3 (check only), and a
strong model is LIFTED through the router's lift() and checked on every source
clause. Comparators: greedy + reverse-delete, every
minimal cover (A4's exhaustive oracle), and the minimum cover set.

Panels: R4 coupled guards (k = 1, 2, 3, swap, both seeds, canonical + 612383)
and A4's five families (both seeds, canonical + 612383).

Run from the repository root: python3 -m experiments.claude_f1_oriented_cover
Written by Opus (Claude Opus 5.5) for todo.md task F1.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
import time

import networkx as nx

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import families as a4_families, minimal_covers
from experiments.claude_selector_conflicts import solve
from experiments.claude_r4_coupled_guards import coupled, greedy
from experiments.measure_cnf_completed_templates import HELD_OUT
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash


def capture(cnf):
    got = []

    def cap(classes, anchor, size, work):
        got.append((dict(classes), tuple(anchor), size))
        return None
    with X.patched():
        R.complete_template = cap
        R.discover(cnf, Counter(), completion=True)
    return max(got, key=lambda c: len(c[0])) if got else None


def structure(cnf):
    """classes, orientation per retained type, graph G, required tables (as port sets)."""
    cap = capture(cnf)
    if cap is None:
        return None
    classes, (apos, aneg), size = cap
    support = apos | aneg
    orient, adj = {}, defaultdict(set)
    norm = {}
    for (pos, neg) in classes:
        if not ((pos | neg) & support):
            return 'premise_fails'
        plus = not (pos & aneg) and not (neg & apos)
        minus = not (pos & apos) and not (neg & aneg)
        if plus:
            o = '+'
        elif minus:
            o = '-'
        else:
            continue                                   # misses both: excluded up front
        orient[(pos, neg)] = o
        norm[(pos, neg)] = (pos, neg) if o == '+' else (neg, pos)
    keys = list(orient)
    for i, u in enumerate(keys):
        for v in keys[i + 1:]:
            (pu, nu), (pv, nv) = norm[u], norm[v]
            if (pu & nv) or (nu & pv):
                adj[u].add(v)
                adj[v].add(u)
    # Required tables: certificate blocks of any discovery (blocks do not depend on the cover).
    with X.patched():
        cert = R.discover(cnf, Counter(), completion=True)
    if cert is None:
        return None
    port_type = {p: t for t, ps in classes.items() for p in ps}
    tables = [set(en) for act, en in cert['blocks'] if act]
    return dict(classes=classes, orient=orient, adj=adj, tables=tables, port_type=port_type)


def min_vertex_cover(nodes, adj, counts):
    g = nx.Graph()
    g.add_nodes_from(nodes)
    g.add_edges_from((u, v) for u in nodes for v in adj[u] if v in nodes)
    g.remove_nodes_from([v for v in list(g) if g.degree(v) == 0])
    if g.number_of_edges() == 0:
        return set()
    if nx.is_bipartite(g):
        cover = set()
        for comp in nx.connected_components(g):
            h = g.subgraph(comp)
            top = nx.bipartite.sets(h)[0]
            m = nx.bipartite.hopcroft_karp_matching(h, top_nodes=top)
            cover |= nx.bipartite.to_vertex_cover(h, m, top_nodes=top)
            counts['konig_components'] += 1
        return cover
    vs = list(g)
    if len(vs) > 16:
        return None
    for k in range(len(vs) + 1):
        for sub in combinations(vs, k):
            counts['brute_cover_tests'] += 1
            s = set(sub)
            if all(u in s or v in s for u, v in g.edges):
                return s
    return None


def choose(st, counts):
    best = None
    G = set(st['adj']) | {v for vs in st['adj'].values() for v in vs}
    for o in ('+', '-'):
        forced, branch, ok = set(), [], True
        for t in st['tables']:
            types = [st['port_type'].get(p) for p in t]
            if any(x is None for x in types):              # outside port: always eligible
                continue
            elig = {x for x in types if st['orient'].get(x) == o}
            if not elig:
                ok = False
                break
            if elig - G:                                   # eligible type outside G is never deleted
                continue
            if len(elig) == 1:
                forced |= elig
            else:
                branch.append(sorted(elig))
        if not ok:
            continue
        for pick in product(*branch) if branch else [()]:
            counts['choices_examined'] += 1
            keep = forced | set(pick)
            if any(v in st['adj'][u] for u in keep for v in keep):
                continue
            deleted = {v for u in keep for v in st['adj'][u]}
            rest = G - keep - deleted
            cover = min_vertex_cover(rest, st['adj'], counts)
            if cover is None:
                counts['selection_gave_up'] += 1
                continue
            X_ = deleted | cover
            if best is None or len(X_) < len(best[1]):
                best = (o, X_)
    return best


def evaluate_and_lift(cnf, classes, cover):
    """Force the cover through the certified repair path; decide kernels; LIFT a strong model to the source."""
    FORCE['ports'] = {p for t in cover for p in classes[t]}
    with X.patched():
        R.complete_template = forced_complete
        cert = R.discover(cnf, Counter(), completion=True)
        if cert is None:
            return dict(certificate=False, decision='declined')
        layer = R.replay(cnf, cert, Counter(), completion=True)
    excluded = set(cert['excluded_ports'])
    admissible = all(any(s not in excluded for s in en) for act, en in cert['blocks'] if act)
    strong_sat, bits = solve([tuple(c) for c in layer.strong])
    weak_sat = oracle(layer.weak)
    out = dict(certificate=True, admissible=admissible, strong_sat=strong_sat, weak_sat=weak_sat,
               decision='SAT' if strong_sat else 'UNSAT' if not weak_sat else 'undecided')
    if strong_sat:
        full = dict(bits)
        full.update(R.lift(layer, bits, Counter()))
        out['lifted_model_holds'] = all(any(full.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    return out


def main():
    rows = []
    panels = []
    for k in (1, 2, 3):
        for swap in (False, True):
            for sname, seed in (('SAT', []), ('UNSAT', CUBE)):
                panels.append(('coupled', f'k{k}_{"swap" if swap else "plain"}', sname, coupled(seed, k, swap)))
    for fam, gen in a4_families().items():
        for sname, seed in (('SAT', []), ('UNSAT', CUBE)):
            panels.append(('a4', fam, sname, gen(seed)))
    for panel, fam, sname, base in panels:
        for shuffle in (None, HELD_OUT):
            source, _ = presentation(base, shuffle)
            cnf = R.physical_normalize(source, Counter())
            truth = oracle(cnf)
            assert truth == (sname == 'SAT')
            counts = Counter()
            t0 = time.process_time()
            st = structure(cnf)
            pick = choose(st, counts) if isinstance(st, dict) else None
            sel_cpu = time.process_time() - t0
            row = dict(panel=panel, family=fam, seed=sname, shuffle=shuffle, sha256=source_hash(cnf),
                       selection_cpu=round(sel_cpu, 3), choices_examined=counts['choices_examined'],
                       gave_up=counts['selection_gave_up'])
            if pick is None:
                row['oriented'] = dict(decision='declined')
            else:
                o, cover = pick
                res = evaluate_and_lift(cnf, st['classes'], tuple(sorted(cover)))
                row['oriented'] = dict(orientation=o, size=len(cover), **res)
            covers = minimal_covers(st['adj']) if isinstance(st, dict) else []
            sizes = [len(c) for c in covers]
            m = min(sizes) if sizes else 0
            row['minimum_size'] = m
            row['minimum_covers'] = sizes.count(m)
            row['greedy'] = greedy(cnf)
            row['wrong'] = row['oriented'].get('decision') == ('UNSAT' if truth else 'SAT')
            rows.append(row)
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        key = f"{r['panel']}|{r['seed']}"
        s[f'{key}|inputs'] += 1
        s[f"{key}|oriented_{r['oriented'].get('decision')}"] += 1
        s[f"{key}|greedy_{r['greedy'].get('decision')}"] += 1
        s[f'{key}|oriented_is_minimum'] += r['oriented'].get('size') == r['minimum_size']
        s['wrong'] += r['wrong']
        s['lifted_model_holds'] += bool(r['oriented'].get('lifted_model_holds'))
        s['max_choices_examined'] = max(s['max_choices_examined'], r['choices_examined'])
        s['max_selection_cpu'] = max(s['max_selection_cpu'], r['selection_cpu'])
    print(json.dumps(dict(summary=dict(sorted(s.items())), rows=rows), indent=1, default=str))


if __name__ == '__main__':
    main()
