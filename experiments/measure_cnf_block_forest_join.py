"""Matched raw-CNF tests for forest messages, cyclic cores and occurrence-copy controls."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
from random import Random
from time import process_time

from experiments.claude_clause_overlap import baseline
from experiments.claude_nested_refutations import refute
from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_binary_block_projection import projected_block_join
from experiments.cnf_block_forest_join import bridge_message_join, bridge_portfolio
from experiments.cnf_horn_boundary_hull import pinned_model
from experiments.cnf_propagated_weights import propagated_weights
from experiments.cnf_repairable_binary_core import recover_binary
from experiments.cnf_residual_dag import holds, normalize
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_binary_block_projection import CPU_BUDGET
from experiments.measure_cnf_horn_boundary_hull import oracle, spoiled_copy
from experiments.verify_cnf_frontier_certificates import CERTIFICATES, REPORT, rup_check


def equal(a, b):
    return [(-a,b),(a,-b)]


def star(width, degree, satisfiable):
    # The leaf parity sum fixes y. A single bridge y OR x carries its effect.
    raw = [tuple(-x for x in range(1,width+1))]
    last = width
    for i in range(width):
        y = last+1
        if degree == 0:
            raw.extend(((y if satisfiable and i==0 else -y,), (i+1, y)))
            last = y
            continue
        edges = list(combinations(range(degree+1),2))
        variables = {edge:y+j+1 for j,edge in enumerate(edges)}
        last = y+len(edges)
        for v in range(degree+1):
            incident = [e for edge,e in variables.items() if v in edge]
            if v==0:
                incident.append(y)
            raw.extend(parity(incident, int(v==1 and i==0 and satisfiable)))
        raw.append((i+1, y))
    return raw


def path(length, closed, conflict):
    raw = []
    for i in range(length):
        left, right, side, leaf = range(4*i+1,4*i+5)
        raw.extend(parity((left, right, side), int(i==0 and conflict)))
        raw.extend(((leaf,),(-leaf,-side)))
        if i+1<length:
            raw.extend(equal(right,right+3))
    if closed:
        raw.extend(equal(4*length-2,1))
    else:
        raw.extend(((-1,),(-(4*length-2),)))
    return raw


def ladder(length, conflict):
    # Arbitrarily many cycles. Every cyclic edge of a block uses its first bit.
    raw = []
    for i in range(2*length):
        x,y,z,leaf_y,leaf_z = range(5*i+1,5*i+6)
        raw.extend(parity((x,y,z),0))
        raw.extend(((-leaf_z,), (leaf_z,-z), (leaf_y,y)))
        if i%length+1<length:
            raw.extend(equal(x,x+5))
        if i<length:
            other = x+5*length
            raw.extend(equal(x,-other if conflict and i==0 else other))
    return raw


def irregular(seed):
    rng = Random(seed)
    size = rng.randrange(4,12)
    root = []
    endpoints = []
    for i in range(size):
        vs = tuple(range(4*i+1,4*i+5))
        endpoints.append(vs)
        mode = rng.randrange(3)
        if mode == 0:
            root.extend(parity(vs, rng.randrange(2)))
        else:
            c = tuple(v*rng.choice((-1,1)) for v in vs)
            root.append(c)
            if mode == 2:
                root.append((-c[0],c[2]))
        if rng.randrange(3)==0:
            root.append((rng.choice(vs)*rng.choice((-1,1)),))
        if i:
            a = rng.choice(endpoints[rng.randrange(i)])
            b = rng.choice(vs)
            # Includes single clauses, equivalences, forced values and empty relations.
            signed = list(product((a,-a),(b,-b)))
            root.extend(rng.sample(signed,rng.choice((1,1,1,2,2,3,4))))
    return root


def trial(raw, seed, *, expected=None, probe=False):
    source, _ = presentation(raw, seed)
    truth = oracle(source)
    if expected is not None:
        assert truth == expected
    result = dict(seed=seed, sat=truth, variables=len({abs(l) for c in source for l in c}),
                  clauses=len(source), root_recognized=baseline(source)[0], arms={})
    for mode in ('previous','forest','core','weights'):
        work = Counter()
        start = process_time()
        if mode == 'previous':
            answer, model = projected_block_join(source,work,recovery=recover_binary,horn_hulls=True)
        elif mode == 'weights':
            model = propagated_weights(source, work)
            answer = True if model is not None else None
        else:
            answer, model = bridge_message_join(source,work,core_width=0 if mode=='forest' else 2)
        within = process_time()-start <= CPU_BUDGET
        assert answer is None or answer == truth
        if answer:
            assert holds(source,model) and model.keys()=={abs(l) for c in source for l in c}
        result['arms'][mode] = dict(answer=answer, within_budget=within, work=work)
    if probe:
        cnf,_ = normalize(source)
        work = Counter()
        start = process_time()
        found, proof = refute(cnf,2,work)
        if found:
            assert not truth and rup_check(cnf,proof)
        result['depth_two'] = dict(refuted=found, within_budget=process_time()-start<=CPU_BUDGET, work=work)
    return result


def census():
    counts = Counter()
    patterns = list(product((1,-1),(2,-2),(3,-3)))
    for mask in range(256):
        seed = [c for i,c in enumerate(patterns) if mask & (1<<i)]
        sat = any(holds(seed,dict(enumerate(bits,1))) for bits in product((False,True),repeat=3))
        for mode, raw in (('prior_spoiled',spoiled_copy(seed)),
                          ('core_hard',spoiled_copy([*seed,*seed, (4,5,6), (4,5,6)]))):
            a, model = bridge_message_join(raw,Counter())
            if a is not None:
                assert a==sat and (not a or holds(raw,model))
            assert oracle(raw)==sat
            if mode=='core_hard':
                assert a is None
                assert projected_block_join(raw,Counter(),recovery=recover_binary,horn_hulls=True)[0] is None
            counts[f'{mode}_{"sat" if sat else "unsat"}_{"unknown" if a is None else "decided"}'] += 1
    return counts


def separator_messages():
    # Each choice of forbidden triples differs on a weight-three pin assignment.
    triples = list(combinations(range(1,6),3))
    signatures = set()
    work = Counter()
    for mask in range(1 << len(triples)):
        cnf = tuple(tuple(-v for v in group) for i,group in enumerate(triples) if mask & (1<<i))
        denied = 0
        for i, true in enumerate(triples):
            pins = tuple(v if v in true else -v for v in range(1,6))
            if pinned_model(cnf, frozenset(), pins, work) is None:
                denied |= 1<<i
        assert denied == mask
        signatures.add(denied)
    return dict(ports=5, distinguishable=len(signatures), work=work)


def archive():
    data = REPORT.read_bytes()
    cert = json.loads(CERTIFICATES.read_bytes())
    previous = Path('experiments/results/cnf-horn-boundary-hull/summary.json')
    prior = json.loads(previous.read_bytes())['archive']
    assert sha256(data).hexdigest()==cert['archive_sha256']==prior['archive_sha256']
    truth = {r['case']: 'true_labels' in r for r in cert['sources']}
    cases=json.loads(data)['cases']
    records=[]
    for old in prior['records']:
        i=old['case']
        work=Counter()
        start=process_time()
        answer, model=bridge_message_join(cases[i]['source'],work)
        within=process_time()-start<=CPU_BUDGET
        assert answer is None or answer==truth[i]
        if answer:
            assert holds(cases[i]['source'],model)
        combined_work=Counter()
        start=process_time()
        combined, witness=bridge_portfolio(cases[i]['source'],combined_work)
        combined_within=process_time()-start<=CPU_BUDGET
        expected = answer if answer is not None else old['mixed']['answer']
        assert combined == expected
        if combined:
            assert holds(cases[i]['source'],witness)
        records.append(dict(case=i,previous=old['mixed']['answer'],answer=answer,within_budget=within,work=work,
                            union_answer=combined,union_within_budget=combined_within,union_work=combined_work))
    assert len(records)==len(truth)==87
    return dict(archive_sha256=cert['archive_sha256'],previous_sha256=sha256(previous.read_bytes()).hexdigest(),
                records=records)


def run():
    stars, paths, ladders, random_trees = [], [], [], []
    for w,k in ((3,0),(8,0),(3,3),(8,3),(3,4),(3,5)):
        for sat in (True,False):
            raw = star(w,k,sat)
            for seed in (None,42,917):
                row=trial(raw,seed,expected=sat,probe=w==3 and k==4 and not sat and seed is None)
                assert row['arms']['forest']['answer']==sat and row['arms']['core']['answer']==sat
                if not sat:
                    assert row['arms']['previous']['answer'] is None
                    if 'depth_two' in row:
                        assert not row['depth_two']['refuted']
                stars.append(dict(width=w, degree=k, **row))
    for length in (4,12,32):
        for closed, conflict in product((False,True),repeat=2):
            raw=path(length,closed,conflict)
            for seed in (None,42,917):
                row=trial(raw,seed,expected=not conflict)
                assert row['arms']['core']['answer']==(not conflict)
                assert (row['arms']['forest']['answer'] is None)==closed
                paths.append(dict(length=length, closed=closed, **row))
    for length in (3,12,32):
        for conflict in (False,True):
            for seed in (None,917):
                row=trial(ladder(length,conflict),seed,expected=not conflict)
                a=row['arms']['core']
                assert a['answer']==(not conflict) and a['work']['peak_core_ports']==1
                assert a['work']['core_endpoint_pairs']-a['work']['core_blocks']+1==length-1
                ladders.append(dict(length=length, **row))
    for i in range(15):
        for seed in (None,917):
            row=trial(irregular(i),seed)
            assert row['arms']['forest']['answer']==row['sat']
            random_trees.append(dict(generator=i,**row))
    return dict(cpu_budget_per_arm=CPU_BUDGET, stars=stars, paths=paths, ladders=ladders,
                irregular=random_trees, occurrence_copy=census(), separator=separator_messages(), archive=archive())


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=1))
