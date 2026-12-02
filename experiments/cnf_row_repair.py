"""Repair row coordinates in bound signed relations and match owners competing for columns."""
from collections import Counter
from itertools import combinations

from experiments import cnf_exclusion_slots as slots

packed, matching, workspace = slots.packed, slots.matching, slots.workspace
FORMAT = 'cnf-row-repair-v1'


def improving_cycle(lower, links, meter):
    """Find a cycle in one row whose cells each gain within-column exclusions."""
    h = len(lower[0])
    if len(links) < h//2:
        return None
    frequencies = Counter()
    meter.reserve(24*len(links))
    for (j,r),(k,s) in links:
        frequencies[r,j,k] += 1
        frequencies[s,k,j] += 1
    meter.visit('count_destination_exclusions', 9*len(links))
    by_row = {}
    for (r,j,k), count in frequencies.items():
        meter.visit('screen_repair_destination', 3)
        if 2*count <= h-1:
            continue
        col = lower[j]
        own = h-1-col[r].bit_count()-sum(bool(col[s] & (1 << r)) for s in range(r+1,h))
        meter.visit('count_current_exclusions', (3+(h+63)//64)*(h-r)+3)
        gain = count-own
        row = by_row.setdefault(r,{})
        if gain > 0 and (j not in row or gain > row[j][1]):
            row[j] = k,gain
    best, saving = None, 0
    for r, targets in by_row.items():
        done = set()
        for start in targets:
            path, index = [], {}
            v = start
            while v in targets and v not in index and v not in done:
                meter.visit('follow_repair_cycle', 5)
                index[v] = len(path)
                path.append(v)
                v = targets[v][0]
            done.update(path)
            if v in index:
                cycle = tuple(path[index[v]:])
                gain = sum(targets[j][1] for j in cycle)
                if gain > saving:
                    best, saving = (r,cycle), gain
    return best


def relocate(lower, links, r, cycle, meter):
    """Change coordinates within one row, preserving every distinct inter-row exclusion."""
    h = len(lower[0])
    moved = dict(zip(cycle, cycle[1:]+cycle[:1]))
    words = (h+63)//64
    updated = []
    meter.reserve(8*(len(links)+len(cycle)*h) + 6*len(cycle))
    for j,k in moved.items():
        col = lower[j]
        for s in range(h):
            if s == r:
                continue
            high, low = (s,r) if s > r else (r,s)
            bit = 1 << low
            meter.visit('remap_implicit_exclusion', 8+3*words)
            if not col[high] & bit:
                updated.append(((j,s),(k,r)) if j < k else ((k,r),(j,s)))
            # The incoming cell's exclusions against this column arrive below.
            col[high] |= bit
    for (j,a),(k,b) in links:
        meter.visit('remap_explicit_exclusion', 7)
        if a == r:
            j = moved.get(j,j)
        elif b == r:
            k = moved.get(k,k)
        if j == k:
            high, low = (a,b) if a > b else (b,a)
            lower[j][high] &= ~(1 << low)
            meter.visit('clear_relocated_permission', 3+words)
        else:
            updated.append(((j,a),(k,b)) if j < k else ((k,b),(j,a)))
    meter.visit('order_relocated_links', (2+len(updated).bit_length())*len(updated))
    updated.sort()
    return updated


def repair(lower, links, meter):
    moves = []
    while True:
        with workspace(meter):
            move = improving_cycle(lower, links, meter)
        if move is None:
            return links, moves
        if not moves:
            # Keep space for the current link list while constructing its successor.
            # Every accepted move reduces its length, so this initial bound suffices.
            meter.reserve(8*len(links))
        with workspace(meter):
            updated = relocate(lower, links, *move, meter)
        if len(updated) >= len(links):
            raise ValueError('Selected cycle failed to reduce cross-column exclusions')
        meter.reserve(4+len(move[1]))
        moves.append(move)
        links = updated


def pair_blocks(lower, meter):
    """Index disjoint row pairs; a single column may occur in multiple owners' domains."""
    h = len(lower[0])
    partners, choices = {}, {}
    meter.reserve(8*h + 3*len(lower))
    meter.visit('scan_pair_permissions', 2*h*len(lower))
    for j, col in enumerate(lower):
        for b, mask in enumerate(col):
            while mask:
                bit = mask & -mask
                a = bit.bit_length()-1
                mask ^= bit
                meter.visit('bind_shared_pair_option', 9+2*((h+63)//64))
                if partners.get(a,b) != b or partners.get(b,a) != a:
                    return None
                partners[a], partners[b] = b,a
                choices.setdefault((a,b),[]).append(j)
                meter.reserve(3)
    return [((1 << a) | (1 << b), cols) for (a,b), cols in choices.items()]


def sharing_optimum(lower, links, meter, stats):
    blocks = pair_blocks(lower, meter)
    if blocks is None:
        return None
    domains, groups, graph, bad = slots.cover.deficits.private_choices(lower, links, blocks, meter)
    by_column = {}
    for i,(cols,_) in enumerate(groups):
        for d,j in enumerate(cols):
            meter.visit('index_competing_column', 4)
            meter.reserve(5)
            by_column.setdefault(j,[]).append((i,d))
    collisions = 0
    for options in by_column.values():
        for (i,d),(k,e) in combinations(options,2):
            # Owners were visited in increasing order. One column can host only one pair.
            meter.visit('bind_competing_choice', 9)
            if (i,k) not in bad:
                meter.reserve(12)
                bad[i,k] = set()
                graph[i].add(k)
                graph[k].add(i)
            if (d,e) not in bad[i,k]:
                meter.reserve(4)
                bad[i,k].add((d,e))
            collisions += 1
    with workspace(meter):
        answer = slots.partial.optimum(domains, bad, meter)
    if answer is None:
        result = slots.cover.component_costs(domains, graph, bad, meter, None, 3, True, True)
        if result is None:
            return None
        costs, digits = result
        meter.visit('sum_pair_deficits', 2*len(costs))
        minimum = sum(costs)
    else:
        minimum, digits = answer
    h, w = len(lower[0]), len(lower)
    slack = w+len(groups)-h
    if stats is not None:
        stats.update(minimum=minimum, slack=slack, column_conflicts=collisions)
    if minimum > slack:
        return 'unsat', None
    meter.visit('select_pair_columns', 4*len(groups))
    chosen = [(cols[digits[i]],rows) for i,(cols,rows) in enumerate(groups) if digits[i] < len(cols)]
    return slots.linked.lift_groups(h,w,chosen,links,meter)


def classify(source, proof, meter, *, stats=None, audit=None):
    if type(proof) is not dict or set(proof) != {'format','matrix'} or proof['format'] != FORMAT:
        raise ValueError('Invalid row-repair certificate')
    matrix = proof['matrix']
    lower, links = slots.relations(source, matrix, meter)
    original_links = len(links)
    links, moves = repair(lower, links, meter)
    if stats is not None:
        stats.update(moves=moves, original_links=original_links, links=len(links))
    if audit is not None:
        audit(lower,links,moves)
    with workspace(meter):
        result = sharing_optimum(lower,links,meter,stats)
    if result is None:
        result = slots.linked.linked_packing(lower,links,meter)
    verdict, placement = result
    if placement is not None:
        # Return a witness in the coordinates actually stored in the certificate.
        for r,cycle in reversed(moves):
            meter.visit('restore_placement_coordinates', 3+len(cycle))
            if placement[r] in cycle:
                placement[r] = cycle[cycle.index(placement[r])-1]
    return verdict, placement


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format') == FORMAT:
        return 6+sum(3+len(row) for row in proof['matrix'])
    return slots.evidence_words(proof)


def check(source, proof, meter, depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format') == FORMAT:
        with workspace(meter):
            return classify(source,proof,meter)[0]
    return slots.check(source,proof,meter,depth)


def decide(source, meter, depth=matching.DEPTH, *, trace=None):
    if len(source) < 100_000:
        return slots.ballots.decide(source,meter,depth,trace=trace)
    with workspace(meter):
        proof = slots.propose(source,meter)
    if proof is not None:
        matrix = proof['matrix']
        h,w = len(matrix),len(matrix[0])
        extra = len(source)-h-w*(h*(h-1)//2)
        meter.visit('screen_bound_repair_shape', 8)
        eligible = 21 <= w < h and w >= 3*(h-w+1) and 0 < extra <= 3*h
        proof['format'] = FORMAT if eligible else slots.FORMAT
        mode = 'row-repair' if eligible else 'exclusion-slots'
        words = evidence_words(proof)
        meter.reserve(words)
        meter.visit('retain_bound_matrix', words)
        if trace is not None:
            trace.update(mode=mode,discovery_work=meter.work)
        try:
            verdict = check(source,proof,meter,depth)
        except ValueError:
            meter.release(words)
            if trace is not None:
                trace.clear()
        else:
            return mode, matching.cells.Answer(verdict,proof)
    return slots.ballots.decide(source,meter,depth,trace=trace)
