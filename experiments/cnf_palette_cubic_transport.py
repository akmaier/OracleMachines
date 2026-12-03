"""Recognize equivalent essential cubic tensors and transfer a verified orbit cover."""
from collections import Counter

from . import cnf_palette_cubic_symmetry as symmetry
from .cnf_palette_cubic_core import parity, set_bits

indexed = symmetry.indexed


def contraction_rows(law,meter):
    """T(e_i,e_j,-) on coordinate directions of the essential core."""
    r = len(law.forms)
    rows = [[0]*r for _ in range(r)]
    meter.visit('build_transfer_tensor', len(law.triples)*32+r*r)
    for term in law.triples:
        for a in set_bits(term):
            for b in set_bits(term ^ a):
                rows[a.bit_length()-1][b.bit_length()-1] ^= term ^ a ^ b
    return rows


def contraction_table(law,meter):
    """T(a,b,-) for every pair of core directions, with the radical size for each a."""
    r = len(law.forms)
    n = 1 << r
    rows = contraction_rows(law,meter)
    basis = []
    meter.visit('tabulate_transfer_tensor', (n+r)*n*(4+(r+63)//64))
    for row in rows:
        values = [0]
        for c in row:
            values += [v ^ c for v in values]
        basis.append(values)
    table = [[0]*n]
    for a in range(1,n):
        b = a & -a
        table.append([x ^ y for x,y in zip(table[a ^ b],basis[b.bit_length()-1])])
    colors = [row.count(0) for row in table]
    return table,colors


def tensor_map(source,target,meter):
    """Find a linear pushforward preserving the cubic top, with both bases withheld."""
    r = len(source.forms)
    if r!=len(target.forms):
        return None
    n = 1 << r
    words = (r+63)//64
    meter.visit('prepare_tensor_transfer',r+4)
    with indexed.workspace(meter):
        length = len(source.triples)+len(target.triples)
        meter.reserve(length*(words+3)+4)
        meter.visit('compare_cubic_tops', length*(words+4)+3*r)
        if set(source.triples)==set(target.triples):
            return sum(1 << (i*r+i) for i in range(r))
        meter.reserve((2*n+8*r+24)*n*(1+words)+r*r*12)
        src,sc = contraction_table(source,meter)
        dst,dc = contraction_table(target,meter)
        meter.visit('partition_transfer_directions', 8*n)
        if Counter(sc)!=Counter(dc):
            return None
        # Choose the next source direction with fewest candidates of equal
        # radical size and equal null-pair incidences with the current basis.
        basis = []
        span = [0]
        spans = []
        buckets = {}
        for v in range(1,n):
            buckets.setdefault(dc[v],[]).append(v)
        for i in range(r):
            outside = set(range(1,n)).difference(span)
            keys = {v:(sc[v],tuple(src[v][u]==0 for u in basis)) for v in outside}
            sizes = Counter(keys.values())
            v = min(outside,key=lambda w:(sizes[keys[w]],w))
            meter.visit('choose_tensor_transfer_basis', n*(8+3*i)+len(span)*4)
            spans.append(tuple(span))
            basis.append(v)
            span += [v ^ u for u in span]
        def extend(i,images,picked):
            if i==r:
                return images
            used = set(images)
            v = basis[i]
            meter.visit('extend_tensor_basis',len(images)*4+i*i*4+3)
            constraints = [(dst[a][b],parity(src[basis[j]][basis[k]] & v))
                           for j,a in enumerate(picked) for k,b in enumerate(picked[:j])]
            for w in buckets[sc[v]]:
                meter.visit('try_tensor_direction',4)
                if w in used:
                    continue
                for a,b in zip(basis,picked):
                    meter.visit('check_null_pairs',4)
                    if (src[a][v]==0)!=(dst[b][w]==0):
                        break
                else:
                    for mask,value in constraints:
                        meter.visit('check_cubic_triple',4+words)
                        if parity(mask & w)!=value:
                            break
                    else:
                        for a,b in zip(spans[i],images):
                            meter.visit('check_radical_size',5)
                            if sc[v ^ a]!=dc[w ^ b]:
                                break
                        else:
                            meter.visit('extend_tensor_basis', len(images)*4+2*i+5)
                            result = extend(i+1,images+[w ^ a for a in images],picked+[w])
                            if result is not None:
                                return result
            return None
        result = extend(0,[0],[])
        if result is None:
            return None
        lookup = dict(zip(span,result))
        meter.visit('encode_tensor_transfer', 5*n+6*r)
        return sum(lookup[1 << i] << (r*i) for i in range(r))


def transfer(cover,law,meter):
    """Transfer every nearest quadratic orbit to another physical law via the core tensor."""
    with indexed.workspace(meter):
        matrix = tensor_map(cover.law,law,meter)
        if matrix is None:
            return None
        r = len(law.forms)
        n = 1 << r
        chunks = (n+63)//64
        meter.reserve((r+12)*n+10*r*r+len(cover.roots)*(chunks+3)+8*len(cover.actions))
        axes = symmetry.minima.truth_axes(r,meter)
        images = symmetry.point_images(matrix,r,meter)
        inverse = [0]*n
        for i,v in enumerate(images):
            inverse[v] = i
        # Check the cubic correction induced by the map before transferring errors.
        delta = symmetry.quadratic_delta(cover.law,images,axes,meter,other=law)
        section = symmetry.TranslationSection.from_law(law,meter)
        roots = []
        for e in cover.roots:
            image = symmetry.pushforward(e,images,meter)
            roots.append(symmetry.translate(image,section.shift(image,meter),axes,meter))
        actions = []
        for action in cover.actions:
            old = symmetry.point_images(action,r,meter)
            meter.visit('conjugate_cubic_action', 8*r+3*n)
            moved = sum(images[old[inverse[1 << i]]] << (r*i) for i in range(r))
            conjugated = symmetry.point_images(moved,r,meter)
            symmetry.quadratic_delta(law,conjugated,axes,meter)
            actions.append(moved)
        distance = (cover.distance >> (cover.law.arity-1-r)) << (law.arity-1-r)
        return symmetry.OrbitCover(law,distance,tuple(roots),tuple(actions),cover.sizes),matrix,delta
