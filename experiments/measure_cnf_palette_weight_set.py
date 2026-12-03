"""Census of anonymous weight-set corrections, read-once widths and signed SAT costs."""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random

from . import cnf_palette_weight_set as weight_set
from . import measure_cnf_palette_count_layer as single

base = single.base
SCHEMES = ('explicit','count-layer','weight-set')
SIGNED = [(3,3),(4,3),(4,6),(4,17),(4,0),(5,9),(5,6),(5,33),
          (5,'changed center'),(5,'changed output'),(5,'asymmetric edit'),(4,'one row')]


def fixture(k, kind, seed):
    special = {'changed center':12,'changed output':3,'asymmetric edit':9,'one row':3}
    profile = special.get(kind, kind)
    def correction(x, data):
        value = (profile >> x.bit_count()) & 1
        if kind == 'one row':
            return value ^ (not any(data))
        if kind in ('changed center','changed output','asymmetric edit'):
            return value ^ (x == 1)
        return value
    return scopes_from_correction(k, seed, correction)


def scopes_from_correction(k, seed, correction):
    rng = Random(seed)
    labels = rng.sample(range(4*(k+1)),4*(k+1))
    rows = []
    for data in product(range(4),repeat=k):
        x = sum((digit//2) << i for i,digit in enumerate(data))
        low = sum(digit%2 for digit in data)%2
        y = 2*(x.bit_count()%2) + (low ^ correction(x, data))
        rows.append(tuple(sorted(labels[4*i+v] for i,v in enumerate((*data,y)))))
    rng.shuffle(rows)
    return rows,labels


def signed_fixture(b,kind,seed,make_scopes=fixture):
    rows,labels = make_scopes(b-1,kind,seed)
    raw,choices = base.encode_signed_scopes(4*b,rows,Random(2356231+seed))
    return raw,[choices[v] for v in labels]


def direct(k,kind,seed):
    rows,labels = fixture(k,kind,seed)
    run = single.meter()
    result = weight_set.recover(rows,k+1,run)
    if result is None:
        raise AssertionError(('missed genuine weight set',k,kind))
    names,law = result
    digits = {v:divmod(i,4) for i,v in enumerate(names)}
    for edge in rows:
        value = [None]*(k+1)
        for v in edge:
            i,digit = digits[v]
            value[i] = digit
        w = sum(d//2 for d in value[:-1])
        expected_low = (law.weights >> w) & 1
        if sum(d//2 for d in value)%2 or sum(d%2 for d in value)%2 != expected_low:
            raise AssertionError('descriptor changed a source row')
    return dict(inputs=k,profile=kind,seed=seed,weights=law.weights,work=run.work,peak=run.peak,
                planted_output=set(names[-4:])==set(labels[-4:]))


def affine_normalize(truth, k, forms):
    offset = truth & 1
    slope = sum((((truth >> (1<<i)) & 1) ^ offset) << i for i in range(k))
    return truth ^ forms[slope] ^ (((1 << (1<<k))-1) if offset else 0)


def orbit_census(k):
    """Reference orbit enumeration on the parity plane, independent of signed swaps."""
    n = 1 << k
    forms = [sum(((x&s).bit_count()%2)<<x for x in range(n)) for s in range(n)]
    plane = [x | ((x.bit_count()%2)<<k) for x in range(n)]
    index = {}
    types = {}
    for profile in range(2*n):
        for omitted in range(k+1):
            keep = (2*n-1) ^ (1<<omitted)
            for center in plane:
                truth = sum(((profile >> ((x^center)&keep).bit_count()) & 1) << j
                            for j,x in enumerate(plane))
                norm = affine_normalize(truth,k,forms)
                index[norm] = index.get(norm,0) | (1 << omitted)
                types.setdefault(norm,set()).add(profile)
    # Each normalized truth determines all equivalent centered profiles.
    classes = {tuple(sorted(profiles)) for profiles in types.values()}
    if sum(map(len,classes)) != 2*n or len(classes) != (2**(k-1)+2**(k//2))//2:
        raise AssertionError(('type formula disagrees with orbit census',k))
    representative = {p:min(c) for c in classes for p in c}
    for profile in range(2*n):
        table = [(profile >> x.bit_count()) & 1 for x in range(n)]
        found = list(weight_set.descriptions(table,k,single.meter()))
        delta = [table[(1<<i)-1] ^ table[(1<<(i+1))-1] for i in range(k)]
        interchangeable = any(len(set(delta[p::2])) <= 1 for p in (0,1))
        expected = set(range(k+1)) if interchangeable else {k}
        if {d[0] for d in found} != expected or {d[2] for d in found} != {representative[profile]}:
            raise AssertionError(('role or profile mismatch',k,profile))
    if k <= 4:
        for truth in range(1<<n):
            table = [(truth>>i)&1 for i in range(n)]
            roles = sum(1<<d[0] for d in weight_set.descriptions(table,k,single.meter()))
            if roles != index.get(affine_normalize(truth,k,forms),0):
                raise AssertionError(('wrong acceptance or output choices',k,truth))
    return dict(inputs=k,types=len(classes),class_sizes=dict(Counter(map(len,classes))),
                named_tables=len(index)*2*n,all_tables_tested=(1<<n) if k<=4 else 0)


def de_bruijn_profile(k):
    """Integrate a prefix of a binary de Bruijn cycle for the weight differences."""
    length = (k-1).bit_length()
    mask = (1 << (length-1))-1
    # Hierholzer's traversal records the edge labels in reverse circuit order.
    used = [0]*(mask+1)
    stack = [(0,None)]
    labels = []
    while stack:
        node,bit = stack[-1]
        if used[node] < 2:
            label = used[node]
            used[node] += 1
            stack.append((((node<<1)|label)&mask,label))
        else:
            stack.pop()
            if bit is not None:
                labels.append(bit)
    cycle = list(reversed(labels))
    wrapped = cycle + cycle[:length-1]
    if len({tuple(wrapped[j:j+length]) for j in range(len(cycle))}) != 1 << length:
        raise AssertionError('failed de Bruijn cycle')
    value = weights = 0
    for i,delta in enumerate(cycle[:k],1):
        value ^= delta
        weights |= value << i
    return weights


def widths(k, mask):
    sizes = [0]
    for s in range(1,k):
        window = (1 << (k-s+1))-1
        states = set()
        for w in range(s+1):
            word = (mask >> w) & window
            states.add((w%2,word ^ (window if word&1 else 0)))
        sizes.append(2*len(states))
    sizes.append(0)
    best = [0,sizes[1]]
    balanced = best.copy()
    for s in range(2,k+1):
        best.append(min(max(sizes[s],best[i],best[s-i]) for i in range(1,s)))
        balanced.append(max(sizes[s],balanced[s//2],balanced[s-s//2]))
    return dict(inputs=k,optimal=best[k],chain=max(sizes),balanced=balanced[k])


def measure():
    cases = []
    for i,(k,kind) in enumerate(SIGNED):
        case = base.signed_panel(k+1,kind,712490+i,fixture=signed_fixture,schemes=SCHEMES)
        rules = case['routes']['weight-set']['rules']
        if rules != ([] if kind in ('asymmetric edit','one row') else ['WeightSet']):
            raise AssertionError((k,kind,rules))
        cases.append(dict(case, profile=kind))
    hidden = [direct(k,p,seed) for k in (3,4,5,6) for p in
              (0,3,6,(1<<k)|1,de_bruijn_profile(k)) for seed in range(68421,68425)]
    resources = []
    for k in (8,16,32,64,128,256):
        periodic = sum(int(w%4>=2)<<w for w in range(k+1))
        for name,mask in [('period four',periodic),('de Bruijn differences',de_bruijn_profile(k))]:
            row = widths(k,mask)
            if name == 'de Bruijn differences' and row['optimal'] < k-(k-1).bit_length()+2:
                raise AssertionError('growing width bound failed')
            resources.append(dict(row,family=name))
    return dict(signed=cases,hidden=hidden,widths=resources,
                raw_limit=single.raw_limit(signed_fixture,9,SCHEMES),
                census=[orbit_census(k) for k in range(2,7)],
                limits=dict(work=single.earlier.prior.prior.LIMIT.work,
                            storage=single.earlier.prior.prior.LIMIT.storage))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--timings',action='store_true')
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    if args.timings:
        data = [base.raw_timings(k+1,p,712490+SIGNED.index((k,p)),fixture=signed_fixture,
                                 schemes=SCHEMES) for k,p in [(4,6),(5,9),(5,'asymmetric edit')]]
    else:
        data = measure()
    base.write(args.destination,data)
