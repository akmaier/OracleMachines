"""Fixed-layout simulation on supplied completed marks. No missing proofs are sought.
Run python3 -B -m experiments.results.cnf-opus-dec31-morning-review.matching.
"""
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import combinations, product
import json

prev = import_module("experiments.results.cnf-opus-dec31-dawn-review.shared")
tab, support, subsets = prev.tab, prev.support, prev.subsets


def matches(core, pure):
    # Right endpoint sets of all matchings from clauses to pure true units.
    result = {frozenset()}
    for c in core:
        result |= {a | {p} for a in result for p in (pure.intersection(c)-a)}
    return result


def meets(core, pure):
    return {frozenset(choice) for choice in product(
        *(sorted(c & pure) for c in map(set,core) if c & pure))}


def layout_sets(core, coords, targets):
    """Independently enumerate every binary split with singleton leaves.
    A target survives a tree if every block has the same number of
    satisfying total assignments over the full coordinate set.
    """
    rows = list(core)+[(v,) for v in coords]
    full = (1<<len(rows))-1
    inputs = list(subsets(coords))
    def total(block, change):
        result = len(inputs)
        for p in inputs:
            # Positive literal v is true iff v belongs to p.
            for c in block:
                if len(c)==1:
                    if (c[0] in p) != (c[0] in change):
                        continue
                elif any((abs(x) in p)==(x>0) for x in c):
                    continue
                result -= 1
                break
        return result

    @lru_cache(None)
    def visit(m):
        block = [c for i,c in enumerate(rows) if m>>i&1]
        hits = total(block,set())
        viable = frozenset(t for t in targets if total(block,t)==hits)
        if not m&(m-1):
            return {viable}
        masks = set()
        left = (m-1)&m
        while left:
            right = m ^ left
            if left < right:
                masks.update(viable & a & b for a in visit(left) for b in visit(right))
            left = (left-1)&m
        return masks
    return visit(full)


def small():
    stats = Counter()
    coords = {1,2,3}
    clauses = [tuple(x for x in c if x) for c in product((0,1,-1),(0,2,-2),(0,3,-3))
               if max(c)>0 and sum(bool(x) for x in c)>=2]
    for size in range(3):
        for core in combinations(clauses,size):
            stats['cores'] += 1
            targets = [T for T in subsets({2,3}) if T and
                       all(any((abs(x) in T)==(x<0) for x in c) for c in core)]
            pure = {p for p in (2,3) if all(-p not in c for c in core)}
            layouts = layout_sets(core,coords,targets)
            stats['distinct_survival_sets_summed'] += len(layouts)
            M = matches(core,pure)
            for family in subsets(targets):
                if not family:
                    continue
                valid = [T for T in family if T<=pure]
                by_matching = all(any(not T & A for T in valid) for A in M)
                by_trees = all(bool(F & family) for F in layouts)
                assert by_matching==by_trees
                stats['transfer' if by_matching else 'obstruction'] += 1
                stats['families'] += 1
                stats['mixed_or_false_candidates'] += len(valid)<len(family)
    assert len(clauses)==16 and stats['cores']==137
    return stats


def interfaces():
    # The source has one false private unit on edge 2. Candidates
    # are the four units on edges 0 and 1 of the incidence triangle.
    edges = [(2,3),(4,5),(6,7)]
    pure = {2,3,4,5}
    stats = Counter()
    for beta in (1,-1):
        core = [(1,*edges[i],*edges[j]) for i,j in combinations(range(3),2)]
        rows = set(core) | {(beta,),(-6,),(7,)} | {(u,) for u in pure}
        for block in subsets(rows):
            inside = pure & {c[0] for c in block if len(c)==1}
            if not inside:
                continue
            here = support(block)
            shared = here & support(rows-block)
            # Check all changed coordinates occurring inside together.
            # Unchanged blocks have the identity map.
            for changes in subsets(inside):
                if not changes:
                    continue
                if any(c in block and changes.intersection(c) and not (inside-changes).intersection(c)
                       for c in core):
                    continue
                target = [(-c[0],) if len(c)==1 and c[0] in changes else c for c in block]
                for extra in subsets(here-shared):
                    xs = sorted(shared|extra)
                    before,after = label(tuple(sorted(block)),tuple(xs)),label(tuple(sorted(target)),tuple(xs))
                    assert prev.lift(before,xs,changes)==tuple(after)
                    stats['comparisons'] += 1
                    stats['inputs'] += len(after)
                    stats['hidden'] += bool(changes-set(xs))
                    stats['exposed'] += bool(changes.intersection(xs))
            label.cache_clear()
    return stats


@lru_cache(None)
def label(rows,xs):
    return tab(rows,xs)


def collective():
    # The signs of x distinguish the two outside clauses.
    core = [(1,2,3),(2,3,4,5),(-1,4,5)]
    A,B = {2,3},{4,5}
    M = matches(core,A|B)
    assert A in M and B in M and A|B not in M
    assert all(S < (A|B) for S in M)
    targets = [frozenset([x]) for x in A|B]
    layouts = layout_sets(core,{1,2,3,4,5},targets)
    assert all(layouts)
    assert any(all(t.isdisjoint(A) for t in F) for F in layouts)
    assert any(all(t.isdisjoint(B) for t in F) for F in layouts)
    return dict(distinct_survival_sets=len(layouts), maximum_matching=max(map(len,M)),
                candidates=len(targets), smallest_surviving_set=min(map(len,layouts)))


if __name__ == '__main__':
    print(json.dumps(dict(small=small(), collective=collective(), interfaces=interfaces()),
                     sort_keys=True, indent=2))
