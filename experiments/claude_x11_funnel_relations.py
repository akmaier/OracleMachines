"""X11: OpenGoat's pair-funnel equality versus W3's reuse of local relations.

External statement (pinned in the doc): OpenGoat Note 1, Theorem 3.5 and
Section 5.1 (H2) -- a pair funnel is a pair of inputs p, q at which three of
the four restrictions of f to (x_p, x_q) coincide AS FUNCTIONS, i.e. agree
for every assignment x of the remaining inputs. The transferable test for a
cache of local relations is therefore pointwise agreement of the whole
boundary relation, not agreement of counts.
Local relations here are the actual Tseitin mod-3 vertex constraints used by
W3 / V105 / V118: a vertex with d incident edges, edge indicator groups
x_{i,0..2} (one Boolean per value), signs s_i in {+1, -1}, charge c; the CNF
forbids every exactly-one tuple (k_1..k_d) with sum s_i k_i != c (mod 3).
For d = 3 and 4, every (s, c) is enumerated (s_1 fixed to +1, 12 / 24
relations); each relation is the set of Boolean assignments of the 3d
boundary indicators that satisfy the vertex clauses (2^9 / 2^12 assignments,
enumerated independently of V105 by direct clause evaluation). Keys compared:
  cnf_sig    W3-style cheap signature of the clause set (clause count,
             lengths, signed occurrence counts per variable, sorted)
  counts     #satisfying assignments and the marginal count of each
             indicator among them (per variable, in label order)
  relation   the full labelled relation (exact)
Reported per d: key classes, false merges (same key, different relation),
sound merges (different (s, c), same relation), a distinguishing assignment
for each false-merge class, and the cost of checking a whole relation
(enumeration time, assignments touched) against the cost of one V118
tuple enumeration. Plus the 2-bit equality / disequality near-miss.

Run from the repository root: python3 -m experiments.claude_x11_funnel_relations
Written by Opus (Claude Opus 5.5) for todo.md task X11.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import time

OUT = Path('experiments/results/x11-funnel-relations')
Q = 3


def vertex_cnf(d, signs, c):
    x = lambda i, k: Q * i + k + 1
    cls = []
    for i in range(d):                                   # exactly-one per edge group
        cls.append(tuple(x(i, k) for k in range(Q)))
        cls += [(-x(i, a), -x(i, b)) for a, b in combinations(range(Q), 2)]
    for ks in product(range(Q), repeat=d):
        if sum(s * k for s, k in zip(signs, ks)) % Q != c:
            cls.append(tuple(-x(i, k) for i, k in enumerate(ks)))
    return cls


def relation(cls, nv):
    rel = []
    for bits in product((0, 1), repeat=nv):
        if all(any((bits[abs(l) - 1] == 1) == (l > 0) for l in c) for c in cls):
            rel.append(bits)
    return frozenset(rel)


def cnf_sig(cls):
    deg = Counter((abs(l), l > 0) for c in cls for l in c)
    vs = sorted({abs(l) for c in cls for l in c})
    return (len(cls), tuple(sorted(Counter(len(c) for c in cls).items())),
            tuple(sorted((deg[(v, True)], deg[(v, False)]) for v in vs)))


def counts(rel, nv):
    return (len(rel), tuple(sum(a[i] for a in rel) for i in range(nv)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    eq, ne = frozenset({(0, 0), (1, 1)}), frozenset({(0, 1), (1, 0)})
    out['two_bit'] = dict(equality=sorted(eq), disequality=sorted(ne), counts_equal=counts(eq, 2) == counts(ne, 2),
                          distinguishing=[0, 0], equality_admits=(0, 0) in eq, disequality_admits=(0, 0) in ne)
    for d in (3, 4):
        nv = Q * d
        items = []
        t_enum = 0.0
        for signs in product((1, -1), repeat=d - 1):
            s = (1,) + signs
            for c in range(Q):
                cls = vertex_cnf(d, s, c)
                t0 = time.process_time()
                rel = relation(cls, nv)
                t_enum += time.process_time() - t0
                items.append(dict(signs=s, c=c, cls=cls, rel=rel, sig=cnf_sig(cls), cnt=counts(rel, nv)))
        t0 = time.process_time()
        for it in items:                                # V118-style tuple enumeration for comparison
            sum(1 for ks in product(range(Q), repeat=d)
                if sum(s * k for s, k in zip(it['signs'], ks)) % Q == it['c'])
        t_tuple = (time.process_time() - t0) / len(items)
        res = {}
        for key in ('sig', 'cnt'):
            cls_ = defaultdict(list)
            for i, it in enumerate(items):
                cls_[it[key]].append(i)
            false = []
            for members in cls_.values():
                for i, j in combinations(members, 2):
                    if items[i]['rel'] != items[j]['rel']:
                        a = sorted(items[i]['rel'] ^ items[j]['rel'])[0]
                        false.append(dict(a=dict(signs=items[i]['signs'], c=items[i]['c']),
                                          b=dict(signs=items[j]['signs'], c=items[j]['c']),
                                          distinguishing=list(a), in_a=a in items[i]['rel']))
            res[key] = dict(classes=len(cls_), false_merges=len(false), example=false[:2])
        relcls = defaultdict(list)
        for it in items:
            relcls[it['rel']].append((it['signs'], it['c']))
        sound = [v for v in relcls.values() if len(v) > 1]
        out[f'd{d}'] = dict(relations_built=len(items), distinct_relations=len(relcls), boundary_vars=nv,
                            assignments_per_relation=2 ** nv, satisfying_per_relation=sorted({len(it['rel']) for it in items}),
                            cnf_sig_key=res['sig'], counts_key=res['cnt'],
                            sound_merges=len(sound), sound_merge_example=sound[:2],
                            whole_relation_check_cpu=round(t_enum / len(items), 4),
                            tuple_enumeration_cpu=round(t_tuple, 6))
        print(json.dumps({k: v for k, v in out[f'd{d}'].items() if 'example' not in k}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=list))
    print(json.dumps(out['two_bit']))


if __name__ == '__main__':
    main()
