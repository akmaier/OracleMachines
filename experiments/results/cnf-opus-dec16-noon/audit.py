"""Recount the cells and check the two external suggestions on finite controls."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import sys
import time
from experiments import claude_ac9_fragment_interfaces as edge
from experiments import claude_v93_cdcl_slice as timer

def read(path):
    return list(map(json.loads,Path(path).read_text().splitlines()))

def audit():
    root=Path('experiments/results')
    cells=read(root/'ac16-ordered-cells/run.jsonl')
    w6=read(root/'x251-php-table/w6/run.jsonl')
    earlier={r['id']:r for r in read(root/'x149-v7k-w6/run.jsonl')}
    assert len({r['id'] for r in cells})==len(cells)==3576
    assert len({r['id'] for r in w6})==len({r['bytes_sha256'] for r in w6})==3500
    by_id={r['id'][3:]:r for r in cells if r['id'].startswith('w6:')}
    assert len(by_id)==len(w6)
    counts=Counter()
    undecided=[]
    for c in cells:
        first=next((k for k in ['C0','C1','C2','C3','C4','C5','C6'] if c['member'][k] is True),'C7')
        assert first == c['cell']
        if c.get('checked'):
            assert (c['verdict']=='SAT') == c['truth']
    for r in w6:
        sid=r['id']
        c=by_id[sid]['cell']
        assert by_id[sid]['truth']==r['truth']
        assert r['bytes_sha256']==earlier[sid]['bytes_sha256']
        result=r['v7k17']
        decided=result['result']=='certified'
        if decided:
            assert result['answer']==r['truth']
        else:
            assert result['result']=='timeout'
            undecided.append(dict(id=sid,name=r['name'],cell=c,sha256=r['bytes_sha256'],truth=r['truth']))
        counts[c,'SAT' if r['truth'] else 'UNSAT','decided' if decided else 'timeout']+=1
    # Show directly that a timeout and an ordinary no-match share a return value.
    def slow():
        while True:
            pass
    assert timer.run_slice(lambda:None,0.05) is None and timer.run_slice(slow,0.05) is None
    assert len(undecided)==41
    return dict(w6=[dict(cell=c,truth=t,result=r,n=n) for (c,t,r),n in sorted(counts.items())],
                w6_unresolved=undecided,checked_cell_decisions=Counter(r['verdict'] for r in cells if r.get('checked')),
                overlaps=sum(sum(y is True for y in r['member'].values())>1 for r in cells),
                c5_near_cap=[r['id'] for r in cells if r['mcpu']['C5']>=5],
                recorded_cap_tags=sum('cap' in r['member'].values() for r in cells),timer_returns_none_on_decline_and_expiry=True)

def sources():
    n=4
    pairs=list(combinations(range(n),2))
    iface=[(i,1) for i in range(1,n+2)]
    counts=Counter()
    for mask in range(1<<len(pairs)):
        edges=[p for i,p in enumerate(pairs) if (mask>>i)&1]
        expected={pin + (any(pin[u] and pin[v] for u,v in edges),) for pin in product((False,True),repeat=n)}
        assert edge.relation(*edge.direct(n,edges),iface)==expected
        for cover_bits in product((False,True),repeat=n):
            cover={i for i in range(n) if cover_bits[i]}
            actual=edge.relation(*edge.cover(n,edges,cover),iface)
            complete=all(u in cover or v in cover for u,v in edges)
            assert (actual==expected)==complete
            if not complete:
                u,v=next(e for e in edges if not cover.intersection(e))
                pin=tuple(i in (u,v) for i in range(n))+(True,)
                assert pin in expected and pin not in actual
            counts['equal' if complete else 'distinguished']+=1
    models={(x,y) for x,y in product((0,1),repeat=2) if x or y}
    # Pick one optimal representative on ties; now pin the visible variable to zero.
    kept={(x,y) for x,y in models if x==1}
    assert max(x or y for x,y in kept)==1
    assert {p for p in models if p[0]==0}=={(0,1)} and not {p for p in kept if p[0]==0}
    return dict(four_vertex_graph_cover_pairs=counts,original_models=sorted(models),preferred_x_models=sorted(kept))

if __name__=='__main__':
    print(json.dumps(dict(partition=audit(),sources=sources()),indent=2,sort_keys=True))
