"""Check trace-polynomial identities and evaluate the named slopes on physical inputs."""
from hashlib import sha256
from random import Random

from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from . import cnf_palette_subfield_witness as witness
from .cnf_palette_block_relations import ExteriorColumns
from .measure_cnf_palette_cubic_profiles import CountProducts, digest, first_field, recoding
from .measure_cnf_palette_trace_seed import polynomial_field


def normal_chart(s,period,*,generator=None):
    if s==785:
        modulus = (1<<s)|0x4083
        mul,_ = polynomial_field(s,modulus)
    else:
        modulus,mul = first_field(s)
    if generator is not None:
        if not 0<generator<1<<s:
            raise ValueError('invalid saved normal generator')
        witness.normal_coordinates(generator,period,mul)
        return modulus,mul,cyclic.conjugate_values(generator,period,mul)
    rng = Random(54133+s)
    for _ in range(64):
        x = rng.randrange(1,1<<s)
        theta = 0
        for v in cyclic.conjugate_values(x,s,mul)[::period]:
            theta ^= v
        basis = cyclic.conjugate_values(theta,period,mul)
        if mul(basis[-1],basis[-1])==theta and len(minor.binary_basis(basis))==period:
            return modulus,mul,basis
    raise AssertionError('normal generator search exhausted')


def byte_tables(basis):
    tables = []
    for i in range(0,len(basis),8):
        values = [0]
        for x in basis[i:i+8]:
            values += [a^x for a in values]
        tables.append(values)
    return tables


def expand(v,tables):
    out = 0
    for byte,table in zip(v.to_bytes(len(tables),'little'),tables,strict=True):
        out ^= table[byte]
    return out


def evaluate_labels(s,period,field,supports,slopes,selector,target,labels,*,binary_anf=None):
    """Compare named slopes with either trace cubics or an original physical ANF."""
    if (target is None)==(binary_anf is None):
        raise ValueError('supply exactly one expected function')
    if binary_anf is not None:
        binary_anf = tuple(binary_anf)
    modulus,mul,basis = field
    tables = byte_tables(basis)
    physical = [[expand(v,tables) if v else 0 for v in row] for row in slopes]
    selector = {j:expand(v,tables) for j,v in selector.items()}
    if target is not None:
        target = {key:expand(v,tables) for key,v in target.items()}
    digest_rows = sha256()
    for row in physical:
        digest_rows.update(witness.pack(row,s))
    # Multiply all coefficients at fixed exponent j by X_j(t). Byte lookup
    # computes the unreduced carryless product. Reduce once per named map.
    answers = []
    for label in labels:
        powers = cyclic.conjugate_values(label,s,mul)
        right = [0]*len(slopes)
        for j,x in enumerate(powers):
            table = byte_tables([x<<k for k in range(8)])[0]
            for i,row in enumerate(physical):
                if not row[j]:
                    continue
                product = 0
                for byte in row[j].to_bytes((s+7)//8,'big'):
                    product = (product<<8)^table[byte]
                right[i] ^= product
        value = 0
        for support,y in zip([*supports,(1,)],right,strict=True):
            left = 0
            for j in support:
                left ^= powers[j]
            value ^= mul(left,cyclic.remainder(y,modulus))
        for j,c in selector.items():
            value ^= mul(c,powers[j])
        def trace(v):
            out = 0
            for term in cyclic.conjugate_values(mul(label,v),s,mul):
                out ^= term
            if out not in (0,1):
                raise AssertionError('absolute trace left the binary field')
            return out
        actual = trace(value)
        if binary_anf is None:
            expected = 0
            for (a,b),c in target.items():
                expected ^= mul(c,mul(powers[a],powers[b]))
            expected_bit = trace(expected)
        else:
            expected_bit = sum((label&term)==term for term in binary_anf)%2
        if actual!=expected_bit:
            raise AssertionError('physical trace disagrees on the original input')
        answers.append(actual)
    return digest_rows.hexdigest(),answers


def check_fit(s,period,chart,target,words,field,labels):
    slopes,selector = chart.finish(target,words)
    expected = {(0,a,b):v for (a,b),v in target.items() if v}
    supports = chart.exterior.supports
    if witness.trace_polynomial(s,period,supports,slopes,selector)!=expected:
        raise AssertionError('independent trace expansion differs from the requested polynomial')
    physical_sha,answers = evaluate_labels(s,period,field,supports,slopes,selector,target,labels)
    # X_1 in the spare times X_2 introduces the full-period orbit (0,1,2).
    slopes[-1][2] ^= 1
    corrupted = witness.trace_polynomial(s,period,supports,slopes,selector)
    if {k for k in set(corrupted)|set(expected) if corrupted.get(k,0)!=expected.get(k,0)}!={(0,1,2)}:
        raise AssertionError('single-coefficient corruption did not change precisely the expected orbit')
    return dict(target=[[a,b,hex(v)] for (a,b),v in sorted(target.items())],
                physical_slope_sha256=physical_sha,quadratic_selector_sha256=digest(sorted(selector.items())),
                selector_trace_terms=len(selector),coordinate_sha256=sha256(witness.pack(words,period)).hexdigest(),
                checked_trace_orbits=len(chart.layout.orbits),physical_label_bits=answers,
                corrupted_slope_detected=True)


def composition_control(s,period,chart,targets,seeds,field,labels,*,control_keys=None):
    try:
        templates = witness.OrbitTemplates(period,targets,require_private=True)
    except ValueError as exc:
        return dict(unresolved=str(exc))
    rng = Random(54611+s)
    observed = {}
    leaves = []
    chain = [0]*len(targets)
    for _ in range(127):
        i,h = rng.randrange(len(targets)),rng.randrange(period)
        leaf = [0]*len(targets)
        leaf[i] = 1<<h
        leaves.append(leaf)
        chain[i] ^= 1<<h
        for key,v in targets[i].items():
            observed[key] = observed.get(key,0)^minor.rotate(v,h,period)
    depth = 0
    while len(leaves)>1:
        if len(leaves)%2:
            leaves.append([0]*len(targets))
        leaves = [[a^b for a,b in zip(u,v)] for u,v in zip(leaves[::2],leaves[1::2])]
        depth += 1
    recovered = templates.recognize(observed)
    if recovered!=chain or recovered!=leaves[0]:
        raise AssertionError('withheld shift weights were not recovered')
    words = templates.compose(recovered,seeds)
    result = check_fit(s,period,chart,observed,words,field,labels)
    anchors = {key for key,inv in templates.anchors}
    nonanchor = next(k for k in observed if k not in anchors)
    unused = next(row[:2] for row in chart.layout.orbits if row[:2] not in observed)
    if control_keys is not None:
        nonanchor,unused = control_keys
        if nonanchor in anchors or nonanchor not in observed or unused in observed:
            raise AssertionError('invalid saved negative controls')
    for key in (nonanchor,unused):
        corrupted = dict(observed)
        corrupted[key] = corrupted.get(key,0)^1
        if templates.recognize(corrupted) is not None:
            raise AssertionError('accepted a changed coefficient outside the generated family')
    # Present coefficient vectors in an unknown invertible binary recoding.
    # The recognizer receives the transported multiplication law and a normal generator.
    forward,back = recoding(s,54617+s)
    tables = byte_tables(field[2])
    def present(t):
        return {k:forward(expand(v,tables)) for k,v in t.items()}
    law = CountProducts(lambda a,b:forward(field[1](back(a),back(b))))
    convert = witness.normal_coordinates(forward(field[2][0]),period,law)
    hidden = witness.OrbitTemplates(period,[convert(present(t)) for t in targets])
    if hidden.recognize(convert(present(observed)))!=recovered:
        raise AssertionError('withheld multipliers changed under binary recoding')
    if hidden.recognize(convert(present(corrupted))) is not None:
        raise AssertionError('binary recoding erased the unused-orbit control')
    table_count = (period+7)//8
    entries = sum(1<<min(8,period-i) for i in range(0,period,8))
    return dict(leaves=127,chain_depth=126,tree_depth=depth,anchors=[list(k) for k,_ in templates.anchors],
                independent_bits=period*len(targets),weights=list(map(hex,recovered)),
                recognition_ring_products=len(templates.anchors)+sum(map(len,templates.templates)),
                composition_table_entries=len(templates.templates)*entries,
                composition_table_lookups=len(words)*table_count*len(templates.templates),
                hidden_basis_field_products=law.calls,hidden_basis_shears=3*s,
                added_border_applications=0,nonanchor_control=nonanchor,unused_orbit_control=unused,
                checked=result)


def verify_saved():
    import json
    from zipfile import ZipFile
    from . import measure_cnf_palette_wide_witness as driver

    expected = json.loads((driver.RESULTS/'width-785-witness.json').read_text())
    s,period = expected['width'],expected['period']
    rank_ledger = json.loads((driver.RESULTS/'width-785.json').read_text())
    chart = witness.SubfieldChart(ExteriorColumns(s,rank_ledger['supports']),period)
    targets = [{(a,b):int(v,16) for a,b,v in record['target']} for record in expected['checks']]
    field = normal_chart(s,period,generator=int(expected['coefficient_normal_generator'],16))
    labels = [int(v,16) for v in expected['physical_labels']]
    if hex(field[0])!=expected['field_modulus'] or hex(field[2][0])!=expected['coefficient_normal_generator']:
        raise AssertionError('saved physical chart mismatch')
    seeds = []
    size = (period+7)//8
    with ZipFile(driver.WITNESSES) as archive:
        for i,(target,record) in enumerate(zip(targets,expected['checks'],strict=True)):
            data = archive.read(f'target-{i}.bin')
            if len(data)!=len(chart.exterior.products)*size or sha256(data).hexdigest()!=record['coordinate_sha256']:
                raise AssertionError('stored coordinate witness mismatch')
            words = [int.from_bytes(data[j:j+size],'little') for j in range(0,len(data),size)]
            if check_fit(s,period,chart,target,words,field,labels)!=record:
                raise AssertionError('stored witness failed physical replay')
            seeds.append(words)
    keys = [tuple(expected['composition'][key]) for key in ('nonanchor_control','unused_orbit_control')]
    control = composition_control(s,period,chart,targets,seeds,field,labels,control_keys=keys)
    if json.loads(json.dumps(control))!=expected['composition']:
        raise AssertionError('stored witnesses failed the independent composition check')


if __name__ == '__main__':
    verify_saved()
    print('Both width-785 witnesses and the withheld composition passed physical replay.')
