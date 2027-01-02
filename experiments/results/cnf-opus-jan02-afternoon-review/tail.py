"""Verify the boundary collision and a tail returning to an actual branch table.

The replay starts at the original records at each join. It compares all
remaining clauses after the actual model units, not only their truth counts.
"""
from collections import Counter, defaultdict
from importlib import import_module
from itertools import product
from pathlib import Path
import json

from experiments import claude_s02_02_collision as opus
bridge = import_module("experiments.results.cnf-opus-jan02-noon-review.bridge")
here = Path(__file__).parent


def replay(rows, events, phases):
    index = defaultdict(set)
    for i,c in enumerate(rows):
        for x in c:
            index[abs(x)].add(i)
    assert len(rows)==len(set(rows)) and len(events)==len(phases)==2*len(rows)-1
    stack, nodes = [], []
    for e, phase in zip(events, phases):
        if isinstance(e,int):
            ids = {e}
            mask = set(map(abs,rows[e]))
        else:
            right,y = stack.pop()
            left,x = stack.pop()
            assert left.isdisjoint(right)
            ids = left|right
            assert e is None or set(e)<=x|y
            mask = set() if e is None else (x|y)-set(e)
        units = {rows[i][0] for i in ids if len(rows[i])==1}
        fixed = {abs(v) for v in units}
        assert len(units)==len(fixed)
        assert all(not index[v]&ids or (v in fixed and index[v]<=ids)
                   for v in index.keys()-mask)
        active = {tuple(x for x in rows[i] if -x not in units)
                  for i in ids if not units.intersection(rows[i])}
        used = [abs(x) for c in active for x in c]
        assert all(len(c)>=2 for c in active)
        assert len(used)==len(set(used)) and set(used)<=mask-fixed
        sig = (len(mask&fixed),tuple(sorted(map(len,active))),len(mask-fixed)-len(used))
        nodes.append((len(mask),sig,phase or "leaf"))
        stack.append((ids,mask))
    assert stack==[(set(range(len(rows))),set())] and not active
    return nodes


def boundary():
    saved = json.loads((here.parent/"s02-02-collision/collision.json").read_text())
    stats = Counter()
    for case in saved["cases"]:
        tiny = case["name"]=="tiny"
        p, g = case["p"], case["G"]
        for free in product((-1,1), repeat=case["f"] or 0):
            for m in range(2*g-1,p//2):
                rows,a,c,r = bridge.case(case["s"],free,m,case["varied"],tiny)
                events,phases,q = opus.layout(rows,a,c,r)
                nodes = replay(rows,events,phases)
                highs = [e for e in opus.summary(nodes) if e["arity"]>m+1]
                conflicts = [e for e in highs if len(e["signatures"])>1]
                stats["nodes"] += len(nodes)
                if m<p//2-1:
                    assert not conflicts
                    stats["inside"] += 1
                    continue
                assert highs==case["high"] and conflicts==case["collisions"]
                clash, = conflicts
                assert clash["arity"]==p+1
                top,desc = clash["signatures"]
                assert top==dict(forced=p-r-g,residual=[g,r+1],free=0,
                                 phases=["branch 0"] if p%2 else ["branch 0","branch 1"])
                assert desc==dict(forced=p,residual=[],free=1,phases=["descent"])
                stats["boundary"] += 1
    assert stats["inside"]==saved["inside_range_agrees_with_verify"]
    return stats


def revisit():
    # 31 alternating tail vertices, 15 of them positive between negatives.
    s, f, m, G = 1, 31, 45, 14
    free = (-1,1)*15+(-1,)
    rows, (a,b), chain, r = bridge.case(s,free,m)
    _, B, _, _, _, pair = bridge.prior.instance(s,set(),free)
    third = pair(B,G)[0]
    assert set(third).isdisjoint(a+b)
    tail = list(range(63,63+f))
    pos = tail[1::2]
    p = 44*s+17+f
    assert m==p//2-1 and r==32 and p==92
    idx = {c:i for i,c in enumerate(rows)}
    units = {abs(c[0]):c for c in rows if len(c)==1}
    assert [units[x][0]//x for x in tail]==list(free)
    todo,events,phases = set(rows),[],[]

    def leaf(c):
        todo.remove(c)
        events.append(idx[c])
        phases.append(None)

    def append(c,phase,hide=()):
        leaf(c)
        events.append(hide)
        phases.append(phase)

    z = chain[-1][1:]
    leaf(chain[-1])
    for j in range(m-1,r-1,-1):
        append(units[z[j]],"peel",(z[j],))
        if j>r:
            append(chain[j-1],"peel")
    append(a,"left")
    for x in [*b,*tail[:-1]]:
        append(units[x],"left")
    leaf(chain[r-1])
    append(b,"right")
    for x in [*a,tail[-1]]:
        append(units[x],"right")
    events.append(())
    phases.append("merge")
    for c in sorted(todo):
        if any(abs(x) in pos for x in c):
            assert any(units[abs(x)]==(x,) for x in c)
            append(c,"incident")
    append(third,"revisit",tuple(pos))
    for c in sorted(todo):
        if len(c)==1 and 2<=abs(c[0])<=p+1:
            append(c,"completion")
    append((1,),"completion")
    for c in sorted(todo):
        if len(c)>1:
            append(c,"completion")
    for x in z[1:r]:
        append(units[x],"completion",(x,))
    append(units[z[0]],"root",None)
    assert not todo
    nodes = replay(rows,events,phases)
    seen, peak = {}, None
    for i,(arity,sig,phase) in enumerate(nodes):
        if phase=="left":
            peak=(arity,sig)
        assert seen.setdefault(arity,sig)==sig
        if phase=="revisit":
            assert (arity,sig)==peak==(91,(44,(14,33),0))
            assert nodes[i-2][0]==92
            break
    assert phase=="revisit"
    assert any(seen.get(a,s)!=s for a,s,_ in nodes[i+1:])
    return dict(p=p,G=G,m=m,r=r,top=arity,common_signature=sig,merge=92,
                nodes_through_match=i+1,total_nodes=len(nodes),whole_tree_one=False)


if __name__=="__main__":
    print(json.dumps(dict(boundary=boundary(),revisit=revisit()),indent=2,sort_keys=True))
