"""Cubic capacity of the sum of partition marks after sparse coefficient edits."""


def intrinsic_loss(s, h):
    """Exact shortfall from the s(s-4) unrounded first-mark dimension allowance."""
    if s < 4 or not 2 <= h <= s-2:
        raise ValueError('expected width >= 4 and a nonclean edit')
    if s < 13:
        # Exact ranks of the finite split triple matrices, up to reflection.
        exceptional = ((0,), (5,), (10,10), (14,14), (16,18,17), (15,15,16),
                       (10,18,15,24), (0,11,12,11), (0,6,9,10,32))
        return exceptional[s-4][min(h,s-h)-2]
    if 2*h % s == 0:
        half = s//2
        return 2*s-1 + half*(half-3)//2
    if 3*h % s == 0:
        return 2*s//3
    if 2*h % s in (1, s-1) or 3*h % s in (1, s-1):
        return s
    if 2*(h-1) % s == 0 or 2*(h+1) % s == 0 or 4*h % s == 0:
        return s//2
    return 0


def weighted_intrinsic_loss(s, h, amplitude, mul):
    """First-mark shortfall for T(t) + amplitude*t^(2^h) in a supplied binary field."""
    if s < 36 or not 0 < amplitude < 1 << s:
        raise ValueError('the weighted theorem requires width >= 36 and a nonzero field amplitude')
    loss = intrinsic_loss(s,h)
    if 2*h != s:
        return loss
    conjugate = amplitude
    for _ in range(h):
        conjugate = mul(conjugate,conjugate)
    return loss if amplitude == conjugate else loss-(h-1)


def sparse_edit_loss(s, edits):
    """Exact compulsory loss for a trace with a sparse set of unit-coefficient edits.

    The large-width proof requires a directed edit whose reverse is absent.
    Each surviving undirected distance indexes one orbit of unknown edges.
    Singleton equations kill an entire orbit before any binary row elimination.
    """
    edits = tuple(edits)
    changed = set(edits)
    if not changed or len(edits) != len(changed) or any(not 2 <= d <= s-2 for d in edits):
        raise ValueError('expected distinct nonclean edit positions')
    forbidden = {0,1,s-1} | changed | {s-d for d in changed}
    if s <= len(forbidden)*(len(forbidden)+2):
        raise ValueError('width below the sparse-edit triangle-filling bound')
    directed = sorted(d for d in changed if s-d not in changed)
    if not directed:
        raise ValueError('the sparse-edit reduction needs an unpaired edited direction')

    def allowed_offsets(u):
        exceptions = forbidden | {(u+d) % s for d in forbidden}
        return {d for d in exceptions if s-d in exceptions and 2 <= d <= s-2}

    allowed = min((allowed_offsets(u) for u in directed),key=len)
    distances = {min(d,s-d) for d in allowed}
    candidate_distances = len(distances)
    # Translate each possible triangle to a single representative based at zero.
    triples = set()
    for d in changed:
        for j in allowed:
            if (j-d) % s in (0,1,s-1):
                continue
            vertices = (0,d,j)
            rooted = (tuple(sorted((v-a) % s for v in vertices if v != a)) for a in vertices)
            triples.add(min(rooted))
    equations = set()
    for p,q in triples:
        row = set()
        for a,b,c in ((0,p,q),(p,q,0),(q,0,p)):
            for marked,slope in ((b,c),(c,b)):
                d = (slope-a) % s
                if (marked-a) % s in changed and d in allowed:
                    length = min(d,s-d)
                    # The antipodal undirected edge repeats after half a rotation.
                    period = length if 2*length == s else s
                    origin = a if d == length else slope
                    row.symmetric_difference_update(((length,origin % period),))
        if row:
            equations.add(tuple(sorted(row)))

    while True:
        killed = {row[0][0] for row in equations if len(row) == 1}
        if not killed:
            break
        distances -= killed
        equations = {tuple(term for term in row if term[0] not in killed) for row in equations}
        equations.discard(())

    offsets = {}
    unknowns = 0
    for d in sorted(distances):
        period = s//2 if 2*d == s else s
        offsets[d] = unknowns,period
        unknowns += period
    pivots = {}
    for equation in sorted(equations):
        terms = [(offsets[d][0],offsets[d][1],i) for d,i in equation]
        for shift in range(s):
            word = 0
            for offset,period,i in terms:
                word ^= 1 << (offset+(i+shift) % period)
            while word:
                p = word.bit_length()-1
                if p not in pivots:
                    pivots[p] = word
                    break
                word ^= pivots[p]
    return dict(loss=unknowns-len(pivots),candidate_distances=candidate_distances,
                surviving_distances=len(distances),translated_rows=s*len(equations),
                reduced_unknowns=unknowns,rank=len(pivots))
