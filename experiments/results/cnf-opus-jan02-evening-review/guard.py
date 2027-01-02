"""Strict trees using two ternary rows with a shared guard. No search."""
from collections import Counter, defaultdict
from itertools import product
import json
from .reserve import bridge


def layout(rows,chain):
    p = sum(len(c)==1 for c in rows)-1-len(chain)
    assert p//2>=len(chain)+1 and len(chain)>=2
    z = chain[-1][1:]
    idx = {c:i for i,c in enumerate(rows)}
    units = {abs(c[0]):c for c in rows if len(c)==1}
    rest = sorted(set(units)-set(chain[-1])-{3,4,5,6})
    events,todo = [],set(rows)

    def leaf(c):
        todo.remove(c)
        events.append(idx[c])

    def append(c,hide=()):
        leaf(c)
        events.append(hide)

    leaf(chain[-1])
    append(units[z[-1]],(z[-1],))
    append((1,-3,-4))
    for v in [5,6]+rest[::2]:
        append(units[v])
    leaf(chain[-2])
    append((1,-5,-6))
    for v in [3,4]+rest[1::2]:
        append(units[v])
    events.append(())
    append((1,))
    for c in sorted(todo):
        if len(c)>1:
            append(c)
    for v in reversed(z[1:-1]):
        append(units[v],(v,))
    append(units[z[0]],None)
    assert not todo
    return events


def replay(rows,chain,events,tiny=False):
    # Rebuild each reduced table from its original leaves. A pair of
    # clauses must have exactly the same common positive literal, x.
    assert len(set(rows))==len(rows)
    positions = defaultdict(set)
    for i,c in enumerate(rows):
        for v in c:
            positions[abs(v)].add(i)
    tables,stack = {},[]
    implied = 0
    for event in events:
        if isinstance(event,int):
            assert 0<=event<len(rows)
            ids,E,t = {event},set(map(abs,rows[event])),event+1
        else:
            right,y,R = stack.pop()
            left,x,L = stack.pop()
            assert not left&right
            ids = left|right
            assert event is None or set(event)<=x|y
            E = set() if event is None else (x|y)-set(event)
            t = [L,R,sorted(E) if E else ""] if tiny else None
        units = {rows[i][0] for i in ids if len(rows[i])==1}
        assert len(units)==len(set(map(abs,units)))
        assert all(not hits&ids or (hits<=ids and (v in units or -v in units))
                   for v,hits in positions.items() if v not in E)
        active = {tuple(x for x in rows[i] if -x not in units)
                  for i in ids if not units.intersection(rows[i])}
        if (1,) in active:
            implied += 1
            assert 1 not in units and all(1 in c for c in active)
            units.add(1)
            active.clear()
        fixed = E.intersection(map(abs,units))
        live = {abs(x) for c in active for x in c}
        assert live<=E-fixed
        assert all(len(set(map(abs,c)))==len(c)>=2 for c in active)
        if len(active)>1:
            assert len(active)==2 and chain[-2] in active
            other, = active-{chain[-2]}
            assert other in ((1,-3,-4),(1,-5,-6))
            assert set(map(abs,other)) & set(chain[-2])=={1}
        sig = (len(fixed),tuple(sorted(map(len,active))),len(E-fixed-live))
        assert tables.setdefault(len(E),sig)==sig
        stack.append((ids,E,t))
    assert len(stack)==1 and not E and not active and implied==1
    assert ids==set(range(len(rows))) and len(events)==2*len(rows)-1
    if tiny:
        assert bridge.audit.check(rows,True,t)==1
    return tables


def small(p,m):
    core = {(1,i) for i in range(3,p+2)} | {(2,3)}
    core |= {(1,-i,-i-1) for i in range(3,p+1)}
    core |= {(i,) for i in range(1,p+2)}
    z = list(range(p+2,p+m+2))
    chain = [(1,*z[:i]) for i in range(1,m+1)]
    return sorted(core | set(chain) | {(-v,) for v in z}),chain


def run():
    bridge.audit.work.clear()
    tiny = []
    for p,m in [(6,2),(7,2),(8,3)]:
        rows,chain = small(p,m)
        tiny.append(replay(rows,chain,layout(rows,chain),tiny=True))
    data = []
    for s,f in [(1,1),(1,2),(1,3),(1,4),(2,1),(2,2),(3,1)]:
        p,g = 44*s+17+f,10*s+4
        totals = Counter()
        for m in sorted({2*g-1,p//2-1}):
            common = None
            for key in product((-1,1), repeat=f):
                rows,_,chain,_ = bridge.case(s,key,m)
                events = layout(rows,chain)
                tables = replay(rows,chain,events)
                assert tables[p+m]==(p+1,(),m-1)
                assert tables[p+2]==(p+1,(),1)
                h = (p+1)//2
                assert tables[m+2+h]==(h,(3,m),0)
                if common is not None:
                    assert common==tables
                common = tables
                totals.update(trees=1,nodes=len(events))
        data.append(dict(s=s,f=f,p=p,G=g,first=2*g-1,last=p//2-1,
                         boundary_tables=common,**totals))
    return dict(examples=data, tiny=tiny, full_check=dict(bridge.audit.work),
                total_trees=sum(c["trees"] for c in data),
                total_nodes=sum(c["nodes"] for c in data))


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
