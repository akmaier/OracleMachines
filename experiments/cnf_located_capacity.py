"""Experimental ordered clause locators for the disjoint-demand capacity proof."""
from experiments import cnf_incident_positions as positions

FORMAT = positions.dense.pairs.prior.capacity.FORMAT


def locate(source, core, index, meter):
    """Emit positions in demand order, then in pair order within each group."""
    if core['format']!=FORMAT:
        raise ValueError('Expected a disjoint-demand capacity proof')
    demands,occurrences = index
    selected = []
    meter.reserve(4+len(core['demands']))
    for row in core['demands']:
        meter.visit('locate_demand',2+len(row))
        selected.append(demands[tuple(row)])
    for group in core['groups']:
        meter.reserve(len(group)*(len(group)-1)//2)
        with positions.matching.cells.workspace(meter):
            meter.reserve(6*len(group)+2)
            meter.visit('locate_group',4*len(group))
            rank = {v:i for i,v in enumerate(group)}
            for i,lit in enumerate(group[:-1]):
                with positions.matching.cells.workspace(meter):
                    size = len(group)-i-1
                    meter.reserve(size+3)
                    remaining = [None]*size
                    meter.visit('locate_pair_row',2+size)
                    for pos in occurrences.get(lit,()):
                        meter.visit('read_locator_occurrence',8)
                        x,y = source[pos]
                        other = -y if x==-lit else -x
                        j = rank.get(other,-1)
                        if j>i:
                            remaining[j-i-1] = pos
                    for k,pos in enumerate(remaining,i+1):
                        meter.visit('emit_pair_locator',3)
                        if lit!=-group[k]:
                            if pos is None:
                                raise ValueError('Missing signed pair exclusion')
                            selected.append(pos)
    return selected


def check(source,core,locations,meter):
    """Bind each proof obligation directly to a source position after validating raw syntax."""
    if (type(source) not in (tuple,list) or type(core) is not dict
            or set(core)!={'format','demands','groups'} or core['format']!=FORMAT
            or type(core['demands']) is not list or type(core['groups']) is not list
            or type(locations) is not list or len(core['demands'])<=len(core['groups'])):
        raise ValueError('Malformed located capacity certificate')
    for raw in source:
        if type(raw) not in (tuple,list):
            raise ValueError('Malformed source clause')
        meter.visit('located_source_syntax',2+len(raw))
        if any(type(v) is not int or not v for v in raw):
            raise ValueError('Invalid source literal')
    idx = 0

    def next_clause():
        nonlocal idx
        if idx==len(locations):
            raise ValueError('Missing clause position')
        pos = locations[idx]
        idx += 1
        meter.visit('read_source_position',4)
        if type(pos) is not int or not 0<=pos<len(source):
            raise ValueError('Invalid source position')
        return source[pos]

    demanded,grouped = set(),set()
    for rows,seen in [(core['demands'],demanded),(core['groups'],grouped)]:
        for row in rows:
            if type(row) is not list or not row:
                raise ValueError('Empty or malformed certificate row')
            meter.reserve(5*len(row)+2)
            meter.visit('bind_located_row',(6+len(row).bit_length())*len(row))
            if (any(type(v) is not int or not v for v in row) or row!=sorted(set(row))
                    or not seen.isdisjoint(row)):
                raise ValueError('Malformed or overlapping certificate rows')
            seen.update(row)
    if demanded!=grouped:
        raise ValueError('Groups must partition the demand literals')
    for demand in core['demands']:
        raw = next_clause()
        with positions.matching.cells.workspace(meter):
            meter.reserve(4*(len(demand)+len(raw))+2)
            meter.visit('compare_located_demand',4*(len(demand)+len(raw)))
            if set(raw)!=set(demand):
                raise ValueError('Source position does not contain the demand')
    for group in core['groups']:
        for i,a in enumerate(group):
            for j in range(i+1,len(group)):
                b = group[j]
                meter.visit('compare_located_pair',5)
                if a==-b:
                    continue
                raw = next_clause()
                if len(raw)==2:
                    x,y = raw
                    if (x==-a and y==-b) or (x==-b and y==-a):
                        continue
                elif len(raw)>2:
                    meter.visit('normalize_located_pair',4*len(raw))
                    if all(v in (-a,-b) for v in raw) and -a in raw and -b in raw:
                        continue
                raise ValueError('Source position does not contain the exclusion')
    if idx!=len(locations):
        raise ValueError('Extra source positions')
    return 'unsat'
