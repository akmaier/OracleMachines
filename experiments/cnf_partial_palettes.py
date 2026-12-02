"""Pack only available choices when private-pair owners have unequal palette sizes."""

def optimum(domains, forbidden, meter):
    n = len(domains)
    sizes = {i:len(values)-1 for i, values in domains.items()}
    width = max(sizes.values(), default=0)
    if (n < 6 or n > 64 or not 2 <= width <= 6 or min(sizes.values()) < 1
            or min(sizes.values()) == width or len(forbidden) < n*(n-1)//2 - n):
        return None
    vertices = sorted(domains)
    words = (n*width+63)//64
    meter.reserve((6+3*words)*n*width + 8*n)
    meter.visit('index_partial_palettes', 4*n + 3*n*width)
    anchor = max(vertices, key=sizes.get)
    # Anchor conflicts propose color names. Each owner's map is injective, and
    # every actual forbidden pair is bound below, even when the names disagree.
    colors = {anchor:list(range(width))}
    for v in vertices:
        if v == anchor:
            continue
        row = [-1]*sizes[v]
        used = set()
        edge = min(v, anchor), max(v, anchor)
        pairs = forbidden.get(edge, ())
        meter.visit('align_partial_palette', (3+len(pairs).bit_length())*len(pairs) + 3*width)
        for a,b in sorted(pairs):
            d,c = (a,b) if v < anchor else (b,a)
            if row[d] < 0 and c not in used:
                row[d] = c
                used.add(c)
        unused = iter(c for c in range(width) if c not in used)
        colors[v] = [next(unused) if c < 0 else c for c in row]

    available = [0]*width
    ban = [0]*(n*width)
    positions = {}
    for i, v in enumerate(vertices):
        positions[v] = [c*n+i for c in colors[v]]
        meter.visit('bind_real_options', (4+3*words)*sizes[v])
        owner_mask = sum(1 << pos for pos in positions[v])
        for c, pos in zip(colors[v], positions[v]):
            available[c] |= 1 << pos
            ban[pos] = owner_mask
    for (i,j), bad in forbidden.items():
        meter.visit('bind_partial_conflict', (5+4*words)*len(bad))
        for a,b in bad:
            x,y = positions[i][a], positions[j][b]
            ban[x] |= 1 << y
            ban[y] |= 1 << x

    options = []
    for initial in available:
        groups = []
        def extend(candidates, taken, excluded, count):
            if len(groups) >= 512:
                return False
            meter.reserve(5+2*words)
            meter.visit('retain_partial_group', 4+2*words)
            groups.append((count, taken, excluded))
            while candidates:
                bit = candidates & -candidates
                candidates ^= bit
                removes = ban[bit.bit_length()-1]
                meter.visit('extend_partial_group', 5+6*words)
                if not extend(candidates & ~removes, taken | bit, excluded | removes, count+1):
                    return False
            return True
        if not extend(initial, 0, 0, 0):
            return None
        meter.visit('order_partial_groups', (2+len(groups).bit_length())*len(groups))
        groups.sort(key=lambda g:-g[0])
        options.append(groups)
    # Smaller lists first. The sum of the largest remaining group sizes is
    # an upper bound even when those groups conflict with one another.
    meter.visit('order_partial_colors', width*(2+width.bit_length()))
    options.sort(key=len)
    suffix = [0]*(width+1)
    for k in reversed(range(width)):
        suffix[k] = suffix[k+1] + options[k][0][0]
    best, witness = 0, 0
    def choose(k, excluded, taken, count):
        nonlocal best, witness
        if k == width:
            if count > best:
                best, witness = count, taken
            return
        for size, group, extra in options[k]:
            meter.visit('test_partial_group', 5+words)
            if size+count+suffix[k+1] <= best:
                break
            if not group & excluded:
                meter.visit('combine_partial_groups', 2+2*words)
                choose(k+1, excluded | extra, taken | group, count+size)
    choose(0, 0, 0, 0)
    digits = dict(sizes)
    for v in vertices:
        meter.visit('lift_partial_group', (2+words)*sizes[v])
        for d,pos in enumerate(positions[v]):
            if witness & (1 << pos):
                digits[v] = d
                break
    meter.visit('optimized_partial_palette')
    return n-best, digits
