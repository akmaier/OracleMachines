"""AA9: an algebraic certificate beyond equations that look identical (row-operation transcripts over GF(2)).

W4 / W7 check Tseitin mod-q contradictions whose vertex equations appear verbatim in the source. Here (q = 2, the parity
analogue; mod 3 / 5 would need a one-hot encoding of the variables and is not covered):
  base         Tseitin parity on a random 3-regular graph with n vertices (edges = variables, per vertex XOR of incident
               edges = charge), total charge odd (UNSAT; connected graphs only); truth of every generated system is
               computed by GF(2) elimination on the generator's own equations (row operations change the sum of the
               right-hand sides, so the charge parity is not used)
  row-equivalent sparse basis   a random matching of adjacent vertex pairs (v, u); v's equation is replaced by v xor u
               (support = symmetric difference of incident edges, size <= 4 on 3-regular graphs), u's is kept: an
               invertible row operation, so the system is equivalent but no clause group of v appears in the source
  changed RHS  one equation's right-hand side flipped (truth flips)
  CNF          each equation encoded by all 2^(k-1) clauses excluding its violating assignments; variables renamed and
               clauses shuffled (seed 'aa9:n:s:kind')
Recovery with the map withheld: clauses grouped by variable set; a group of 2^(k-1) clauses whose excluded assignments
are exactly one parity class is an XOR equation; GF(2) elimination over the recovered equations either finds a set of
equations summing to 0 = 1 (the transcript: cited clause-group indices, coefficient 1 each) or reports consistency.
Checker (standalone, new): for every cited equation it re-derives the parity constraint from the cited clauses by
enumerating the 2^k assignments of their variables (each clause must be a source clause; the group must exclude exactly
the assignments of one parity class), then sums the cited equations: the variable part must vanish and the constant be 1.
Controls on every UNSAT transcript: one cited equation dropped, one uncited equation added, one cited group replaced by a
group that is not a parity constraint: each must be rejected.
Costs: recovery (grouping + elimination) vs transcript check vs a direct CDCL decision (V89, 10 s cap), n = 20 .. 400.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa9_row_transcript
Written by Opus (Claude Opus 5.5) for todo.md task AA9.
"""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import random
import time

OUT = Path('experiments/results/aa9-row-transcript')


def regular3(n, rng):
    import networkx as nx
    while True:
        G = nx.random_regular_graph(3, n, seed=rng.randrange(10 ** 9))
        if nx.is_connected(G):
            return G


def instance(n, seed, kind):
    rng = random.Random(seed)
    G = regular3(n, rng)
    edges = sorted(tuple(sorted(e)) for e in G.edges())
    var = {e: i + 1 for i, e in enumerate(edges)}
    charge = {v: rng.randrange(2) for v in G.nodes()}
    if sum(charge.values()) % 2 == 0:                       # make the base UNSAT (odd total charge)
        charge[0] ^= 1
    eqs = {v: (frozenset(var[tuple(sorted((v, w)))] for w in G.neighbors(v)), charge[v]) for v in G.nodes()}
    if kind != 'verbatim':
        unmatched = set(G.nodes())
        for v in rng.sample(sorted(G.nodes()), len(G)):
            if v not in unmatched:
                continue
            nbrs = [w for w in G.neighbors(v) if w in unmatched and w != v]
            if not nbrs:
                continue
            u = rng.choice(nbrs)
            unmatched -= {v, u}
            sv, cv = eqs[v]
            su, cu = eqs[u]
            eqs[v] = (sv ^ su, cv ^ cu)
    if kind == 'flipped':
        v0 = min(eqs)
        s, c = eqs[v0]
        eqs[v0] = (s, c ^ 1)
    cnf = []
    for s, c in eqs.values():
        vs = sorted(s)
        for bits in product((0, 1), repeat=len(vs)):
            if sum(bits) % 2 != c:                          # violating assignment: exclude it
                cnf.append(tuple(-x if b else x for x, b in zip(vs, bits)))
    nv = len(edges)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sign = {x: rng.choice((1, -1)) for x in range(1, nv + 1)}
    cnf = [tuple(sign[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(cnf)
    truth = consistent(list(eqs.values()))                  # GF(2) solvability of the generated system itself
    return cnf, truth


def consistent(system):
    pivots = {}
    for s, c in system:
        s, c = set(s), c
        while s:
            p = min(s)
            if p not in pivots:
                pivots[p] = (s, c)
                break
            ps, pc = pivots[p]
            s ^= ps
            c ^= pc
        else:
            if c == 1:
                return False
    return True


def parity_of_group(clauses):
    """(variables, rhs) if the clause group excludes exactly one parity class of its variables' assignments, else None."""
    vs = sorted({abs(l) for c in clauses for l in c})
    if any(len({abs(l) for l in c}) != len(vs) for c in clauses):
        return None
    excluded = set()
    for c in clauses:
        excluded.add(tuple(0 if next(l for l in c if abs(l) == x) > 0 else 1 for x in vs))   # the one assignment c excludes
    if len(excluded) != len(clauses) or len(excluded) != 2 ** (len(vs) - 1):
        return None
    par = {sum(b) % 2 for b in excluded}
    if len(par) != 1:
        return None
    return frozenset(vs), 1 - par.pop()                      # satisfying assignments have the other parity


def recover(cnf):
    groups = defaultdict(list)
    for i, c in enumerate(cnf):
        groups[frozenset(abs(l) for l in c)].append(i)
    eqs = []
    for key, idx in groups.items():
        p = parity_of_group([cnf[i] for i in idx])
        if p:
            eqs.append((p[0], p[1], idx))
    # GF(2) elimination tracking which equations combine
    rows = [(set(s), c, {k}) for k, (s, c, _) in enumerate(eqs)]
    pivots = {}
    for s, c, comb in rows:
        s, c, comb = set(s), c, set(comb)
        while s:
            p = min(s)
            if p not in pivots:
                pivots[p] = (s, c, comb)
                break
            ps, pc, pcomb = pivots[p]
            s ^= ps
            c ^= pc
            comb ^= pcomb
        else:
            if c == 1:
                return eqs, sorted(comb)
    return eqs, None


def check(cnf, transcript):
    cset = {frozenset(c) for c in cnf}
    total, const = set(), 0
    for group in transcript:
        if any(frozenset(c) not in cset for c in group):
            return False, 'cited clause not in source'
        p = parity_of_group([tuple(c) for c in group])
        if p is None:
            return False, 'cited group is not a parity constraint'
        total ^= set(p[0])
        const ^= p[1]
    if total or const != 1:
        return False, 'sum is not 0 = 1'
    return True, None


def main():
    from collections import Counter as C
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (20, 50, 100, 200, 400):
        for s in range(3):
            for kind in ('verbatim', 'rowequiv', 'flipped'):
                cnf, truth = instance(n, f'aa9:{n}:{s}', kind)
                t0 = time.process_time()
                eqs, comb = recover(cnf)
                rec = time.process_time() - t0
                r = dict(n=n, seed=s, kind=kind, truth=truth, clauses=len(cnf), equations=len(eqs), recover_cpu=round(rec, 4),
                         recovered_unsat=comb is not None, cited=len(comb) if comb else 0)
                if comb:
                    transcript = [[cnf[i] for i in eqs[k][2]] for k in comb]
                    t1 = time.process_time()
                    ok, why = check(cnf, transcript)
                    r.update(check_ok=ok, check_reason=why, check_cpu=round(time.process_time() - t1, 4),
                             transcript_clauses=sum(len(g) for g in transcript))
                    ctrl = {}
                    ctrl['drop_one'] = check(cnf, transcript[1:])[0]
                    unused = [k for k in range(len(eqs)) if k not in comb]
                    ctrl['add_one'] = check(cnf, transcript + [[cnf[i] for i in eqs[unused[0]][2]]])[0] if unused else None
                    bad = transcript[:-1] + [transcript[-1][:-1]]
                    ctrl['not_parity'] = check(cnf, bad)[0]
                    r['controls_accepted'] = ctrl
                t2 = time.process_time()
                try:
                    res_ = V93.run_slice(lambda: V89.cdcl([tuple(c) for c in cnf], C()), 10)
                    st = res_[0] if res_ else 'timeout'
                except (V93.Slice, TimeoutError):
                    st = 'timeout'
                r.update(cdcl=st if st else 'timeout', cdcl_cpu=round(time.process_time() - t2, 3), answer_correct=(comb is None) == truth)
                rows.append(r)
                print(json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
