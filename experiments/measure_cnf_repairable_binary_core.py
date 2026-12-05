"""Measure checked binary consequence discovery and private model repair separately."""
from collections import Counter
from functools import partial
from hashlib import sha256
from itertools import combinations, product
import json
from math import isqrt
from pathlib import Path
from random import Random
from time import process_time

from experiments.cnf_affine_boundary_panel import parity
from experiments.claude_clause_overlap import baseline
from experiments.claude_nested_refutations import refute
from experiments.cnf_binary_block_join import partition_blocks, solve_outer
from experiments.cnf_binary_block_projection import fold_to_binary, projected_block_join
from experiments.cnf_repairable_binary_core import recover_binary
from experiments.cnf_residual_dag import holds, normalize
from experiments.cnf_weight_hint_families import formula
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_binary_block_projection import CPU_BUDGET, protected_colors
from experiments.verify_cnf_frontier_certificates import REPORT

MODES = {
    'previous': None,
    'consequences_only': partial(recover_binary, peel=False),
    'repair_units': partial(recover_binary, kernel='units'),
    'repair_binary': partial(recover_binary, kernel='binary'),
    'repair_binary_affine': recover_binary,
}


def mask(variables, kind):
    if kind == 'path':
        return [(variables[0],), *((-a,b) for a,b in zip(variables, variables[1:])), (-variables[-1],)]
    if kind == 'odd':
        edges = zip(variables, variables[1:] + variables[:1])
        return [c for a,b in edges for c in ((a,b),(-a,-b))]
    if kind == 'fano':
        lines = [(variables[i-1],variables[j-1],variables[(i^j)-1])
                 for i,j in combinations(range(1,8), 2) if j < (i^j)]
        return [clause for line in lines for clause in (line,tuple(-l for l in line))]
    if kind != 'charge':
        raise ValueError('Unknown guard family')
    vertices = (1+isqrt(1+8*len(variables)))//2
    edge_id = dict(zip(combinations(range(vertices), 2), variables, strict=True))
    return [tuple(c) for i in range(vertices) for c in
            parity([v for e,v in edge_id.items() if i in e], int(i==0))]


def decorated_cycle(size, width, length, kind, layout):
    raw, descriptions, start = [], [], 1
    for _ in range(size):
        bank = list(range(start, start+2*width))
        selector = start+2*width
        guards = list(range(selector+1, selector+length+1))
        start = guards[-1]+1
        tail = mask(guards, kind)
        for j,v in enumerate(bank):
            d = (selector if j < width else -selector, v)
            raw.extend(d+c for c in tail)
        gates = []
        if layout != 'none':
            level = bank[:width]
            while len(level)>1:
                outputs = []
                count = 1 if layout == 'chain' else len(level)//2
                for j in range(count):
                    a,b = level[2*j:2*j+2]
                    raw.extend(parity((a,b,start), 0))
                    gates.append((a,b,start))
                    outputs.append(start)
                    start += 1
                level = outputs + level[2*count:]
        descriptions.append(dict(bank=bank, selector=selector, gates=gates))
    for i, block in enumerate(descriptions):
        raw.extend((-a,-b) for a,b in zip(block['bank'], descriptions[(i+1)%size]['bank']))
    return raw, descriptions


def trial(raw, seed, expected=None):
    import z3
    source, _ = presentation(raw, seed)
    x = {abs(l): z3.Bool(f'x{abs(l)}') for c in source for l in c}
    oracle = z3.Solver()
    oracle.add(formula(source, x))
    verdict = oracle.check()
    assert verdict in (z3.sat, z3.unsat)
    sat = verdict == z3.sat
    if expected is not None:
        assert sat == expected
    cnf, _ = normalize(source)
    wide = {frozenset(c) for c in cnf if len(c)>2}
    pairs = sum(((c-{l}) | {-l}) in wide for c in wide for l in c if l>0)
    arms = {}
    for mode, recover in MODES.items():
        work = Counter()
        start = process_time()
        answer, model = projected_block_join(source, work, recovery=recover)
        assert answer is None or answer == sat
        if answer:
            assert set(model)==set(x) and holds(source,model)
        arms[mode] = dict(answer=answer, within_cpu_budget=process_time()-start<=CPU_BUDGET,
                          work=work)
    return dict(seed=seed, sat=sat, variables=len(x), clauses=len(source), arms=arms,
                wide_sibling_pairs=pairs, seven_roots=baseline(source)[0])


def pinned_repairs(width, length, kind, layout, seed):
    raw, desc = decorated_cycle(3, width, length, kind, layout)
    raw, mapping = presentation(raw, seed)
    cnf, labels = normalize(raw)
    ids = {v:i for i,v in enumerate(labels, 1)}
    def lit(v):
        return ids[abs(mapping[v])] * (1 if mapping[v]>0 else -1)
    bank = list(map(lit, desc[0]['bank']))
    work = Counter()
    owner, _, internal, ports, _ = partition_blocks(cnf, labels, work)
    i = owner[abs(bank[0])]
    assert ports[i] == set(map(abs, bank))
    assert fold_to_binary(internal[i], Counter()) is None
    recovered = recover_binary(internal[i], ports[i], work)
    assert recovered is not None
    core, repairs = recovered
    checked = accepted = flips = 0
    for bits in product((False, True), repeat=len(bank)):
        pins = tuple((v if b else -v,) for v,b in zip(bank,bits))
        model = solve_outer(core+pins, work)
        valid = all(bits[:width]) or all(bits[width:])
        assert (model is not None) == valid
        if valid:
            for c, pivot in reversed(repairs):
                if not holds([c], model):
                    model[abs(pivot)] = pivot > 0
                    flips += 1
            assert holds(internal[i],model) and holds(pins,model)
            for a,b,z in desc[0]['gates']:
                va,vb,vz = (model.get(abs(lit(v)),False) == (lit(v)>0) for v in (a,b,z))
                assert vz == (va != vb)
            accepted += 1
        checked += 1
    return dict(width=width, length=length, kind=kind, layout=layout, seed=seed, checked=checked,
                extended=accepted, private_flips=flips)


def irregular(seed):
    """Two irregular binary cores with mixed truth-table gates and fan-out."""
    rng = Random(seed)
    width = 4+seed%5
    raw, backbone, banks = [], [], []
    start = 1
    for side in range(2):
        bank = list(range(start,start+width))
        banks.append(bank)
        guards = list(range(start+width,start+width+3))
        start = guards[-1]+1
        conditions = mask(guards,'odd' if side else 'path')
        for j in range(width):
            v = bank[j]
            w = rng.choice([l for l in bank if l!=v])
            d = (v*rng.choice((-1,1)), w*rng.choice((-1,1)))
            backbone.append(d)
            raw.extend(d+c for c in conditions)
        available = bank.copy()
        for j in range(width+1):
            # Reuse the first output in multiple downstream definitions.
            a = available[width] if j in (1,2) else rng.choice(available)
            b = rng.choice([v for v in available if v!=a])
            table = rng.choice((0b0110, 0b1000, 0b1110, 0b1001, 0b1011))
            for u,v in product((0,1), repeat=2):
                out = (table >> (2*u+v)) & 1
                raw.append((-a if u else a,-b if v else b,start if out else -start))
            available.append(start)
            start += 1
    for a,b in zip(*banks):
        bridge = (a*rng.choice((-1,1)), b*rng.choice((-1,1)))
        raw.append(bridge)
        backbone.append(bridge)
    expected = solve_outer(backbone,Counter()) is not None
    return raw, expected


def promise_controls():
    # The boundary is always TRUE or (x OR y), even when the seed is hard.
    possible = [(sign*i,) for i in (3,4) for sign in (-1,1)]
    possible.extend(product((3,-3),(4,-4)))
    counts = Counter()
    for subset in range(256):
        seed = [c for i,c in enumerate(possible) if subset & (1<<i)]
        guarded = [(1,2,*c) for c in seed]
        sat = any(holds(seed,{3:a,4:b}) for a,b in product((False,True),repeat=2))
        for x,y in product((False,True),repeat=2):
            feasible = any(holds(guarded, {1:x,2:y,3:a,4:b}) for a,b in product((False,True),repeat=2))
            assert feasible == (sat or x or y)
            counts['boundary_trials'] += 1
        counts['true_interface' if sat else 'binary_clause_interface'] += 1
    return counts


def path_proofs():
    rows = []
    for h in (2, 8, 32, 128):
        clauses = mask(list(range(3,h+3)), 'path')
        # Independently check that each input clause is needed under the two pins.
        for j in range(len(clauses)):
            remainder = clauses[:j]+clauses[j+1:]
            model = solve_outer(remainder,Counter())
            assert model is not None and holds(remainder,model)
        layer = [set((1,2,*c)) for c in clauses]
        steps = rounds = 0
        while len(layer)>1:
            next_layer = []
            for a,b in zip(layer[::2],layer[1::2]):
                pivot, = (l for l in a if -l in b)
                next_layer.append((a-{pivot}) | (b-{-pivot}))
                steps += 1
            if len(layer)%2:
                next_layer.append(layer[-1])
            layer = next_layer
            rounds += 1
        assert layer==[{1,2}] and steps==h and rounds==h.bit_length()
        rows.append(dict(guard_bits=h, needed_clauses=h+1, resolution_steps=steps, depth=rounds))
    return rows


def archive():
    data = REPORT.read_bytes()
    report = json.loads(data)
    baseline = Path('experiments/results/cnf-binary-block-projection/summary.json')
    prior = json.loads(baseline.read_bytes())['archive']
    assert prior['sha256']==sha256(data).hexdigest()
    rows = []
    for r in prior['records']:
        cnf = report['cases'][r['case']]['source']
        work = Counter()
        start = process_time()
        answer, model = projected_block_join(cnf,work,recovery=recover_binary)
        assert answer is None or answer==r['archived_answer']
        if model is not None:
            assert holds(cnf,model)
        old = r['hybrid']['answer']
        assert old is None or old==answer
        rows.append(dict(case=r['case'], previous=old, answer=answer, work=work,
                         within_cpu_budget=process_time()-start<=CPU_BUDGET))
    assert len(rows)==87
    return dict(archive_sha256=prior['sha256'], baseline_sha256=sha256(baseline.read_bytes()).hexdigest(),
                records=rows)


def measure():
    rows = []
    for size, width, length, kind, layout in (
            (3,2,2,'path','none'), (4,2,3,'odd','none'),
            (3,3,2,'path','chain'), (4,3,9,'path','chain'),
            (3,3,3,'odd','balanced'), (4,3,9,'odd','balanced'),
            (5,8,3,'path','balanced'), (6,8,3,'path','chain'),
            (7,2,15,'odd','chain'), (8,2,15,'odd','chain'),
            (3,3,6,'charge','chain'), (4,3,6,'charge','chain'),
            (3,2,15,'charge','balanced'), (4,2,15,'charge','balanced'),
            (3,3,7,'fano','balanced'), (4,3,7,'fano','balanced')):
        raw, _ = decorated_cycle(size,width,length,kind,layout)
        for seed in (None,42,917):
            row = trial(raw, seed, size%2 == 0)
            assert row['wide_sibling_pairs']==0
            a = row['arms']
            assert a['previous']['answer'] is None
            assert (a['consequences_only']['answer'] is not None) == (layout=='none')
            assert (a['repair_units']['answer'] is not None) == (kind=='path')
            assert (a['repair_binary']['answer'] is not None) == (kind in ('path','odd'))
            assert (a['repair_binary_affine']['answer'] is not None) == (kind!='fano')
            if size==3 and length==15 and kind=='charge' and seed is None:
                work = Counter()
                assert not refute(normalize(raw)[0],2,work)[0]
                row['nested_refutation_control'] = work
            rows.append(dict(size=size, width=width, length=length, kind=kind, layout=layout, **row))
    colors = []
    for size,depth in ((3,0),(4,0),(3,5),(4,5)):
        for seed in (None,42,917):
            row = trial(protected_colors(size,depth), seed, size==3)
            assert all(a['answer'] is None for a in row['arms'].values())
            colors.append(dict(clique=size, depth=depth, **row))
    pins = [pinned_repairs(w,h,k,f,s) for w,h,k,f in (
        (2,2,'path','chain'),(3,3,'odd','balanced'),(4,5,'odd','chain'),(4,6,'charge','balanced'))
            for s in (None,42,917)]
    random_cores = []
    for i in range(12):
        raw, expected = irregular(i)
        for seed in (None, 42):
            row = trial(raw,seed,expected)
            assert row['arms']['repair_binary_affine']['answer'] is expected
            random_cores.append(dict(generator_seed=i, **row))
    return dict(cpu_budget_per_arm=CPU_BUDGET, cycles=rows, colors=colors, pinned=pins,
                irregular=random_cores, promise=promise_controls(), paths=path_proofs(), archive=archive())


if __name__ == '__main__':
    print(json.dumps(measure(), sort_keys=True, indent=1))
