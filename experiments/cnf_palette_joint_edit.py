"""Two independent ternary scope replacements against a fixed, versioned base."""
from dataclasses import dataclass
from itertools import product

from . import cnf_palette_single_edit as single

indexed = single.indexed
FULL = single.FULL
IDENTITY = single.IDENTITY


def allowed_other(slot, original, meter, second=0):
    meter.visit('exclude_sibling_supports', 52)
    return sum(1 << i for i, count in enumerate(slot.counts)
               if count == ((original >> i) & 1) + ((second >> i) & 1))


def compose(rows, child, meter):
    meter.visit('compose_ternary_arm', 22 + 8*sum(row.bit_count() for row in rows))
    return tuple(single.union_rows(row, child) for row in rows)


def admitting(rows, forbidden):
    return sum(1 << i for i, row in enumerate(rows) if row & ~forbidden)


def validate_mask(mask):
    if type(mask) is not int or not 0 <= mask <= FULL:
        raise ValueError('invalid ternary replacement mask')


@dataclass(frozen=True)
class Arm:
    rows: tuple
    # At a conjunction this is the original producer's mask. At a block or
    # residual join, slot is the aggregate input whose feasible values rows describe.
    original: int
    slot: object


@dataclass(frozen=True)
class JointProfile:
    rows: tuple
    join: str

    def allows(self, first, second, meter):
        validate_mask(first)
        validate_mask(second)
        meter.visit('query_joint_profile', 34)
        return bool(admitting(self.rows, second) & ~first)


class Frame:
    def __init__(self, block, bank, meter):
        nodes, domains, key = block.description(meter)
        meter.visit('retrieve_one_hole_transfers', 24)
        if key not in bank:
            meter.reserve(160)
            bank[key] = single.local_responses(key, meter)
        self.slot_info = {}
        self.inputs = []
        self.native_masks = []
        # Store edges in the block's original (left vertex, spoke) coordinates.
        # Each transfer uses sorted source IDs at both its ends.
        terminal_codes = single.pair_codes(domains[0], domains[1])
        for spoke in range(3, 6):
            original_spoke = block.nodes.index(nodes[spoke])
            for left in range(3):
                slot, reverse = block.edges[original_spoke-3][left]
                codes = single.pair_codes(domains[left], domains[spoke], reverse)
                bits = [1 << code for code in codes]
                native = [0]*9
                table = bank[key][3*(spoke-3)+left]
                meter.visit('bind_joint_transfer', 85 + 8*sum(row.bit_count() for row in table))
                for t, row in zip(terminal_codes, table):
                    native[t] = single.union_rows(row, bits)
                pos = 3*(original_spoke-3)+left
                self.slot_info[slot] = pos, tuple(native)

        for j, row in enumerate(block.edges):
            for i, (slot, reverse) in enumerate(row):
                self.inputs.append((i, j+3, reverse))
                self.native_masks.append(indexed.transpose(slot.mask) if reverse else slot.mask)
                meter.visit('copy_joint_input', 35 if reverse else 5)

    def port(self, slot):
        return self.slot_info[slot][0]

    def meeting_table(self, first, second, outside, meter):
        """Enumerate both omitted inputs together, conditioned on their actual exterior."""
        a, b = self.port(first), self.port(second)
        rows = [0]*9
        for assignment in product(indexed.DIGITS, repeat=6):
            meter.visit('try_joint_local_model', 9)
            if not outside & (1 << (3*assignment[0]+assignment[1])):
                continue
            for i, ((u,v,_), mask) in enumerate(zip(self.inputs, self.native_masks)):
                meter.visit('check_joint_local_edge', 7)
                if i != a and i != b and mask & (1 << (3*assignment[u]+assignment[v])):
                    break
            else:
                x,y = (self.value(port,assignment) for port in (a,b))
                meter.visit('record_joint_local_model', 14)
                rows[x] |= 1 << y
        return tuple(rows)

    def value(self, port, assignment):
        u,v,reverse = self.inputs[port]
        return 3*assignment[v]+assignment[u] if reverse else 3*assignment[u]+assignment[v]

    def decide(self, first, second, left, right, outside, meter):
        masks = self.native_masks.copy()
        for slot, allowed in ((first,left),(second,right)):
            pos = self.port(slot)
            denied = FULL ^ allowed
            reverse = self.inputs[pos][2]
            meter.visit('replace_joint_local_input', 35 if reverse else 5)
            masks[pos] = indexed.transpose(denied) if reverse else denied
        table = indexed.blocks.compile_table([masks[i:i+3] for i in (0,3,6)], meter)
        meter.visit('check_joint_terminal_support', 24)
        return any(extension is not None and outside & (1<<t) for t,extension in enumerate(table))


def pinned_residual(vertex_count, rest, first, second, meter):
    """Read each feasible joint point by fixing both ports and checking the remaining core."""
    meter.reserve(8*len(rest)+52)
    meter.visit('prepare_joint_pins', 5*len(rest)+24)
    roots = [(u,v,indexed.Edge((),mask)) for u,v,mask in rest]
    left, right = indexed.Edge(()), indexed.Edge(())
    roots.extend([(*first,left), (*second,right)])
    rows = [0]*9
    for a,b in product(indexed.DIGITS, repeat=2):
        digits = {first[0]:a,first[1]:b}
        i = 3*a+b
        left.mask = FULL ^ (1<<i)
        for c,d in product(indexed.DIGITS, repeat=2):
            meter.visit('bind_joint_point', 13)
            if digits.get(second[0],c)!=c or digits.get(second[1],d)!=d:
                continue
            j = 3*c+d
            right.mask = FULL ^ (1<<j)
            with indexed.workspace(meter):
                if indexed.residual_model(vertex_count,roots,meter) is not None:
                    rows[i] |= 1<<j
    return tuple(rows)


def joint_residual(roots, first, second, meter, *, force_enumeration=False):
    # Isolated residual vertices can always be assigned. Work with incident vertices only.
    with indexed.workspace(meter):
        meter.reserve(24*len(roots)+20)
        meter.visit('bind_two_residual_omissions', 10*len(roots)+1)
        names = {}
        rest = []
        ports = {}
        for u,v,slot in roots:
            a = names.setdefault(u,len(names))
            b = names.setdefault(v,len(names))
            if slot is first or slot is second:
                ports[slot] = a,b
            else:
                rest.append((a,b,slot.mask))
        # At four vertices all complete assignments cost at most 81 trials.
        if len(names)>4 and not force_enumeration:
            return pinned_residual(len(names),rest,ports[first],ports[second],meter)
        x,y = ports[first]
        u,v = ports[second]
        rows = [0]*9
        for model in product(indexed.DIGITS, repeat=len(names)):
            meter.visit('try_joint_residual_model', 3+len(names))
            for a,b,mask in rest:
                meter.visit('check_joint_residual_edge', 6)
                if mask & (1<<(3*model[a]+model[b])):
                    break
            else:
                meter.visit('project_joint_residual_model', 11)
                rows[3*model[x]+model[y]] |= 1<<(3*model[u]+model[v])
        return tuple(rows)


class PairIndex:
    """On-demand joins on two paths in a recovered block hierarchy."""

    def __init__(self, index, meter):
        self.base = index
        with index.lock:
            self.revision = index.revision
            self.trial_token = index.trial_token
            start = meter.live
            root_masks = {(index.live[u], index.live[v]):slot.mask for u,v,slot in index.roots}
            meter.reserve(16*len(index.roots)+32)
            meter.visit('bind_joint_roots', 8*len(index.roots)+1)
            exterior, self.baseline, self.root_method, self.root_calls = single.clean_root_contexts(
                index, root_masks, meter, exact=True)
            self.root_locations = {slot:i for i,(_,_,slot) in enumerate(index.roots)}
            self.exterior = {}
            self.frames = {}
            for scope, mask in exterior.items():
                meter.reserve(8)
                self.exterior[index.slots[scope]] = mask
            bank = {}
            for block in reversed(index.history):
                meter.reserve(256)
                frame = Frame(block, bank, meter)
                self.frames[block] = frame
                outside = self.exterior[block.output] & allowed_other(block.output,block.mask,meter)
                for slot, (_, rows) in frame.slot_info.items():
                    meter.reserve(8)
                    meter.visit('descend_one_outside_context', 12+8*outside.bit_count())
                    self.exterior[slot] = single.union_rows(outside,rows)
            self.templates = len(bank)
            meter.release(160*len(bank) + 10*len(index.roots))
            self.words = index.words + meter.live-start

    def request_meter(self, limits):
        return indexed.Meter(history=self.words, limits=limits)

    def _check(self):
        if self.revision != self.base.revision or self.trial_token is not self.base.trial_token:
            raise ValueError('pair index belongs to a different source revision')

    def _path(self, scope, meter):
        if scope not in self.base.source:
            raise ValueError('unknown source scope or noncanonical endpoint order')
        slot = self.base.slots[scope]
        nodes = [slot]
        while slot.reader is not None:
            meter.reserve(4)
            meter.visit('route_joint_ancestor', 8)
            block = slot.reader
            slot = block.output
            nodes.extend((block,slot))
        return nodes

    def _arm(self, path, length, original, meter):
        rows = IDENTITY
        slot = path[0]
        for i in range(length):
            node = path[i]
            if i % 2 == 0:
                slot = node
                allowed = allowed_other(slot,original,meter)
                meter.visit('filter_joint_arm', 28)
                rows = tuple(row if allowed & (1<<t) else 0 for t,row in enumerate(rows))
            else:
                frame = self.frames[node]
                rows = compose(frame.slot_info[slot][1], rows, meter)
                original = node.mask
        return Arm(rows,original,slot)

    def _route(self, first, second, meter):
        if first == second:
            raise ValueError('joint replacements require two distinct scopes')
        a, b = self._path(first,meter), self._path(second,meter)
        i,j = len(a),len(b)
        join = None
        while i and j and a[i-1] is b[j-1]:
            meter.visit('find_first_common_node', 4)
            i -= 1
            j -= 1
            join = a[i]
        arms = (self._arm(a,i,self.base.source[first],meter), self._arm(b,j,self.base.source[second],meter))
        return join,arms

    def _outside(self, join, arms, meter):
        if isinstance(join,indexed.Edge):
            return self.exterior[join] & allowed_other(join,arms[0].original,meter,arms[1].original)
        return self.exterior[join.output] & allowed_other(join.output,join.mask,meter)

    def compile_pair(self, first, second, meter):
        """Build a standalone nine-row joint profile for the two ordered, canonical scopes."""
        with meter.attempt():
            meter.reserve(20)  # Owned output of nine row masks and its tuple header.
            return self._profile(first, second, meter)

    def _profile(self, first, second, meter):
        with self.base.lock, indexed.workspace(meter):
            self._check()
            join, arms = self._route(first, second, meter)
            a,b = arms
            if join is None:
                kind = 'residual'
                meeting = joint_residual(self.base.roots,a.slot,b.slot,meter)
            elif isinstance(join,indexed.Edge):
                kind = 'shared-scope'
                outside = self._outside(join,arms,meter)
                meeting = tuple((1<<t) & outside for t in range(9))
            else:
                kind = 'block'
                meeting = self.frames[join].meeting_table(a.slot,b.slot,self._outside(join,arms,meter),meter)
            right = compose(meeting, b.rows, meter)
            rows = [0]*9
            for left, reachable in zip(a.rows, right):
                meter.visit('distribute_joint_rows', 4+8*left.bit_count())
                while left:
                    bit = left & -left
                    rows[bit.bit_length()-1] |= reachable
                    left ^= bit
            return JointProfile(tuple(rows), kind)

    def decide(self, first, second, first_mask, second_mask, meter):
        """Compose just the requested masks. Solve the residual only when separate roots change."""
        validate_mask(first_mask)
        validate_mask(second_mask)
        with self.base.lock, indexed.workspace(meter):
            self._check()
            join, arms = self._route(first, second, meter)
            a,b = arms
            meter.visit('bind_two_replacements', 58)
            left,right = admitting(a.rows,first_mask),admitting(b.rows,second_mask)
            if join is None:
                roots = self.base.roots.copy()
                meter.reserve(5*len(roots)+16)
                meter.visit('copy_joint_residual', 4*len(roots)+12)
                for arm,allowed in ((a,left),(b,right)):
                    i = self.root_locations[arm.slot]
                    u,v,_ = roots[i]
                    roots[i] = u,v,indexed.Edge((),FULL^allowed)
                return indexed.residual_model(len(self.base.live),roots,meter) is not None
            outside = self._outside(join,arms,meter)
            if isinstance(join,indexed.Edge):
                return bool(left & right & outside)
            return self.frames[join].decide(a.slot,b.slot,left,right,outside,meter)


def rotations(index, meter):
    """Certify one simultaneous order-three permutation of the source palettes."""
    with indexed.workspace(meter):
        meter.reserve(12*index.n + 12*len(index.source)+12)
        meter.visit('index_source_rotations', 4*index.n)
        graph = [[] for _ in range(index.n)]
        transforms = {}
        for (u,v),mask in index.source.items():
            meter.visit('bind_rotation_relation', 10)
            if mask not in transforms:
                options = []
                for sign in (-1,1):
                    meter.visit('test_relation_rotation', 72)
                    shifted = sum(1 << (3*((a+1)%3) + ((b+sign)%3))
                                  for a,b in product(indexed.DIGITS, repeat=2) if mask & (1<<(3*a+b)))
                    if mask == shifted:
                        options.append(sign)
                transforms[mask] = options
            options = transforms[mask]
            if not options:
                raise ValueError('no free cyclic action on a source relation')
            if len(options) == 1:
                graph[u].append((v,options[0]))
                graph[v].append((u,options[0]))
        direction = [0]*index.n
        for start in range(index.n):
            if direction[start]:
                continue
            direction[start] = 1
            stack = [start]
            while stack:
                u = stack.pop()
                for v,sign in graph[u]:
                    meter.visit('check_rotation_cycle', 8)
                    target = direction[u]*sign
                    if not direction[v]:
                        direction[v] = target
                        stack.append(v)
                    elif direction[v] != target:
                        raise ValueError('incompatible source rotations')
        return tuple(direction)


# Orbits of ordered color pairs under simultaneous rotations in the two local frames.
ORBITS = {sign:tuple(sum(1 << (3*a + (b+sign*a)%3) for a in range(3)) for b in range(3))
          for sign in (-1,1)}


class RotationGuard:
    """Certify survival when some rotation of an old model avoids all new exclusions."""
    def __init__(self, index, meter):
        start = meter.live
        with index.lock:
            self.direction = rotations(index,meter)
            meter.reserve(index.n+12)
            self.profiles = single.CleanDecisionProfiles(index,meter)
        self.words = meter.live-start

    def request_meter(self, limits):
        return indexed.Meter(history=self.words, limits=limits)

    def decide(self, replacements, meter):
        """Return a certified Boolean, or None when a joint search is still needed."""
        worst = best_saving = 0
        relaxed = impossible = False
        for (u,v),mask in replacements.items():
            validate_mask(mask)
            meter.visit('bound_losses_under_rotations', 45)
            old, outside = self.profiles.scopes[u,v]
            impossible |= mask==FULL
            relaxed |= bool(old & ~mask)
            if self.profiles.baseline:
                feasible = outside & ~old
                losses = [(orbit & mask).bit_count() for orbit in ORBITS[self.direction[u]*self.direction[v]]
                          if orbit & feasible]
                worst += max(losses)
                best_saving = max(best_saving, max(losses)-min(losses))
        meter.visit('decide_rotation_bound', 8)
        if impossible or (not self.profiles.baseline and not relaxed):
            return False
        if self.profiles.baseline and worst-best_saving < 3:
            return True
        return None


class RawPairQueries:
    """Compile two distinct scopes named by raw signed clauses on one source revision."""
    def __init__(self, stream, first, second, meter):
        with stream.index.lock:
            self.stream = stream
            self.revision = stream.index.revision
            self.trial_token = stream.index.trial_token
            self.scopes = tuple(single.named_bit(stream._bind(clause,True,self.revision,meter)[1])[0]
                                for clause in (first,second))
            index = PairIndex(stream.index,meter)
            self.profile = index.compile_pair(*self.scopes,meter)
            meter.release(index.words-stream.index.words)
            meter.reserve(14)
            self.words = stream.index.words + 34

    def request_meter(self, limits):
        return indexed.Meter(history=self.words,limits=limits)

    def decide(self, first, second, meter):
        with self.stream.index.lock:
            if self.trial_token is not self.stream.index.trial_token:
                raise ValueError('raw pair belongs to a different hypothetical source')
            masks = []
            for (clause,add),expected in zip((first,second),self.scopes):
                _,edge,_,old,new = self.stream._bind(clause,add,self.revision,meter)
                scope, bit = single.named_bit(edge)
                meter.visit('bind_raw_joint_scope',16)
                if scope != expected:
                    raise ValueError('raw clause belongs to a different compiled scope')
                masks.append(self.stream.index.source[scope] ^ (bit if bool(old)!=bool(new) else 0))
            return self.profile.allows(*masks,meter)

    def checked_answer(self, first, second, meter):
        with self.stream.index.lock:
            if not self.decide(first,second,meter):
                return False,None
            with self.stream.trial(*first,self.revision,meter), self.stream.trial(*second,self.revision+1,meter):
                info,placement = self.stream.answer(meter)
                if placement is None or info['verdict']!='sat':
                    raise AssertionError('joint decision disagrees with checked raw assignment')
                return True,placement
