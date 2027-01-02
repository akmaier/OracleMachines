"""One private unit last. Check every mask and residual from original rows."""
from collections import Counter, defaultdict
from importlib import import_module
from itertools import product
import json

from experiments import claude_u02_01_return as opus
bridge = import_module("experiments.results.cnf-opus-jan02-noon-review.bridge")


def layout(rows, anchors, chain, r):
    idx = {c:i for i,c in enumerate(rows)}
    units = {abs(c[0]):c for c in rows if len(c)==1}
    z = chain[-1][1:]
    a,b = map(set,anchors)
    w = max(a)
    rest = sorted(set(units)-set(chain[-1])-a-b)
    assert a.isdisjoint(b) and len(a)==len(b)>=2
    assert (len(rest)+1)//2>r
    todo,events = set(rows),[]

    def leaf(c):
        todo.remove(c)
        events.append(idx[c])

    def append(c,hide=()):
        leaf(c)
        events.append(hide)

    leaf(chain[-1])
    for j in range(len(z)-1,r-1,-1):
        append(units[z[j]],(z[j],))
        if j>r:
            append(chain[j-1])
    append(anchors[0])
    for i in sorted(b)+rest[1::2]:
        append(units[i])
    leaf(chain[r-1])
    append(anchors[1])
    for i in sorted(a-{w})+rest[::2]:
        append(units[i])
    events.append(())
    for j in reversed(range(r)):
        append(units[z[j]],(z[j],))
        if j:
            append(chain[j-1])
    append((1,))
    for c in sorted(todo-{units[w]}):
        assert len(c)>1 and any(abs(x)!=w and units[abs(x)]==(x,) for x in c)
        append(c)
    append(units[w],None)
    assert not todo
    return events


def replay(rows,events,*,partial=False,tiny=False):
    occurrences = defaultdict(set)
    for i,c in enumerate(rows):
        for v in c:
            occurrences[abs(v)].add(i)
    assert len(set(rows))==len(rows)
    stack, tables, seq = [], {}, []
    for e in events:
        if isinstance(e,int):
            assert 0<=e<len(rows)
            ids, E, t = {e}, set(map(abs,rows[e])), e+1
        else:
            right,y,R = stack.pop()
            left,x,L = stack.pop()
            assert left.isdisjoint(right)
            ids = left|right
            assert e is None or set(e)<=x|y
            E = set() if e is None else (x|y)-set(e)
            t = [L,R,sorted(E) if E else ""] if tiny else None
        units = {rows[i][0] for i in ids if len(rows[i])==1}
        assert len(units)==len(set(map(abs,units)))
        assert all(not (hits&ids) or (hits<=ids and (v in units or -v in units))
                   for v,hits in occurrences.items() if v not in E)
        while True:
            active = {tuple(x for x in rows[i] if -x not in units)
                      for i in ids if not units.intersection(rows[i])}
            inferred = {c[0] for c in active if len(c)==1}
            if not inferred:
                break
            assert inferred=={1} and 1 not in units and -1 not in units
            units.add(1)
        used = [abs(x) for c in active for x in c]
        fixed = E.intersection(map(abs,units))
        assert all(len(c)>=2 for c in active)
        assert len(used)==len(set(used)) and set(used)<=E-fixed
        sig = (len(fixed),tuple(sorted(map(len,active))),len(E-fixed)-len(used))
        assert tables.setdefault(len(E),sig)==sig
        seq.append((len(E),sig))
        stack.append((ids,E,t))
    assert len(stack)==1
    if not partial:
        assert ids==set(range(len(rows))) and not E and not active
        assert len(events)==2*len(rows)-1
        if tiny:
            assert bridge.audit.check(rows,True,t)==1
    return tables,seq


def tiny():
    core = {(1,-3)} | {(i,i+1) for i in range(2,10)} | {(i,) for i in range(1,11)}
    z = [11,12,13]
    chain = [(1,*z[:i]) for i in range(1,4)]
    return sorted(core | set(chain) | {(-v,) for v in z}), ((3,4),(5,6)), chain, 2


def run():
    rows,events,phases,info = opus.build()
    tables,seq = replay(rows,events,partial=True)
    again = json.loads((opus.OUT/"return.json").read_text())
    assert again["nodes"]==len(seq)==267 and info==again["info"]
    assert seq[phases.index("merge")][0]==again["merge_arity"]==92
    assert seq[-1]==(91,(44,(14,33),0)) and seq[-1] in seq[:-1]
    assert list(seq[-1][1][1])==again["return_signature"][1]
    bridge.audit.work.clear()
    record = tiny()
    t,_ = replay(record[0],layout(*record),tiny=True)
    data = []
    for s,f in [(1,1),(1,2),(1,3),(1,4),(2,2),(3,2)]:
        p,g = 44*s+17+f,10*s+4
        totals = Counter()
        for m in range(2*g-1,(p-3)//2+1):
            common = None
            for key in product((-1,1), repeat=f):
                record = bridge.case(s,key,m)
                events = layout(*record)
                tables,seq = replay(record[0],events)
                r = record[-1]
                assert tables[p+r+1]==(p-1,(r+1,),1)
                assert tables[p+1]==(p,(),1)
                assert tables[m+2+(p-1)//2]==((p-1)//2,(g,r+1),0)
                if common is not None:
                    assert common==tables
                common = tables
                totals.update(trees=1,nodes=len(seq))
        data.append(dict(s=s,f=f,p=p,G=g,first=2*g-1,last=(p-3)//2,
                         boundary_tables=common,**totals))
    return dict(examples=data, tiny=t, full_check=dict(bridge.audit.work),
                total_trees=sum(c["trees"] for c in data),
                total_nodes=sum(c["nodes"] for c in data), return_nodes=again["nodes"])


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
