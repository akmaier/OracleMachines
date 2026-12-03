"""Measure reference-checked named edits against cold rebuilds, including interacting edits."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import sys

from . import cnf_palette_block_stream as raw_index
from . import measure_cnf_palette_blocks as prior

indexed = raw_index.indexed
base = prior.base
LIMIT = base.SCALING


def masks(conflicts):
    result = {}
    for u,c,v,d in conflicts:
        u,c,v,d = prior.canonical(u,c,v,d)
        result[u,v] = result.get((u,v),0) | (1<<(3*c+d))
    return result


def edit_catalog():
    gadget = prior.GADGET
    clean = prior.endpoint_relation(gadget)
    neutral, singles, doubles = [], {}, {}
    histogram = Counter()
    for u,v in product(range(3),range(3,6)):
        for c,d in product(range(3),repeat=2):
            edge = (u,c,v,d)
            if edge not in gadget:
                lost = clean-prior.endpoint_relation(gadget|{edge})
                if lost:
                    target, = lost
                    singles.setdefault(target,edge)
                else:
                    neutral.append(edge)
    for a,b in combinations(neutral,2):
        lost = clean-prior.endpoint_relation(gadget|{a,b})
        histogram[len(lost)] += 1
        if lost:
            target, = lost
            doubles.setdefault(target,(a,b))
    if singles.keys()!=clean or doubles.keys()!=clean:
        raise AssertionError('missing a target in the edit construction')
    return singles,doubles,dict(neutral=len(neutral),paired_losses=dict(histogram),
                               example=doubles[0,2])


def interacting_family(depth,singles,doubles):
    """Expand a matched edge while transporting the edit that excludes the target."""
    n=2
    full = {(0,c,1,c) for c in range(3)}
    target = (0,0,1,2)
    for layer in range(depth):
        u,c,v,d = target
        perm = {a:b for x,a,y,b in full if (x,y)==(u,v)}
        local_target = c,next(a for a,b in perm.items() if b==d)
        edge_number = sorted({(x,y) for x,_,y,_ in full}).index((u,v))
        start = n+4*edge_number
        nodes = [u,v,*range(start,start+4)]
        changes = doubles[local_target] if layer==depth-1 else (singles[local_target],)
        placed = [(nodes[x],perm[a] if x==1 else a,nodes[y],b) for x,a,y,b in changes]
        n,full = prior.expand(n,full)
        target = placed[0]
    pin = {(0,a,1,b) for a,b in product(range(3),repeat=2) if (a,b)!=(0,2)}
    return n,full|pin,placed


def distinguishable_histories(copies):
    """Same initial source, revision and verdict. One common future probe reads any chosen bit."""
    gadget = prior.GADGET
    on, probe, off = (0,0,3,2), (1,2,3,1), (0,1,3,0)
    relation = prior.endpoint_relation(gadget)
    for edits in ((on,), (off,), (probe,), (on,off), (off,probe), (on,probe)):
        expected = relation-{(0,2)} if edits==(on,probe) else relation
        if prior.endpoint_relation(gadget|set(edits))!=expected:
            raise AssertionError('local history-control relation differs')
    full = prior.damage.composed_graph(2,[(0,1)]*copies,gadget)
    full.update((0,c,1,d) for c,d in product(range(3),repeat=2) if (c,d)!=(0,2))
    n = 2+4*copies
    common = [0,2]+[1,1,1,2]*copies

    def at(i,edit):
        x,c,y,d = edit  # These edits connect a terminal to the first spoke.
        return (x,c,y+4*i,d)

    seen = set()
    sat = unsat = 0
    for history in range(1<<copies):
        index = indexed.BlockIndex(n,masks(full),indexed.Meter(limits=LIMIT))
        chosen = [at(i,on if history & (1<<i) else off) for i in range(copies)]
        if any((common[x],common[y])==(a,b) for x,a,y,b in full|set(chosen)):
            raise AssertionError('common full model failed')
        for revision,edit in enumerate(chosen):
            index.edit(edit,True,revision,index.request_meter(LIMIT))
        if index.answer(index.request_meter(LIMIT))[0]['verdict']!='sat':
            raise AssertionError('prefix rejected')
        answers = 0
        for i in range(copies):
            # Undo each probe before checking the next continuation of this prefix.
            edit = at(i,probe)
            index.edit(edit,True,index.revision,index.request_meter(LIMIT))
            result,_ = index.answer(index.request_meter(LIMIT))
            if result['verdict']=='unsat':
                answers |= 1<<i
                unsat += 1
            else:
                sat += 1
            index.edit(edit,False,index.revision,index.request_meter(LIMIT))
        if answers!=history:
            raise AssertionError('suffix did not distinguish its prefix bits')
        seen.add(answers)
    return dict(copies=copies,vertices=n,prefix_length=copies,distinct_profiles=len(seen),
                sat_probes=sat,unsat_probes=unsat,common_local_witness=common[:6],
                on=on,off=off,probe=probe)


def run_graph(n,full,events,seed,initial):
    fixed = prior.shuffle(n,full,seed)
    meter = indexed.Meter(limits=LIMIT)
    meter.visit('encode_supplied_pairs',6*len(fixed))
    index = indexed.BlockIndex(n,masks(fixed),meter)
    build = dict(work=meter.work, peak_words=meter.peak, resident_words=index.words,
                 blocks=len(index.history), templates=len(index.training))
    cold_cost = warm_cost = 0
    rows = []
    variant,current = set(full),set(fixed)
    for step,(op,edge,expected) in enumerate([(None,None,initial),*events]):
        meter = index.request_meter(LIMIT)
        patch = {}
        if edge is not None:
            if op:
                variant.add(edge)
            else:
                variant.remove(edge)
            target = prior.shuffle(n,variant,seed)
            difference = current^target
            if len(difference)!=1:
                raise AssertionError('unbound shuffled edit')
            patch = index.edit(difference.pop(),op,step-1,meter)
            current = target
        patch_work = meter.work
        answer,model = index.answer(meter)
        cold = prior.prior.run_projection(n,current,LIMIT,'block-reuse')
        if cold['verdict']!=expected or answer['verdict']!=expected:
            raise AssertionError('hot/cold/reference disagreement')
        if model is not None and any((model[u],model[v])==(c,d) for u,c,v,d in current):
            raise AssertionError('model failed external edited input')
        cold_cost += cold['work']
        warm_cost += meter.work
        rows.append(dict(answer=answer,patch=patch,edit_work=patch_work,work=meter.work,
                         peak_words=meter.peak,cold_work=cold['work'],cold_peak=cold['peak_words'],
                         decision_work=patch_work+answer['residual_work']))
    return dict(vertices=n,source_edges=len(masks(full)),initialization=build,steps=rows,
                total_cold=cold_cost,total_warm_with_setup=warm_cost+build['work'])


def nominal_query(stream,witness):
    meter = stream.index.request_meter(base.NOMINAL)
    try:
        result,_ = stream.answer(meter,witness=witness)
        verdict,stop = result['verdict'],None
    except indexed.frontier.packed.LimitReached as exc:
        verdict,stop = 'open',exc.resource
    return dict(verdict=verdict,stop=stop,work=meter.work,peak_words=meter.peak)


def raw_panel():
    n=4
    edges = prior.original_edges(n,'clique')
    total,full = prior.expand(n,prior.prior.rectangle_edges(edges))
    repair = min(full)
    seed=817900
    relations,names = prior.prior.rename(total,full,seed)
    source,matrix = base.colors.from_conflicts(total,3,sorted(relations),seed+293)
    source = tuple(map(tuple,source))
    u,a,v,b = repair
    x,y = 1+3*u+names[u][a],1+3*v+names[v][b]
    clause = (-matrix[2*u][x],-matrix[2*v][y])
    alias = (-matrix[2*u+1][x],-matrix[2*v][y])
    meter = indexed.Meter(limits=LIMIT)
    stream = raw_index.RawBlockStream(source,meter)
    setup = dict(work=meter.work,peak_words=meter.peak,resident_words=stream.index.words)
    events = [(None,None,'unsat'),(True,alias,'unsat'),(False,clause,'unsat'),
              (False,alias,'sat'),(True,clause,'unsat'),(True,clause,'unsat'),(False,clause,'unsat')]
    target = list(source)
    rows = []
    for step,(add,key,expected) in enumerate(events):
        meter = stream.index.request_meter(LIMIT)
        patch = {}
        if key is not None:
            patch = stream.edit(key,add,step-1,meter)
            if add:
                target.append(key)
            else:
                position = next(i for i,row in enumerate(target) if len(row)==2 and set(row)==set(key))
                target.pop(position)
        edit_work = meter.work
        status,placement = stream.answer(meter)
        if placement is not None:
            true = {lit if placement[r]==j else -lit for r,row in enumerate(stream.matrix)
                    for j,lit in enumerate(row)}
            if any(not any(lit in true for lit in row) for row in target):
                raise AssertionError('model failed independent materialized source')
        baseline = prior.prior.rule.solve(target,LIMIT,scheme='block-reuse')
        if baseline['verdict']!=expected or status['verdict']!=expected:
            raise AssertionError('raw replay differs')
        if meter.work!=edit_work+sum(status[k] for k in ('residual_work','lift_work','verify_work','raw_witness_work')):
            raise AssertionError('raw ledger differs')
        probes = {label:nominal_query(stream,want_model) for label,want_model in
                  [('decision',False),('with_witness',True)]}
        if probes['decision']['verdict']!=expected:
            raise AssertionError('cached decision exceeded the nominal limits')
        rows.append(dict(clause=key,add=add,patch=patch,answer=status,edit_work=edit_work,
                         work=meter.work,decision_work=edit_work+status['residual_work'],
                         nominal_cached_probes=probes,
                         peak_words=meter.peak,cold_work=baseline['work'],cold_peak=baseline['peak_words'],
                         source_clauses=len(target)))
    # A new raw encoding supplies no edit script. Pay recovery again, including
    # independently renamed local choices, signed literals and row/column shuffles.
    rename_seed = seed+1000
    renamed,_ = prior.prior.rename(total,full,rename_seed)
    raw,_ = base.colors.from_conflicts(total,3,sorted(renamed),rename_seed+293)
    meter = indexed.Meter(limits=LIMIT)
    other = raw_index.RawBlockStream(tuple(map(tuple,raw)),meter)
    fresh_setup = meter.work
    verdict,_ = other.answer(meter)
    if verdict['verdict']!=rows[0]['answer']['verdict']:
        raise AssertionError('fresh independently acquired encoding differs')
    return dict(setup=setup,steps=rows,fresh_reencoding=dict(setup_work=fresh_setup,
                total_work=meter.work,peak_words=meter.peak,verdict=verdict['verdict']),
                total_warm_with_setup=setup['work']+sum(r['work'] for r in rows),
                total_cold=sum(r['cold_work'] for r in rows))


def measure():
    singles,doubles,catalog = edit_catalog()
    graphs,repaired = {},{}
    n = 4
    full = prior.prior.rectangle_edges(prior.original_edges(n,'clique'))
    for depth in (1,2,3):
        n,full = prior.expand(n,full)
        edge = min(full)
        events = [(False,edge,'sat'),(True,edge,'unsat')]*2
        repaired[depth] = run_graph(n,full,events,817100+depth,'unsat')
        size,scopes,(a,b) = interacting_family(depth,singles,doubles)
        events = [(True,a,'sat'),(True,b,'unsat'),(False,a,'sat'),(False,b,'sat'),
                  (True,b,'sat'),(True,a,'unsat')]
        graphs[depth] = run_graph(size,scopes,events,817200+depth,'sat')
    return dict(interacting_additions=graphs,clique_repairs=repaired,local_census=catalog,
                distinguishable_histories=[distinguishable_histories(m) for m in (1,2,4,8)],
                raw=raw_panel(),limits=vars(LIMIT))


if __name__ == '__main__':
    prior.prior.io.write(Path(sys.argv[1]),measure())
