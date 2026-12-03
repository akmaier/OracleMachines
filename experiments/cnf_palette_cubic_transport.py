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


def incidence_signatures(table, colors, meter):
    """Canonical vector colors from null contractions and colors of sums."""
    n = len(colors)
    signatures = []
    for v,row in enumerate(table):
        counts = Counter((c,colors[v^w],u==0) for w,(c,u) in enumerate(zip(colors,row)))
        meter.visit('refine_tensor_directions',n*9+len(counts)*(4+len(counts).bit_length()))
        signatures.append((colors[v],tuple(sorted(counts.items()))))
    return signatures


def packed_tensor_images(src, dst, sc, dc, basis, spans, meter):
    """Intersect the allowed target directions for each existing span point at once."""
    n = len(sc)
    chunks = (n+63)//64
    r = len(basis)
    with indexed.workspace(meter):
        palette = max(dc)+1
        meter.reserve(n*(palette+3)*(chunks+2)+n*(r+6))
        translated = [[0]*palette for _ in range(n)]
        null = []
        parity_masks = []
        meter.visit('index_tensor_candidate_masks',n*n*(9+3*chunks))
        for b,row in enumerate(dst):
            nulls = character = 0
            for w,value in enumerate(row):
                bit = 1<<w
                translated[b][dc[w^b]] |= bit
                if not value:
                    nulls |= bit
                if parity(b&w):
                    character |= bit
            null.append(nulls)
            parity_masks.append(character)
        universal = (1<<n)-1

        def extend(i,images,picked,occupied):
            if i==r:
                return images
            v = basis[i]
            possible = universal ^ occupied
            for a,b in zip(spans[i],images):
                possible &= translated[b][sc[v^a]]
            for j,b in enumerate(picked):
                a = basis[j]
                possible &= null[b] if not src[a][v] else universal ^ null[b]
                for k,c in enumerate(picked[:j]):
                    odd = parity_masks[dst[b][c]]
                    possible &= odd if parity(src[a][basis[k]] & v) else universal ^ odd
            meter.visit('intersect_tensor_candidates',
                        (len(images)+i+1)*(5+chunks)+i*i*(5+chunks))
            for bit in set_bits(possible):
                w = bit.bit_length()-1
                extra = [y^w for y in images]
                meter.visit('extend_tensor_candidate',len(extra)*(6+chunks)+3*i+4)
                result = extend(i+1,images+extra,picked+[w],
                                occupied | sum(1<<z for z in extra))
                if result is not None:
                    return result
            return None

        return extend(0,[0],[],1)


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
        if r>=8:
            # Share the palette so integer color comparisons transfer between the two bases.
            with indexed.workspace(meter):
                meter.reserve(2*n*(8+12*len(set(sc))**2))
                palette = {}
                def color(table,initial):
                    return [palette.setdefault(key,len(palette))
                            for key in incidence_signatures(table,initial,meter)]
                sc,dc = color(src,sc),color(dst,dc)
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
            if r>=8:
                contractions = [src[a][b] for j,a in enumerate(basis) for b in basis[:j]]
                meter.visit('select_constrained_basis',
                            len(outside)*(5+4*len(span)+(4+words)*len(contractions)))
                keys = {v:(key,tuple(parity(v & row) for row in contractions),
                           tuple(sc[v^u] for u in span)) for v,key in keys.items()}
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
        result = packed_tensor_images(src,dst,sc,dc,basis,spans,meter) if r>=8 else extend(0,[0],[])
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
