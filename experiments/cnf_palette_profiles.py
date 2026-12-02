"""Combine independent choice exceptions by the subset of common colors each uses."""
from collections import Counter
from itertools import combinations, product

from experiments import cnf_pair_deficits as deficits
from experiments.cnf_private_cycles import indices

workspace = deficits.workspace


def refine_labels(labels,graph,forbidden,width,meter):
    """Propose each owner's color permutation by voting over its neighbors' bijections."""
    result = {v:tuple(row) for v,row in labels.items()}
    meter.reserve(2*width*len(labels))
    changed = True
    while changed:
        changed = False
        for u in result:
            votes = Counter()
            with workspace(meter):
                meter.reserve((6+width)*len(graph[u]))
                for v in graph[u]:
                    pairs = forbidden[min(u,v),max(u,v)]
                    meter.visit('vote_palette_permutation',5+5*len(pairs))
                    if len(pairs)!=width:
                        continue
                    candidate = [-1]*width
                    for a,b in pairs:
                        x,y = (a,b) if u<v else (b,a)
                        candidate[x] = result[v][y]
                    if -1 not in candidate and len(set(candidate))==width:
                        votes[tuple(candidate)] += 1
                meter.visit('select_palette_permutation',3+len(votes)*(2+width))
                if votes:
                    proposal = max(votes,key=votes.get)
                    # Only incident bijections change. Each accepted update strictly
                    # increases the number of equality relations in the whole graph.
                    if votes[proposal]>votes[result[u]]:
                        result[u] = proposal
                        changed = True
                        meter.visit('improve_palette_alignment')
    return result


def exception_blocks(labels,forbidden,width,meter):
    """Only equal colors conflict between different blocks, including every equal-color pair."""
    equal = sum(1<<(x*width+x) for x in range(width))
    meter.reserve(8*len(labels)+width)
    meter.visit('index_palette_owners',(4+len(labels).bit_length())*len(labels)+3*width)
    graph = {v:set() for v in labels}
    exceptions = {}
    words = (width*width+63)//64
    for i,j in combinations(sorted(labels),2):
        pairs = forbidden.get((i,j),())
        mask = 0
        meter.visit('bind_palette_exception',5+words+(6+2*words)*len(pairs))
        for a,b in pairs:
            mask |= 1<<(labels[i][a]*width+labels[j][b])
        if mask!=equal:
            meter.reserve(12+words)
            graph[i].add(j)
            graph[j].add(i)
            exceptions[i,j] = mask
    return equal,exceptions,deficits.owner_groups(graph,meter)


def block_profile(size,width,masks,meter):
    """Record the largest sharing count and a witness for each exact set of used colors."""
    result = {}
    for colors in product(range(width+1),repeat=size):
        meter.visit('enumerate_palette_assignment',4+4*size+len(masks)*(5+(width*width+63)//64))
        if any(colors[a]<width and colors[b]<width and mask & (1<<(colors[a]*width+colors[b]))
               for a,b,mask in masks):
            continue
        used = 0
        for color in colors:
            if color<width:
                used |= 1<<color
        score = size-colors.count(width)
        if used not in result:
            meter.reserve(7+size)
        if used not in result or result[used][0]<score:
            result[used] = score,colors
    return result


def color_packing(labels,equal,exceptions,width,meter):
    """Enumerate compatible groups per color, then pack one group of each color."""
    n = len(labels)
    if n>64:
        return None
    vertices = sorted(labels)
    meter.visit('prepare_color_groups',n*(6+n.bit_length()+width*width))
    full = (1<<n)-1
    # A chosen vertex bans its owner in every other color and every signed conflict.
    meter.reserve(2*n*width*(width+2)+8*n)
    banned = [[[1<<i for _ in range(width)] for i in range(n)] for _ in range(width)]
    for i,j in combinations(range(n),2):
        mask = exceptions.get((vertices[i],vertices[j]),equal)
        meter.visit('index_color_group_conflicts',5+8*mask.bit_count())
        while mask:
            bit = mask & -mask
            a,b = divmod(bit.bit_length()-1,width)
            banned[a][i][b] |= 1<<j
            banned[b][j][a] |= 1<<i
            mask ^= bit
    options = []
    for color in range(width):
        groups = []
        def extend(candidates,selected,filters):
            if len(groups)>=512:
                return False
            meter.reserve(5+width)
            meter.visit('retain_compatible_color_group',4+width)
            groups.append((selected,filters))
            while candidates:
                bit = candidates & -candidates
                candidates ^= bit
                row = banned[color][bit.bit_length()-1]
                meter.visit('extend_compatible_color_group',6+2*width)
                if not extend(candidates & ~row[color],selected|bit,
                              tuple(a|b for a,b in zip(filters,row))):
                    return False
            return True
        if not extend(full,0,(0,)*width):
            return None
        meter.visit('available_color_groups',len(groups))
        meter.visit('order_color_groups',len(groups)*(2+len(groups).bit_length()))
        groups.sort(key=lambda pair:-pair[0].bit_count())
        options.append(groups)
    suffix = [0]*(width+1)
    for c in reversed(range(width)):
        suffix[c] = suffix[c+1]+options[c][0][0].bit_count()
    best,solution = -1,None
    path = [0]*width
    def choose(c,filters,count):
        nonlocal best,solution
        if c==width:
            if count>best:
                best,solution = count,path.copy()
            return
        for group,extra in options[c]:
            meter.visit('test_color_group',6)
            score = count+group.bit_count()
            if best==n or score+suffix[c+1]<=best:
                break
            if group & filters[c]:
                continue
            path[c] = group
            meter.visit('combine_color_filters',3*width)
            choose(c+1,tuple(a|b for a,b in zip(filters,extra)),score)
    choose(0,(0,)*width,0)
    digits = dict.fromkeys(vertices,width)
    for color,group in enumerate(solution):
        for i in indices(group):
            v = vertices[i]
            meter.visit('lift_group_color',3+width)
            digits[v] = labels[v].index(color)
    meter.visit('checked_color_packing')
    return n-best,digits


def palette_optimum(labels,graph,forbidden,meter,*,reuse=True):
    """Allocate disjoint color masks to small exceptional blocks and lift their witnesses."""
    width = len(next(iter(labels.values())))
    if width>8:
        return None
    labels = refine_labels(labels,graph,forbidden,width,meter)
    equal,exceptions,blocks = exception_blocks(labels,forbidden,width,meter)
    if len(blocks)<2 or any((width+1)**len(block)>4096 for block in blocks):
        return color_packing(labels,equal,exceptions,width,meter)
    cache,history = {},[]
    dp = {0:0}
    for vertices in blocks:
        size = len(vertices)
        masks = tuple((a,b,exceptions.get((vertices[a],vertices[b]),equal)) for a,b in combinations(range(size),2))
        key = size,masks
        meter.reserve(6+5*len(masks))
        meter.visit('compare_palette_profile',5+7*len(masks))
        profile = cache.get(key) if reuse else None
        if profile is None:
            meter.visit('build_palette_profile')
            profile = block_profile(size,width,masks,meter)
            if reuse:
                cache[key] = profile
        else:
            meter.visit('reuse_palette_profile')
        decisions,current = {},{}
        for occupied,count in dp.items():
            for used,(score,_) in profile.items():
                meter.visit('combine_palette_masks',8)
                if occupied & used:
                    continue
                new = occupied|used
                if new not in current:
                    meter.reserve(10)
                if new not in current or current[new]<count+score:
                    current[new] = count+score
                    decisions[new] = occupied,used
        history.append((vertices,decisions,profile))
        dp = current
    used = max(dp,key=dp.get)
    cost = len(labels)-dp[used]
    digits = {}
    for vertices,decisions,profile in reversed(history):
        used,local = decisions[used]
        for v,color in zip(vertices,profile[local][1]):
            meter.visit('lift_palette_value',3+width)
            digits[v] = width if color==width else labels[v].index(color)
    meter.visit('factored_palette_blocks',len(blocks))
    return cost,digits
