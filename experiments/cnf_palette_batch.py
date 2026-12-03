"""Compile exact responses on marked ternary ports and recognize partial matchings."""
from dataclasses import dataclass
from itertools import product

from . import cnf_palette_block_index as indexed
from . import cnf_palette_boundary as boundary
from . import cnf_palette_joint_edit as joint

FULL = (1 << 9) - 1


@dataclass(frozen=True)
class MatchingQueries:
    """Standalone verdicts in the supplied query-port order."""
    mate: tuple

    @property
    def words(self):
        return 6 + len(self.mate)

    def decide(self, left, right, meter):
        if len(left) != len(self.mate) or len(right) != len(self.mate):
            raise ValueError('expected one flag per named port')
        # Validate even flags after an already-found conflict.
        meter.visit('read_matching_query_flags', 7*len(left)+2)
        if any(type(flag) is not bool for flags in (left,right) for flag in flags):
            raise ValueError('query flags must be Boolean')
        return not any(j is not None and left[i] and right[j] for i,j in enumerate(self.mate))


def local_support(block, originals, pins, meter):
    """Project native input masks after applying selected single-tuple restrictions."""
    rows = []
    for inputs in block.edges:
        row = []
        for slot,reverse in inputs:
            mask = pins.get(slot,originals[slot])
            meter.visit('read_matching_input', 35 if reverse else 5)
            row.append(indexed.transpose(mask) if reverse else mask)
        rows.append(row)
    table = indexed.blocks.compile_table(rows,meter)
    meter.visit('project_matching_terminals', 27)
    return sum(1<<i for i,extension in enumerate(table) if extension is not None)


def _certify(index, left, right, meter):
    if not left or len(left) != len(right):
        return None
    meter.reserve(2*index.n + 84*len(left) + 10*len(index.source)+32)
    meter.visit('index_source_degrees_and_masks', 8*len(index.source)+index.n)
    degrees = [0]*index.n
    for u,v in index.source:
        degrees[u] += 1
        degrees[v] += 1
    augmented = index.source.copy()
    groups = {}
    endpoints = set()
    for side,ports in enumerate((left,right)):
        for position,(scope,color_pair) in enumerate(ports):
            meter.visit('recognize_matching_port', 24)
            if (scope not in index.source or type(color_pair) is not int or not 0 <= color_pair < 9
                    or index.source[scope] & (1<<color_pair) or endpoints.intersection(scope)):
                return None
            endpoints.update(scope)
            slot = index.slots[scope]
            if slot.reader is None:
                return None
            ports_by_side = groups.setdefault(slot.reader,{})
            if side in ports_by_side:
                return None
            ports_by_side[side] = position,slot,FULL^(1<<color_pair)

    mate = [None]*len(left)
    occupied = set()
    for block,ports in groups.items():
        meter.visit('check_isolated_matching_block', 100)
        if len(ports)!=2 or occupied.intersection(block.nodes):
            return None
        occupied.update(block.nodes)
        if any(degrees[v]!=3 for v in block.nodes[2:]):
            return None
        # The four private vertices must have exactly the nine direct constraint
        # scopes of this block. A block recognized after contraction can differ.
        originals = {}
        for j,row in enumerate(block.edges):
            for i,(slot,_) in enumerate(row):
                scope = indexed.pair(block.nodes[i],block.nodes[3+j])
                if scope not in index.source:
                    return None
                originals[slot] = index.source[scope]
        i,a,first = ports[0]
        j,b,second = ports[1]
        common = local_support(block,originals,{a:first,b:second},meter)
        if not common:
            common = (local_support(block,originals,{a:first},meter)
                      & local_support(block,originals,{b:second},meter))
            if not common:
                return None
            mate[i] = j
        terminal = block.nodes[:2]
        augmented[terminal] = augmented.get(terminal,0) | (FULL ^ common)

    # A single checked model certifies simultaneous compatibility of all the
    # local choices with the same exterior. This search is part of acquisition.
    strengthened = indexed.BlockIndex(index.n,augmented,meter)
    _,model = strengthened.answer(meter)
    return tuple(mate) if model is not None else None


def compile_matching_queries(index, left, right, meter):
    """Return a certified partial matching, or None when the sufficient recognizer declines.

    A port names a sorted original scope and one allowed ordered color pair (0..8).
    A true flag pins that scope to the named pair. A false flag keeps its mask.
    """
    with index.lock, indexed.workspace(meter):
        mate = _certify(index,left,right,meter)
    if mate is None:
        return None
    result = MatchingQueries(mate)
    meter.reserve(result.words)
    return result


@dataclass(frozen=True)
class Transfer:
    child: int
    rows: tuple

    def mask(self, values, meter):
        meter.visit('apply_compiled_arm', 34)
        return FULL ^ joint.admitting(self.rows,values[self.child])


@dataclass(frozen=True)
class Conjunction:
    fixed: int
    children: tuple

    def mask(self, values, meter):
        result = self.fixed
        meter.visit('apply_compiled_conjunction', 4*len(self.children)+3)
        for child in self.children:
            result |= values[child]
        return result


@dataclass(frozen=True)
class Branch:
    original: tuple
    # (native port position, child register, reverse the ordered pair)
    inputs: tuple

    def mask(self, values, meter):
        masks = list(self.original)
        meter.visit('read_compiled_branch', 12)
        for position,child,reverse in self.inputs:
            meter.visit('transport_compiled_port', 35 if reverse else 5)
            masks[position] = indexed.transpose(values[child]) if reverse else values[child]
        table = indexed.blocks.compile_table([masks[i:i+3] for i in (0,3,6)],meter)
        meter.visit('project_compiled_branch', 27)
        return sum(1<<i for i,extension in enumerate(table) if extension is None)


@dataclass(frozen=True)
class CoreTable:
    assignments: int
    columns: tuple
    chunks: int
    words: int

    def decide(self, values, meter):
        possible = self.assignments
        for child,codes in self.columns:
            mask = values[child]
            meter.visit('intersect_marked_core_column', 6+(5+self.chunks)*mask.bit_count())
            possible &= ~joint.single.union_rows(mask,codes)
            if not possible:
                break
        return bool(possible)


def compile_small_core(size, roots, meter):
    # At most 81 assignments (two logical 64-bit words per column).
    variable = [(u,v,child) for u,v,child,_ in roots if child is not None]
    fixed = [(u,v,mask) for u,v,child,mask in roots if child is None]
    chunks = (3**size+63)//64
    words = 10+chunks+len(variable)*(10+9*chunks)
    meter.reserve(words)
    columns = [[0]*9 for _ in variable]
    valid = 0
    for i,w in enumerate(product(indexed.DIGITS,repeat=size)):
        meter.visit('compile_marked_core_assignment',4+6*len(fixed))
        if any(mask & (1<<(3*w[u]+w[v])) for u,v,mask in fixed):
            continue
        bit = 1<<i
        valid |= bit
        meter.visit('record_marked_core_columns',3+(5+chunks)*len(variable))
        for (u,v,_),row in zip(variable,columns):
            row[3*w[u]+w[v]] |= bit
    bound = tuple((child,tuple(row)) for (_,_,child),row in zip(variable,columns))
    return CoreTable(valid,bound,chunks,words)


@dataclass(frozen=True)
class MarkedProfile:
    arity: int
    core_size: int
    steps: tuple
    # A root with no changing input stores its constant forbidden mask.
    roots: tuple
    core_table: object
    words: int

    def decide(self, masks, meter):
        """Decide arbitrary replacements in the input port order, without the source."""
        if len(masks)!=self.arity:
            raise ValueError('wrong number of replacement masks')
        with indexed.workspace(meter):
            meter.reserve(2*(self.arity+len(self.steps))+10*len(self.roots)+32)
            meter.visit('read_marked_masks', 5*self.arity)
            for mask in masks:
                joint.validate_mask(mask)
            values = list(masks)
            for step in self.steps:
                values.append(step.mask(values,meter))
            if self.core_table is not None:
                return self.core_table.decide(values,meter)
            meter.visit('bind_marked_residual', 8*len(self.roots))
            roots = [(u,v,indexed.Edge((),fixed if child is None else values[child]))
                     for u,v,child,fixed in self.roots]
            return indexed.residual_model(self.core_size,roots,meter) is not None


def compile_marked(index, named_scopes, meter, *, core_scheme='residual'):
    """Eliminate unmarked subtrees and collapse maximal one-child paths to single transfers."""
    if core_scheme not in ('residual','orbit','forest','factors','structure','generators','abelian','abelian-table','group','latin-tree','count-layer','weight-set','block-counts','quadratic','quadratic-edits','cubic','cubic-core'):
        raise ValueError('unknown marked core scheme')
    with index.lock, indexed.workspace(meter):
        arity = len(named_scopes)
        active = {}
        steps = []
        bank = {}
        owned = 12

        def emit(step, words):
            nonlocal owned
            meter.reserve(words)
            owned += words
            steps.append(step)
            return arity+len(steps)-1

        # A reference carries an unmaterialized transfer from the current port
        # to a register. Adjacent one-child blocks only update that transfer.
        def flush(ref):
            child,rows = ref
            if rows == joint.IDENTITY:
                return child
            return emit(Transfer(child,rows),20)

        def contribute(slot, original, ref):
            meter.reserve(32)
            meter.visit('bind_marked_contributor', 11)
            active.setdefault(slot,[]).append((original,ref))

        def aggregate(slot):
            parts = active.pop(slot)
            counts = list(slot.counts)
            for mask,_ in parts:
                meter.visit('remove_marked_support', 40)
                for j in range(9):
                    counts[j] -= (mask>>j)&1
            fixed = sum(1<<j for j,n in enumerate(counts) if n)
            if len(parts)==1:
                child,rows = parts[0][1]
                if fixed:
                    meter.visit('filter_compiled_arm', 28)
                    rows = tuple(0 if fixed&(1<<i) else row for i,row in enumerate(rows))
                result = child,rows
            else:
                children = tuple(flush(ref) for _,ref in parts)
                result = emit(Conjunction(fixed,children),12+2*len(children)),joint.IDENTITY
            meter.release(32*len(parts))
            return result

        for i,scope in enumerate(named_scopes):
            meter.visit('bind_named_marked_scope', 12)
            if scope not in index.source or index.slots[scope] in active:
                raise ValueError('expected distinct canonical source scopes')
            contribute(index.slots[scope],index.source[scope],(i,joint.IDENTITY))
        for block in index.history:
            meter.visit('find_marked_block_inputs', 25)
            selected = [(3*j+i,slot,reverse) for j,row in enumerate(block.edges)
                        for i,(slot,reverse) in enumerate(row) if slot in active]
            if not selected:
                continue
            if len(selected)==1:
                _,slot,_ = selected[0]
                child,rows = aggregate(slot)
                meter.reserve(256)
                frame = joint.Frame(block,bank,meter)
                binding = frame.slot_info[slot][1]
                rows = binding if rows == joint.IDENTITY else joint.compose(binding,rows,meter)
                meter.release(256)
                ref = child,rows
            else:
                original = []
                for row in block.edges:
                    for slot,reverse in row:
                        meter.visit('retain_marked_branch_port', 35 if reverse else 5)
                        original.append(indexed.transpose(slot.mask) if reverse else slot.mask)
                inputs = tuple((pos,flush(aggregate(slot)),reverse) for pos,slot,reverse in selected)
                ref = emit(Branch(tuple(original),inputs),26+6*len(inputs)),joint.IDENTITY
            contribute(block.output,block.mask,ref)
        roots = []
        meter.reserve(8*len(index.roots)+12)
        owned += 8*len(index.roots)+12
        meter.visit('retain_marked_roots', 8*len(index.roots))
        for u,v,slot in index.roots:
            child = flush(aggregate(slot)) if slot in active else None
            roots.append((u,v,child,slot.mask if child is None else 0))
        if active:
            raise AssertionError('unconsumed marked input')
        core_table = None
        if core_scheme!='residual':
            core_table = boundary.compile_boundary_core(len(index.live),roots,core_scheme,meter)
        if core_table is None and len(index.live)<=4:
            core_table = compile_small_core(len(index.live),roots,meter)
        if core_table is not None:
            owned += core_table.words - (8*len(roots)+12)
            roots = ()
        profile = MarkedProfile(arity,len(index.live),tuple(steps),tuple(roots),core_table,owned)
    meter.reserve(owned)
    return profile


class RawMarkedQueries:
    """Bind signed changes on a fixed list of named ports to a frozen mask profile."""
    def __init__(self, stream, clauses, meter, *, core_scheme='residual'):
        with stream.index.lock:
            self.stream = stream
            self.revision = stream.index.revision
            self.token = stream.index.trial_token
            self.positions = {}
            self.base_masks = []
            for clause in clauses:
                _,edge,_,_,_ = stream._bind(clause,True,self.revision,meter)
                scope,_ = joint.single.named_bit(edge)
                if scope in self.positions:
                    raise ValueError('each compiled raw scope must be named once')
                meter.reserve(14)
                meter.visit('index_compiled_raw_port', 18)
                self.positions[scope] = len(self.base_masks)
                self.base_masks.append(stream.index.source[scope])
            self.profile = compile_marked(stream.index,self.positions,meter,core_scheme=core_scheme)
            meter.reserve(12)
            self.words = stream.index.words+self.profile.words+14*len(self.positions)+12

    def request_meter(self, limits):
        return indexed.Meter(history=self.words,limits=limits)

    def answer(self, edits, meter, *, witness=False):
        with self.stream.index.lock:
            if self.token is not self.stream.index.trial_token:
                raise ValueError('raw profile belongs to a different hypothetical revision')
            with self.stream._batch_masks(edits,self.revision,meter) as changes:
                meter.reserve(len(self.base_masks)+8)
                meter.visit('align_raw_batch_masks',len(self.base_masks)+8*len(changes))
                masks = self.base_masks.copy()
                for scope,mask in changes.items():
                    if scope not in self.positions:
                        if mask!=self.stream.index.source[scope]:
                            raise ValueError('change outside compiled raw ports')
                    else:
                        masks[self.positions[scope]] = mask
                ok = self.profile.decide(masks,meter)
                if not ok or not witness:
                    return ok,None
                with self.stream.index.trial_masks(changes,self.revision,meter):
                    info,placement = self.stream.answer(meter)
                if info['verdict']!='sat' or placement is None:
                    raise AssertionError('compiled decision disagrees with checked raw witness')
                return True,placement
