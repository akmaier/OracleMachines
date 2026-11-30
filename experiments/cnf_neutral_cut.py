"""Source-model completion under a checked table of short neutral consequences."""
from collections import Counter
from contextlib import contextmanager

from experiments import cnf_choice_witness as witness
from experiments import cnf_streamed_parent_history as history

packed = history.packed
WORLDS = history.blocks.WORLDS


@contextmanager
def scratch(meter, words):
    meter.reserve(words)
    try:
        yield
    finally:
        meter.release(words)


def neutral_kernel(view, pivot):
    """Only eligible literal tuples are copied out of the checked additive runs."""
    rows = {}
    for run in range(len(view.steps) + 1):
        for record, start, tag in view.records(run):
            width = len(record) - start
            view.meter.visit('select_width')
            if width > 4:
                continue
            view.meter.visit('select_neutral', 1 + 2*width)
            if any(abs(record[i]) == pivot for i in range(start, len(record))):
                continue
            clause = tuple(record[start:])
            if clause not in rows:
                view.meter.reserve(4 + width)
            rows[clause] = rows.get(clause, 0) | tag
    return rows


def choose_cut(rows, meter, count=4):
    """Rank boundary variables by the product of their two weighted occurrence counts."""
    if count not in (4, 6):
        raise ValueError('Expected four boundary variables or six source variables')
    weights = Counter()
    names = set()
    with scratch(meter, 8*128):  # 62 history variables or 64 source variables
        for clause, tag in rows.items():
            weight = tag.bit_count() << (4-len(clause))
            meter.visit('cut_score', 1 + 3*len(clause))
            for lit in clause:
                names.add(abs(lit))
                if len(names) > 64:
                    raise packed.LimitReached('ranking-variables', len(names))
                weights[lit] += weight
        meter.visit('cut_order', len(names)*(4 + len(names).bit_length()))
        return sorted(names, key=lambda n: (-weights[n]*weights[-n], n))[:count]


def source_axes(source, meter):
    """Six ranked source variables, without a history, selector plan or table."""
    rows = {}
    units = 0
    try:
        for clause in source:
            meter.visit('source_rank_scan', 1 + 4*len(clause))
            if len(clause) > 4:
                continue
            key = tuple(sorted(set(clause)))
            if any(-lit in key for lit in key) or key in rows:
                continue
            meter.reserve(4 + len(key))
            units += 4 + len(key)
            rows[key] = 15
        return choose_cut(rows, meter, 6)
    finally:
        meter.release(units)


def source_cubes(names, meter):
    for i in range(1 << len(names)):
        meter.visit('source_cube', 1 + len(names))
        yield i, [n if i & (1 << j) else -n for j,n in enumerate(names)]


def initial(cut):
    if len(cut) > 4 or len(set(cut)) != len(cut) or any(type(n) is not int or n <= 0 for n in cut):
        raise ValueError('Invalid neutral cut')
    size = 1 << len(cut)
    lanes = 4*size
    all_lanes = (1 << lanes) - 1
    tags = [sum(((1 << size)-1) << (w*size) for w in WORLDS if t & (1 << w)) for t in range(16)]
    false = {}
    for i, name in enumerate(cut):
        high = sum(1 << j for j in range(lanes) if j & (1 << i))
        false[name] = all_lanes ^ high
        false[-name] = high
    return tags, false


def propagate(clauses, false, meter):
    """Count zero or one remaining literal across 64 independent assignments at once."""
    dead = 0
    while True:
        changed = False
        for clause, tag in clauses:
            zero, one = tag & ~dead, 0
            meter.visit('count_row', 2 + 5*len(clause))
            for lit in clause:
                mask = false.get(lit, 0)
                one = (one & mask) | (zero & ~mask)
                zero &= mask
            dead |= zero
            if one:
                meter.visit('force_row', 5*len(clause))
                for lit in clause:
                    new = one & ~false.get(lit, 0) & ~false.get(-lit, 0)
                    if new:
                        false[-lit] = false.get(-lit, 0) | new
                        changed = True
        if not changed:
            return dead


def check_propagation(clauses, false, meter):
    """Independently intersect false-literal prefixes and suffixes in reverse row order."""
    dead = 0
    while True:
        changed = False
        for clause, tag in reversed(clauses):
            active = tag & ~dead
            prefix = [active]
            meter.visit('check_row', 2 + 9*len(clause))
            for lit in clause:
                prefix.append(prefix[-1] & false.get(lit, 0))
            dead |= prefix[-1]
            suffix = active & ~dead
            for i in reversed(range(len(clause))):
                lit = clause[i]
                before = false.get(lit, 0)
                force = prefix[i] & suffix & ~false.get(-lit, 0)
                if force:
                    changed = True
                    false[-lit] = false.get(-lit, 0) | force
                suffix &= before
        if not changed:
            return dead


def table(rows, cut, meter, *, checking=False):
    tags, false = initial(cut)
    meter.visit('lane_setup', 80 + 4*(1 << len(cut))*len(cut))
    with scratch(meter, 3*len(rows) + 4*124 + 40):
        meter.visit('tag_expansion', 2*len(rows))
        clauses = [(clause, tags[tag]) for clause, tag in rows.items()]
        operation = check_propagation if checking else propagate
        dead = operation(clauses, false, meter)
        meter.visit('table_output', len(false)*(3 + len(false).bit_length()))
        forced = sorted([key, mask & ~dead] for key, mask in false.items() if mask & ~dead)
        meter.reserve(6 + len(cut) + 3*len(forced))
        return dict(cut=list(cut), dead=dead, false_literals=forced)


def cells(record, selectors, meter):
    cut = record['cut']
    size = 1 << len(cut)
    # Each surviving cell carries just its lane ID until the caller consumes it.
    live = [i for i in range(4*size) if not record['dead'] & (1 << i)]
    entries = record['false_literals']
    meter.visit('cell_order', 4*size + len(live)*(2*len(entries) + 1 + len(live).bit_length()))
    live.sort(key=lambda i: -sum(bool(mask & (1 << i)) for _, mask in entries))
    for i in live:
        world = i // size
        assumed = [n if world & (2 >> j) else -n for j, n in enumerate(selectors)]
        assumed.extend(n if i & (1 << j) else -n for j, n in enumerate(cut))
        assumed.extend(-lit for lit, mask in entries if mask & (1 << i))
        meter.visit('cell_unpack', len(cut) + 2*len(entries) + len(assumed) + 2)
        yield i, assumed


def checked_model(source, proof, meter):
    if type(source) not in (list, tuple):
        raise ValueError('Expected a CNF')
    if (type(proof) is not dict or set(proof) != {'format','names','values'}
            or proof['format'] != witness.FORMAT or type(proof['names']) is not list
            or type(proof['values']) is not list or len(proof['names']) != len(proof['values'])):
        raise ValueError('Invalid source witness')
    names = proof['names']
    with scratch(meter, 6*len(names) + 8):
        meter.visit('model_names', 4*len(names))
        if (any(type(n) is not int or n <= 0 for n in names)
                or any(a >= b for a,b in zip(names,names[1:]))
                or any(type(bit) is not bool for bit in proof['values'])):
            raise ValueError('Invalid source witness alphabet or values')
        assignment = dict(zip(names, proof['values'], strict=True))
        seen = set()
        for clause in source:
            if type(clause) not in (list, tuple):
                raise ValueError('Invalid raw clause')
            satisfied = False
            meter.visit('raw_model_check', 1 + 4*len(clause))
            for lit in clause:
                if type(lit) is not int or not lit or abs(lit) not in assignment:
                    raise ValueError('Invalid or unassigned source literal')
                seen.add(abs(lit))
                satisfied |= assignment[abs(lit)] == (lit > 0)
            if not satisfied:
                raise ValueError('Model violates a source clause')
        if len(seen) != len(names):
            raise ValueError('Model contains a foreign variable')
        return True


class SourceCompletion:
    """Bounded binary choices on the raw CNF after ordinary unit closure."""
    def __init__(self, source, meter):
        names = set()
        self.meter = meter
        self.rows = []
        meter.reserve(16)
        for clause in source:
            meter.visit('source_alphabet', 1 + len(clause))
            for lit in clause:
                if type(lit) is not int or not lit:
                    raise ValueError('Invalid source literal')
                if abs(lit) not in names:
                    if len(names) == 64:
                        raise packed.LimitReached('source-variables', 65)
                    meter.reserve(6)
                    names.add(abs(lit))
        meter.visit('source_order', len(names)*(1+len(names).bit_length()))
        self.names = sorted(names)
        self.code = {n:1 << i for i,n in enumerate(self.names)}
        for clause in source:
            pos = neg = 0
            meter.visit('source_row_pack', 1 + 2*len(clause))
            for lit in clause:
                if lit > 0:
                    pos |= self.code[lit]
                else:
                    neg |= self.code[-lit]
            if not pos & neg:
                meter.reserve(3)
                self.rows.append((pos, neg))

    def extend(self, yes, no, depth, trace):
        self.meter.visit('source_node')
        while True:
            changed = False
            shortest, choice, positive = 65, 0, False
            for pos, neg in self.rows:
                self.meter.visit('source_clause', 4)
                if (pos & yes) or (neg & no):
                    continue
                self.meter.visit('source_open_clause', 6)
                rest = (pos | neg) & ~(yes | no)
                if not rest:
                    self.meter.visit('source_conflict')
                    if trace is not None:
                        trace.append(0)
                    return None
                if rest & (rest-1) == 0:
                    if pos & rest:
                        yes |= rest
                    else:
                        no |= rest
                    changed = True
                elif rest.bit_count() < shortest:
                    shortest = rest.bit_count()
                    choice = rest & -rest
                    positive = bool(pos & choice)
            if not changed:
                break
        if not choice:
            return yes
        if depth:
            if trace is not None:
                name = self.names[choice.bit_length()-1]
                trace.append(name if positive else -name)
            for value in (positive, not positive):
                child = self.extend(yes | choice if value else yes, no if value else no | choice, depth-1, trace)
                if child is not None:
                    return child
        else:
            self.meter.visit('open_at_depth')
            if trace is not None:
                trace.append(None)
        return None

    def model(self, assumptions, depth, trace=None):
        if type(depth) is not int or not 0 <= depth <= 9:
            raise ValueError('Expected source search depth in 0..9')
        yes = no = 0
        self.meter.visit('assume_source', 2*len(assumptions))
        for lit in assumptions:
            if lit > 0:
                yes |= self.code[lit]
            else:
                no |= self.code[-lit]
        if yes & no:
            raise ValueError('Inconsistent live cell')
        with scratch(self.meter, 16*(1 + depth)):
            answer = self.extend(yes, no, depth, trace)
        if answer is None:
            return None
        self.meter.reserve(4 + 2*len(self.names))
        self.meter.visit('emit_model', 2*len(self.names))
        return dict(format=witness.FORMAT, names=self.names.copy(),
                    values=[bool(answer & self.code[n]) for n in self.names])


class RefutationChecker:
    """Check conflict leaves directly on original clauses using affected occurrences."""
    def __init__(self, source, meter):
        self.index = {}
        self.units = set()
        self.names = set()
        self.empty = False
        self.meter = meter
        meter.reserve(16)
        for clause in source:
            meter.visit('proof_source', 2 + len(clause)*(4 + len(clause).bit_length()))
            if any(type(l) is not int or not l for l in clause):
                raise ValueError('Invalid source literal')
            for l in clause:
                if abs(l) not in self.names:
                    meter.reserve(4)
                    self.names.add(abs(l))
            row = tuple(sorted(set(clause)))
            if any(-l in row for l in row):
                continue
            if not row:
                self.empty = True
            if len(row) == 1:
                self.units.add(row[0])
            meter.reserve(2 + 2*len(row))
            for l in row:
                if l not in self.index:
                    meter.reserve(3)
                    self.index[l] = []
                self.index[l].append(row)

    def conflict(self, assumptions):
        if self.empty:
            return True
        known = set()
        pending = self.units.union(assumptions)
        meter = self.meter
        meter.visit('proof_seed', 1 + len(assumptions) + len(self.units))
        while pending:
            lit = pending.pop()
            if lit in known:
                continue
            if -lit in known:
                return True
            known.add(lit)
            meter.visit('proof_assign')
            for clause in self.index.get(-lit, ()):
                meter.visit('proof_clause', 1 + 3*len(clause))
                candidate = 0
                for other in clause:
                    if other in known:
                        break
                    if -other not in known:
                        if candidate:
                            break
                        candidate = other
                else:
                    if not candidate:
                        return True
                    pending.add(candidate)
        return False

    def tree(self, trace, assumptions, depth):
        if type(trace) is not list or not trace or len(trace) >= 1 << (depth+1):
            raise ValueError('Invalid refutation size')
        self.meter.visit('read_tree', len(trace))
        cursor = 0
        path = list(assumptions)
        def branch(left):
            nonlocal cursor
            if cursor == len(trace):
                raise ValueError('Truncated refutation')
            lit = trace[cursor]
            cursor += 1
            if type(lit) is not int:
                raise ValueError('Invalid split literal')
            if lit == 0:
                if not self.conflict(path):
                    raise ValueError('Unproved conflict leaf')
                return
            if not left or abs(lit) not in self.names or lit in path or -lit in path:
                raise ValueError('Invalid or repeated split')
            path.append(lit)
            branch(left-1)
            path[-1] = -lit
            branch(left-1)
            path.pop()
        with scratch(self.meter, 10*len(self.names) + 6*(depth+1) + len(path)):
            branch(depth)
        if cursor != len(trace):
            raise ValueError('Trailing refutation data')


def verify_cover(source, axes, trees, meter, *, table_record=None, selectors=(), depth=3, partial=False):
    """The caller authenticates a neutral table before using its closed cells or facts."""
    if (type(axes) is not list or len(axes)>6 or any(type(n) is not int or n<=0 for n in axes)
            or len(set(axes))!=len(axes) or type(trees) is not dict
            or type(depth) is not int or not 0<=depth<=9):
        raise ValueError('Invalid refutation cover')
    checker = RefutationChecker(source, meter)
    if not set(axes) <= checker.names:
        raise ValueError('Unknown boundary variable')
    if table_record is None:
        choices = source_cubes(axes, meter)
    else:
        if axes != table_record['cut'] + list(reversed(selectors)):
            raise ValueError('Refutation boundary differs from the checked table')
        choices = cells(table_record, selectors, meter)
    visited = 0
    remaining = []
    if any(type(t) is not list for t in trees.values()):
        raise ValueError('Invalid cell proof')
    with scratch(meter, sum(3+len(t) for t in trees.values())):
        for lane, assumptions in choices:
            if str(lane) not in trees:
                if partial:
                    remaining.append(lane)
                    continue
                raise ValueError('Missing live cell')
            checker.tree(trees[str(lane)], assumptions, depth)
            visited += 1
    if visited != len(trees):
        raise ValueError('Unexpected cell proof')
    return sorted(remaining)
