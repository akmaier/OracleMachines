"""AS2: a Latin-square route from blinded clauses, run on Futoshiki n = 9, 10 (AR4's generator and seeds 'ar4:<n>:<k>',
SAT members; blinding seed 'as2:<n>:<k>').
Decoding (literal space only):
  1. exactly-one groups: the 3k^2 clauses of width k (k >= 3) whose literals are pairwise at-most-one; every group
     literal lies in exactly three groups.
  2. nogoods: all binary clauses (-a v -b) over group literals (the groups' at-most-one and the inequality clues).
Search (exactly-one search over all 3k^2 groups -- cells, row-values and column-values are treated alike, so no family
needs to be told apart): choosing a literal makes it true, the other literals of its three groups and its nogood
partners false; a group left with one candidate forces it; an empty group fails; branching on the open group with
fewest candidates (as AR4's smallest-domain rule); at every node, arc consistency to a fixpoint: a literal is false when
some open group not containing it has all its remaining candidates among the literal's nogood partners (this is what
carries AR4's inequality-bound reasoning over to clauses; without it n = 8-10 timed out). AT8: the full pass runs
once at the root; after a branch only the groups whose candidates shrank are re-examined (queue), each against the
literals with a nogood partner in it (re-examination is triggered from the groups touched by the branch, so the
propagation reached can differ from the full pass in which literals it settles first and node counts can differ;
propagation stays sound and branching exhaustive, so verdicts are exact either way). AT8's run of this version is in
experiments/results/at8-latin-incremental/run.json; AS2's results were produced by the full pass.
(A first version 3-coloured the groups into families from one triangle; that propagation never left the first
triangle -- no literal has two coloured groups -- and declined everything; replaced before this result.)
Model: true literals true, every other group literal false; checked on every clause; anything else declines.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_as2_latin_route
Written by Opus (Claude Opus 5.5) for todo.md task AS2.
"""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/as2-latin-route')
PROBE = False                                    # S19-05: root probing, off by default (AS2 / AT8 unchanged)


def decode(cnf):
    w = Counter(len(c) for c in cnf)
    cand = [k for k, v in w.items() if k >= 3 and v == 3 * k * k]
    if not cand:
        return None, 'no 3k^2 groups of width k'
    k = max(cand)
    groups = [c for c in cnf if len(c) == k]
    owner = defaultdict(list)
    for gi, g in enumerate(groups):
        for l in g:
            owner[l].append(gi)
    if len(owner) != k ** 3 or any(len(v) != 3 for v in owner.values()):
        return None, 'group literals'
    return (k, groups, owner), None


def solve(cnf, dec):
    k, groups, owner = dec
    nog = defaultdict(set)
    for c in cnf:
        if len(c) == 2 and -c[0] in owner and -c[1] in owner:
            nog[-c[0]].add(-c[1])
            nog[-c[1]].add(-c[0])
    stats = dict(nodes=0)

    def assign(T, F, l):
        """l true: its groups' other literals and its nogood partners false; forced literals follow (a group with one
        candidate left); returns False on an empty group or a nogood between true literals."""
        todo = [l]
        while todo:
            x = todo.pop()
            if x in T:
                continue
            if x in F:
                return False
            T.add(x)
            for gi in owner[x]:
                for y in groups[gi]:
                    if y != x:
                        if y in T:
                            return False
                        F.add(y)
            for y in nog[x]:
                if y in T:
                    return False
                F.add(y)
            for y in [y for gi in owner[x] for y in groups[gi]] + list(nog[x]):
                for gj in owner[y]:
                    if any(z in T for z in groups[gj]):
                        continue
                    left = [z for z in groups[gj] if z not in F]
                    if not left:
                        return False
                    if len(left) == 1:
                        todo.append(left[0])
        return True

    adj = {gi: set().union(*(nog[z] for z in g)) for gi, g in enumerate(groups)}

    def ac(T, F, dirty=None):
        """arc consistency: a literal is false when some open group (not containing it) has all its remaining candidates
        among the literal's nogood partners; forced literals are assigned; to a fixpoint. Incremental (AT8): only groups
        whose candidates shrank are re-examined, and for such a group only the literals with a nogood partner in it."""
        queue = list(range(len(groups))) if dirty is None else list(dirty)
        seen = set(queue)
        while queue:
            gj = queue.pop()
            seen.discard(gj)
            if any(z in T for z in groups[gj]):
                continue
            left = [z for z in groups[gj] if z not in F]
            if not left:
                return False
            for y in adj[gj]:
                if y in T or y in F or y in groups[gj]:
                    continue
                if all(z in nog[y] for z in left):
                    if y in T:
                        return False
                    F.add(y)
                    for gi in owner[y]:
                        if any(z in T for z in groups[gi]):
                            continue
                        rest = [z for z in groups[gi] if z not in F]
                        if not rest:
                            return False
                        if len(rest) == 1:
                            before = set(F)
                            if not assign(T, F, rest[0]):
                                return False
                            for x in F - before:
                                for gk in owner[x]:
                                    if gk not in seen:
                                        seen.add(gk)
                                        queue.append(gk)
                        if gi not in seen:
                            seen.add(gi)
                            queue.append(gi)
        return True

    def rec(T, F, done=False):
        stats['nodes'] += 1
        if not done and not ac(T, F):
            return None
        best = None
        for gi, g in enumerate(groups):
            if any(z in T for z in g):
                continue
            left = [z for z in g if z not in F]
            if not left:
                return None
            if best is None or len(left) < len(best[1]):
                best = (gi, left)
        if best is None:
            return T
        for l in best[1]:
            T2, F2 = set(T), set(F)
            if assign(T2, F2, l) and ac(T2, F2, {gk for x in F2 - F for gk in owner[x]}):
                out = rec(T2, F2, True)
                if out is not None:
                    return out
        return None
    if PROBE:                                    # S19-05: root failed-literal probing (singleton arc consistency)
        T0, F0 = set(), set()
        if not ac(T0, F0):
            return None, stats
        changed = True
        while changed:
            changed = False
            for y in [y for y in owner if y not in T0 and y not in F0]:
                if y in T0 or y in F0:
                    continue
                stats['probes'] = stats.get('probes', 0) + 1
                T2, F2 = set(T0), set(F0)
                if not (assign(T2, F2, y) and ac(T2, F2, {gk for x in F2 - F0 for gk in owner[x]})):
                    F0.add(y)
                    changed = True
                    if not ac(T0, F0, set(owner[y])):
                        return None, stats
        return rec(T0, F0, True), stats
    return rec(set(), set()), stats


def route(cnf):
    cnf = [tuple(c) for c in cnf]
    dec, why = decode(cnf)
    if dec is None:
        return 'declined', why
    chosen, stats = solve(cnf, dec)
    if chosen is None:
        return 'declined', dict(why='no solution', **stats)
    model = {abs(l): (l in chosen) == (l > 0) for l in dec[2]}
    globals()['LAST_MODEL'] = model                     # T19-05: kept for writing a model file (logic unchanged)
    ok = all(any(model.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    return ('SAT', dict(order=dec[0], **stats)) if ok else ('declined', 'model fails a clause')


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_aq4_skyscrapers as AQ4
    import experiments.claude_ar4_futoshiki as AR4
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (4, 6, 8, 9, 10, 11, 12):
        for kk in (0, 1):
            rng = random.Random(f'ar4:{n}:{kk}')
            g = AQ4.latin(n, rng)
            clues = AR4.clues_of(n, g, rng)
            cnf = AC17.blind(AR4.encode(n, clues), f'as2:{n}:{kk}')
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: route(cnf), 10.0)
            except V93.Slice:
                r = None
            r = r or ('timeout', None)
            rows.append(dict(n=n, k=kk, clues=len(clues), clauses=len(cnf), result=r[0], info=r[1], cpu=round(time.process_time() - t, 3)))
            print(json.dumps(rows[-1], default=str), flush=True)
    s = dict(load=os.getloadavg(), sources=len(rows), sat=sum(r['result'] == 'SAT' for r in rows),
             n9_10=[(r['n'], r['k'], r['result'], r['cpu']) for r in rows if r['n'] >= 9])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1, default=str))
    print(json.dumps(s, indent=1, default=str))


if __name__ == '__main__':
    main()
