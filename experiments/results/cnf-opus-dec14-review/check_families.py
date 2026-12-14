"""Audit the returned maps, chain witnesses and the cost of rejecting a nonmember."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import sys
import time

from experiments import claude_aa3_row_transposition as trans
from experiments import claude_aa16_fixed_scheme as tab
from experiments import claude_x150_adder_route as adder
from experiments import claude_w6_cold_union as cold

w = Path(sys.argv[1])
w.mkdir(parents=True, exist_ok=True)
def canonical(clauses):
    return Counter(tuple(sorted(c)) for c in clauses)

rows = []
for line in (trans.OUT/'run.jsonl').read_text().splitlines():
    archived = json.loads(line)
    variant, r, pair, seed, condition = [archived[k] for k in ('variant','r','pair','seed','condition')]
    source = trans.template(variant,r)
    swap = trans.transposition(r,pair)
    for i in range(r):
        changed = [v for v in range(4*i+1,4*i+5) if swap.get(v,v)!=v]
        assert len(changed)==2 and [swap[v] for v in changed]==changed[::-1]
    raw = source if condition=='untouched' else trans.apply(source,swap)
    if condition=='shuffled':
        raw = trans.shuffle(raw,f'aa3:{variant}:{pair}:{r}:{seed}')
    start = time.process_time()
    returned, _ = trans.match(raw,start+10)
    assert returned is not None and len(returned)==r
    m = {trans.var(role,i): row[role] for i,row in enumerate(returned) for role in trans.ROLES}
    assert len({abs(v) for v in m.values()})==4*r
    observed = canonical(raw)
    matches = [kind for kind in ('asym','asym_un') if canonical(trans.apply(trans.template(kind,r),m))==observed]
    assert matches == [variant]
    ok, kind = trans.transport(returned,matches[0],raw)
    assert ok and (time.process_time()-start)<10
    exact = all(m[v]==swap.get(v,v) for v in m) if condition=='transposed' else None
    if exact is not None: assert exact == archived['recovered_transposition']
    rows.append(dict(variant=variant,pair=pair,r=r,seed=seed,condition=condition,witness=kind,exact=exact,
                     sha256=sha256(cold.dimacs(raw).encode()).hexdigest()))
assert len(rows)==228
(w/'maps.json').write_text(json.dumps(rows,sort_keys=True,indent=1)+'\n')

# Recreate each adder-chain sibling and independently check against the shuffled source.
chains=[]
for s in (2,4,6,8,10,12):
    for t in (4,16,64):
        reach = {(t+extra) % (2**s) for extra in range(t+1)}
        rng = random.Random(f'x150:{s}:{t}')
        other = sorted(set(range(2**s))-reach)
        ru = sorted(reach | set(rng.sample(other,min(3,len(other)))))
        rs = sorted(set(ru)-{sorted(reach)[rng.randrange(len(reach))]})
        for allowed, R in ((False,ru),(True,rs)):
            raw,*_=adder.AA5.adder_build(s,t,R)
            rng.shuffle(raw)
            got=adder.recognize(raw)
            assert got==(s,t,R)
            answer, obj, rebuilt=adder.decide(*got)
            assert canonical(raw)==canonical(rebuilt) and (answer=='SAT')==allowed
            if allowed:
                assert all(any(obj.get(abs(lit),False)==(lit>0) for lit in c) for c in raw)
            else:
                assert obj[-1]==[] and adder.VC.check_rup(adder.VC.normalize([list(c) for c in raw]),obj)[0]
                sibling, *_ = adder.AA5.adder_build(s,t,rs)
                assert not adder.VC.check_rup(adder.VC.normalize([list(c) for c in sibling]),obj)[0]
            chains.append(dict(s=s,t=t,sat=allowed,proof_lines=0 if allowed else len(obj),clauses=len(raw)))

# Count each actual rebuild on small nonmembers before equality is checked.
native=tab.Y11.build
reject=[]
for width in (6,8,10,12):
    calls=[]
    def traced(s,t,R):
        result=native(s,t,R)
        calls.append((s,t,len(result[0])))
        return result
    tab.Y11.build=traced
    try:
        raw=[(-i,) for i in range(1,width+1)]+[(2*width+1,)]
        assert tab.recognize(raw) is None
    finally:
        tab.Y11.build=native
    assert (width,1,width+2*width*2**width) in calls
    reject.append(dict(s=width,input_clauses=len(raw),generated_clauses=sum(n for s,t,n in calls),last_candidate=calls[-1]))

# Small boundary checks prompted by the two source papers.
edge = {(0,2),(0,3),(1,2),(1,3)}
def edge_fn(bits):
    return any(bits[i] and bits[j] for i,j in edge)
def cofactor(a,b):
    return [edge_fn((a,b,c,d)) for c,d in product((0,1),repeat=2)]
assert cofactor(0,1)==cofactor(1,0)==cofactor(1,1)!=cofactor(0,0)
words=list(product((0,1),repeat=3))
cover=[(0,0,0),(1,1,1)]
radius=lambda code:max(min(sum(x!=y for x,y in zip(a,b)) for b in code) for a in words)
assert radius(cover)==1 and all(radius([x])==3 for x in words)
result=dict(chain=chains,table_reject=reject, maps=len(rows), distinct_dimacs=len({r['sha256'] for r in rows}),
            models=sum(r['witness']=='model' for r in rows), twins_exact=sum(r['exact'] is True for r in rows if r['pair']=='twin'),
            transposed_exact=sum(r['exact'] is True for r in rows),cover_words=len(words),original_cover_radius=radius(cover),
            after_deleting_one=radius(cover[:1]),edge_cofactors=[cofactor(a,b) for a,b in product((0,1),repeat=2)])
(w/'families.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
