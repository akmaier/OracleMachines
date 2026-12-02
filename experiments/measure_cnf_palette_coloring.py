"""Check the two- versus three-color boundary of one parametric rectangle construction."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import sys

from . import measure_cnf_slack_matching as previous


def instance(vertices, colors, edges, seed):
    return from_conflicts(vertices, colors,
                          ((u,c,v,c) for u,v in edges for c in range(colors)), seed)


def from_conflicts(vertices, colors, conflicts, seed):
    """Encode arbitrary forbidden local choices on the same private-pair rectangle."""
    width = colors*vertices+3
    height = width+vertices+1
    hub = 2*vertices
    groups = [(0,(hub,hub+i)) for i in (1,2,3)]
    for v in range(vertices):
        groups.extend((1+colors*v+c,(2*v,2*v+1)) for c in range(colors))
    links = [((1+colors*u+c,2*u),(1+colors*v+d,2*v)) for u,c,v,d in conflicts]
    _,raw,matrix = next(previous.binary.shuffled_edits(height,width,seed,groups,links,{}))
    return raw,matrix


def check(vertices, colors, edges, seed, *, enumerate_columns):
    raw,matrix = instance(vertices,colors,edges,seed)
    witness = next((p for p in product(range(colors),repeat=vertices)
                    if all(p[u]!=p[v] for u,v in edges)),None)
    expected = 'sat' if witness is not None else 'unsat'
    if witness is not None:
        groups = [(1+colors*v+c,(2*v,2*v+1)) for v,c in enumerate(witness)]
        groups.append((0,(2*vertices,2*vertices+1)))
        previous.binary.previous.generator_model(raw,matrix,groups)
    if enumerate_columns:
        maximum = previous.weighted.source_bound(raw,matrix)
        if (maximum >= vertices+1) != (witness is not None):
            raise ValueError('Independent column packing and coloring disagree')
    # This measures the reduction from checked coordinates. The main query panel
    # separately prices discovery from raw, fully shuffled clauses.
    rule = previous.rule
    meter,stats = rule.packed.Meter(),{}
    lower,links = rule.options.slots.relations(raw,matrix,meter)
    verdict,placement = rule.slack_placement(lower,links,range(len(lower)),meter,stats,mandatory=True)
    if verdict not in ('open',expected) or (colors==2 and verdict!=expected):
        raise ValueError('Mandatory-pair reduction differs from coloring')
    if placement is not None:
        previous.stars.old.parent.verify_model(raw,matrix,placement)
    return dict(graph=expected,checked=verdict,method=stats.get('method',stats.get('boundary')),
                clauses=len(raw),work=meter.work,peak=meter.peak,source=previous.stars.old.rectangles.digest(raw))


def comb_cuts(k):
    """Compare two vertex orders on the same connected three-coloring graph."""
    spine = range(k)
    graph = [set() for _ in range(2*k)]
    for u,v in [(i,k+i) for i in spine] + [(i-1,i) for i in range(1,k)]:
        graph[u].add(v)
        graph[v].add(u)

    def layer_sizes(order):
        remaining = set(order)
        boundary,states = (),{()}
        sizes = []
        for v in order:
            remaining.remove(v)
            following = tuple(u for u in (*boundary,v) if graph[u] & remaining)
            reached = set()
            for state in states:
                colors = dict(zip(boundary,state))
                for c in range(3):
                    if any(colors[u]==c for u in graph[v] if u in colors):
                        continue
                    colors[v] = c
                    reached.add(tuple(colors[u] for u in following))
            boundary,states = following,reached
            sizes.append(len(states))
        return sizes

    grouped = layer_sizes(range(2*k))
    interleaved = layer_sizes([v for i in spine for v in (i,k+i)])
    if grouped[k-1] != 3*2**(k-1) or max(interleaved)!=3 or grouped[-1]!=interleaved[-1] or grouped[-1]!=1:
        raise ValueError('Measured frontier counts disagree with the comb construction')
    return dict(spine_first=grouped,interleaved=interleaved)


def measure():
    cases,cycles = {},{}
    edges = list(combinations(range(4),2))
    for colors in (2,3):
        for mask in range(1<<len(edges)):
            graph = [e for i,e in enumerate(edges) if mask & (1<<i)]
            cases[f'{colors}/{mask}'] = check(4,colors,graph,465000+mask,enumerate_columns=True)
    for n in (3,4,7,8,11,12,15,16):
        graph = [(i,i+1) for i in range(n-1)]+[(0,n-1)]
        row = check(n,2,graph,482000+n,enumerate_columns=False)
        if (row['checked']=='sat') != (n%2==0):
            raise ValueError('Wrong cycle parity')
        cycles[str(n)] = row
    return dict(four_vertices=cases,cycles=cycles,comb_cuts={str(k):comb_cuts(k) for k in (1,2,4,8,12)},
                reference_counts={c:dict(Counter(v['graph'] for k,v in cases.items() if k.startswith(c+'/')))
                                  for c in ('2','3')})


if __name__ == '__main__':
    previous.io.write(Path(sys.argv[1]),measure())
