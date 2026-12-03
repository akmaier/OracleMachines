"""Compile independent same-scope queries relative to one acquired ternary graph."""
from dataclasses import dataclass
from itertools import product

from . import cnf_palette_block_index as indexed

FULL = (1 << 9) - 1
IDENTITY = tuple(1 << i for i in range(9))
DIGITS = indexed.DIGITS


def local_responses(key, meter):
    """For each omitted edge and terminal tuple, collect feasible values on the omitted edge."""
    answers = [[0] * 9 for _ in range(9)]
    constraints = [(left, 3 + spoke, mask) for spoke, row in enumerate(key)
                   for left, mask in enumerate(row)]
    for assignment in product(DIGITS, repeat=6):
        terminal = 3 * assignment[0] + assignment[1]
        failed = None
        meter.visit('enumerate_local_assignment', 9)
        for i, (u, v, mask) in enumerate(constraints):
            meter.visit('check_local_constraint', 6)
            if mask & (1 << (3 * assignment[u] + assignment[v])):
                if failed is not None:
                    break
                failed = i
        else:
            # With zero failures the assignment survives any single omission.
            for i in range(9) if failed is None else (failed,):
                u, v, _ = constraints[i]
                meter.visit('record_local_response', 7)
                answers[i][terminal] |= 1 << (3 * assignment[u] + assignment[v])
    return tuple(tuple(row) for row in answers)


def pair_codes(left, right, reverse=False):
    return [3*b+a if reverse else 3*a+b for a in left for b in right]


def union_rows(mask, rows):
    result = 0
    while mask:
        bit = mask & -mask
        result |= rows[bit.bit_length()-1]
        mask ^= bit
    return result


def with_other_contributors(rows, slot, own_mask, meter):
    """Values forbidden by a different producer stay forbidden under the omission."""
    meter.visit('intersect_other_supports', 42)
    others = sum(1 << i for i, count in enumerate(slot.counts)
                 if count > ((own_mask >> i) & 1))
    return tuple(row & ~others for row in rows) if others else rows


def named_bit(edge):
    u, a, v, b = edge
    if any(type(x) is not int for x in (u, a, v, b)) or a not in DIGITS or b not in DIGITS:
        raise ValueError('invalid named ternary pair')
    if u > v:
        u, a, v, b = v, b, u, a
    return (u, v), 1 << (3*a+b)


@dataclass(frozen=True)
class ScopeResponse:
    root: tuple
    original: int
    rows: tuple


class RootEffects:
    """Map all replacements of a single source relation to its exact residual edge mask."""

    def __init__(self, index, meter):
        self.scopes = {}
        self.roots = {}
        # The result owns its summaries. A later edit to index cannot change this snapshot.
        with index.lock:
            self._build(index, meter)

    def _build(self, index, meter):
        start = meter.live
        meter.reserve(24)
        scratch = 12 * len(index.history) + 32
        meter.reserve(scratch)
        internal = {block.output for block in index.history}
        contexts = {}
        templates = {}

        def emit(scope, slot, root, rows):
            nonlocal scratch
            meter.visit('route_scope_context', 8)
            if slot in internal:
                # The same context may be read by several producers.
                contexts[slot] = (root, rows)
                meter.reserve(24)
                scratch += 24
            if scope in index.source:
                original = index.source[scope]
                meter.reserve(28)
                rows = with_other_contributors(rows, slot, original, meter)
                self.scopes[scope] = ScopeResponse(root, original, rows)

        for i, j, slot in index.roots:
            scope = (index.live[i], index.live[j])
            meter.reserve(10)
            meter.visit('seed_root_context', 6)
            self.roots[scope] = slot.mask
            emit(scope, slot, scope, IDENTITY)

        for block in reversed(index.history):
            root, rows = contexts[block.output]
            parent = with_other_contributors(rows, block.output, block.mask, meter)
            nodes, domains, key = block.description(meter)
            meter.visit('lookup_response_template', 24)
            if key not in templates:
                meter.reserve(160)
                scratch += 160
                templates[key] = local_responses(key, meter)
            local = templates[key]
            terminal_codes = pair_codes(domains[0], domains[1])
            for spoke in range(3, 6):
                for left in range(3):
                    u, v = nodes[left], nodes[spoke]
                    scope = indexed.pair(u, v)
                    target_codes = pair_codes(domains[left], domains[spoke], u > v)
                    bits = [1 << code for code in target_codes]
                    transported = [0] * 9
                    table = local[3*(spoke-3)+left]
                    meter.visit('transport_response', 76 + 8*sum(mask.bit_count() for mask in table))
                    for terminal, allowed in zip(terminal_codes, table):
                        transported[terminal] = union_rows(allowed, bits)
                    meter.visit('compose_response', 23 + 8*sum(mask.bit_count() for mask in parent))
                    rows = tuple(union_rows(mask, transported) for mask in parent)
                    emit(scope, index.slots[scope], root, rows)
        if len(self.scopes) != len(index.source):
            raise AssertionError('missing a source context')
        self.template_count = len(templates)
        meter.release(scratch)
        self.words = meter.live - start

    def request_meter(self, limits):
        return indexed.Meter(history=self.words, limits=limits)

    def flip(self, edge, meter):
        meter.visit('bind_single_root_flip', 18)
        scope, bit = named_bit(edge)
        entry = self.scopes[scope]
        return self.replace(*scope, entry.original ^ bit, meter)

    def replace(self, u, v, mask, meter):
        if any(type(x) is not int for x in (u, v, mask)) or not 0 <= mask <= FULL:
            raise ValueError('invalid scope replacement')
        meter.visit('lookup_single_root_effect', 29 if u < v else 59)
        if u > v:
            u, v, mask = v, u, indexed.transpose(mask)
        entry = self.scopes[u, v]
        forbidden = sum(1 << terminal for terminal, row in enumerate(entry.rows) if not row & ~mask)
        return entry.root, forbidden


def residual_contexts(roots, meter):
    """Pay for every assignment on the vertices incident to a residual edge."""
    with indexed.workspace(meter):
        meter.reserve(34 * len(roots) + 12)
        meter.visit('index_residual_responses', 15 * len(roots) + 1)
        vertices = {}
        edges = []
        allowed = {scope: 0 for scope in roots}
        for (u, v), mask in roots.items():
            i = vertices.setdefault(u, len(vertices))
            j = vertices.setdefault(v, len(vertices))
            edges.append(((u, v), i, j, mask))
        baseline = False
        for assignment in product(DIGITS, repeat=len(vertices)):
            meter.visit('enumerate_root_assignment', 3 + len(vertices))
            failed = None
            for edge in edges:
                _, i, j, mask = edge
                meter.visit('check_root_constraint', 6)
                if mask & (1 << (3*assignment[i]+assignment[j])):
                    if failed is not None:
                        break
                    failed = edge
            else:
                baseline |= failed is None
                for scope, i, j, _ in edges if failed is None else (failed,):
                    meter.visit('record_root_response', 7)
                    allowed[scope] |= 1 << (3*assignment[i]+assignment[j])
        return allowed, baseline


def bind_decision(scopes, bank, scope, original, outside, meter):
    """Retain one immutable mask pair per distinct value, plus the named-scope lookup."""
    meter.reserve(8)
    meter.visit('intern_scope_profile', 9)
    code = (original << 9) | outside
    record = bank.get(code)
    if record is None:
        meter.reserve(11)  # Four words for the record and seven temporary bank words.
        record = bank[code] = (original, outside)
    scopes[scope] = record


class DecisionProfiles:
    """Keep the original mask and nine bits of outside feasibility per named source scope."""

    def __init__(self, effects, meter):
        start = meter.live
        meter.reserve(12 * len(effects.roots) + 20)
        external, self.baseline = residual_contexts(effects.roots, meter)
        self.scopes = {}
        bank = {}
        for scope, response in effects.scopes.items():
            context = external[response.root]
            meter.visit('project_single_decision', 10 + 8*context.bit_count())
            allowed = union_rows(context, response.rows)
            if bool(allowed & ~response.original) != self.baseline:
                raise AssertionError('single-scope profile disagrees with unedited decision')
            bind_decision(self.scopes, bank, scope, response.original, allowed, meter)
        self.record_count = len(bank)
        meter.release(12 * len(effects.roots) + 7*len(bank))
        self.words = meter.live - start

    def request_meter(self, limits):
        return indexed.Meter(history=self.words, limits=limits)

    def flip(self, edge, meter):
        meter.visit('lookup_single_decision', 22)
        scope, bit = named_bit(edge)
        original, allowed = self.scopes[scope]
        return bool(allowed & ~(original ^ bit))

    def replace(self, u, v, mask, meter):
        if any(type(x) is not int for x in (u, v, mask)) or not 0 <= mask <= FULL:
            raise ValueError('invalid scope replacement')
        meter.visit('lookup_replacement_decision', 14 if u < v else 44)
        if u > v:
            u, v, mask = v, u, indexed.transpose(mask)
        return bool(self.scopes[u, v][1] & ~mask)


def certify_transitions(key, table, meter):
    """Check the two nonempty outside-context transitions in normalized coordinates."""
    terminal = sum(1 << i for i, extension in enumerate(table) if extension is None)
    if terminal not in indexed.blocks.MATCHINGS:
        raise ValueError('output is not a ternary matching')
    local = local_responses(key, meter)
    for mask, rows in zip((m for row in key for m in row), local):
        meter.visit('certify_clean_transition', 92)
        if (mask not in indexed.blocks.MATCHINGS or union_rows(terminal, rows) != mask
                or union_rows(FULL ^ terminal, rows) != FULL):
            raise ValueError('block lacks the clean omission transitions')


def aligned_color_frames(n, roots, meter):
    """Return each vertex's local names for global colors, or None on a conflict."""
    meter.reserve(14*n + 14*len(roots) + 10)
    meter.visit('index_root_matchings', 5*n)
    neighbors = [[] for _ in range(n)]
    for u, v, slot in roots:
        meter.visit('align_root_matching', 28)
        perm = indexed.blocks.MATCHINGS.get(slot.mask)
        if perm is None:
            return None
        neighbors[u].append((v,perm))
        neighbors[v].append((u,tuple(perm.index(d) for d in DIGITS)))
    frames = [None] * n
    for start in range(n):
        if frames[start] is not None:
            continue
        frames[start] = DIGITS
        stack = [start]
        while stack:
            u = stack.pop()
            for v, perm in neighbors[u]:
                meter.visit('verify_relative_root_names', 13)
                frame = tuple(perm[d] for d in frames[u])
                if frames[v] is None:
                    frames[v] = frame
                    stack.append(v)
                elif frames[v] != frame:
                    return None
    return frames


def has_global_color_names(index, meter):
    """Align root matchings, including around odd cycles, without asking for a coloring."""
    with indexed.workspace(meter):
        return aligned_color_frames(len(index.live), index.roots, meter) is not None


def clean_root_contexts(index, roots, meter, *, exact=False):
    """Use certified color symmetry. Exact contexts also check equality on expanded SAT edges."""
    if not has_global_color_names(index, meter):
        external, baseline = residual_contexts(roots, meter)
        return external, baseline, 'enumeration', 0
    with indexed.workspace(meter):
        meter.reserve(8*len(roots) + 12)
        meter.visit('prepare_symmetric_root_trials', 4*len(roots)+1)
        trials = list(index.roots)
        with indexed.workspace(meter):
            baseline = indexed.residual_model(len(index.live), trials, meter) is not None
        calls = 1
        external = {}
        for pos, (u,v,slot) in enumerate(index.roots):
            scope = (index.live[u], index.live[v])
            meter.visit('route_symmetric_edge', 12)
            unequal = FULL ^ slot.mask if baseline else 0
            if baseline and not exact and scope not in index.source:
                # The verified local transition sends any superset of these six
                # tuples to FULL on every child. No equality trial is necessary.
                external[scope] = unequal
                continue
            with indexed.workspace(meter):
                meter.visit('prepare_root_edge_replacement', 5)
                new_mask = FULL ^ slot.mask if baseline else 0
                trials[pos] = (u, v, indexed.Edge((),new_mask))
                equal_feasible = indexed.residual_model(len(index.live), trials, meter) is not None
            trials[pos] = (u,v,slot)
            calls += 1
            external[scope] = unequal | (slot.mask if equal_feasible else 0)
        return external, baseline, 'color-symmetry', calls


class CleanDecisionProfiles(DecisionProfiles):
    """Propagate only empty, matching or full contexts beneath a certified clean block."""

    def __init__(self, index, meter):
        with index.lock:
            self._build(index, meter)

    def _build(self, index, meter):
        start = meter.live
        scratch = 32*len(index.history) + 24*len(index.roots) + 16
        meter.reserve(scratch + 20)
        internal = set()
        for block in index.history:
            scope = block.nodes[:2]
            meter.visit('check_unique_scope_producer', 6)
            if scope in index.source or scope in internal:
                raise ValueError('multiple producers for a clean scope')
            internal.add(scope)
        roots = {(index.live[i], index.live[j]):slot.mask for i,j,slot in index.roots}
        meter.visit('read_clean_residual', 6*len(roots))
        external, self.baseline, self.root_method, self.root_calls = clean_root_contexts(index, roots, meter)
        self.scopes = {}
        contexts = {}
        certified = set()
        bank = {}

        def emit(scope, mask, outside):
            meter.visit('store_clean_context', 9)
            if scope in index.source:
                bind_decision(self.scopes, bank, scope, mask, outside, meter)
            else:
                contexts[scope] = outside

        for scope, mask in roots.items():
            emit(scope, mask, external[scope])
        for block in reversed(index.history):
            scope = block.nodes[:2]
            outside = contexts[scope]
            _, _, key = block.description(meter)
            meter.visit('lookup_clean_transitions', 24)
            if key not in certified:
                certify_transitions(key, block.record[2], meter)
                meter.reserve(36)
                scratch += 36
                certified.add(key)
            if outside and outside != block.mask and (outside & ~block.mask) != (FULL ^ block.mask):
                raise ValueError('root context does not admit a clean transition')
            for j, row in enumerate(block.edges):
                for i, (slot, _) in enumerate(row):
                    child = indexed.pair(block.nodes[i], block.nodes[3+j])
                    if not outside:
                        allowed = 0
                    elif outside == block.mask:
                        allowed = slot.mask
                    else:
                        allowed = FULL
                    emit(child, slot.mask, allowed)
        if len(self.scopes) != len(index.source):
            raise AssertionError('missing a clean source context')
        self.template_count = len(certified)
        self.record_count = len(bank)
        meter.release(scratch + 7*len(bank))
        self.words = meter.live - start


class RawDecisionQueries:
    """Independent signed binary-clause edits on the captured revision of a raw stream."""

    def __init__(self, stream, meter, *, clean=False):
        with stream.index.lock:
            self.stream = stream
            self.revision = stream.index.revision
            self.trial_token = stream.index.trial_token
            if clean:
                self.profiles = CleanDecisionProfiles(stream.index, meter)
            else:
                effects = RootEffects(stream.index, meter)
                self.profiles = DecisionProfiles(effects, meter)
                meter.release(effects.words)
            meter.reserve(8)
            self.words = stream.index.words + self.profiles.words + 8

    def request_meter(self, limits):
        return indexed.Meter(history=self.words, limits=limits)

    def query(self, clause, add, meter):
        with self.stream.index.lock:
            if self.trial_token is not self.stream.index.trial_token:
                raise ValueError('raw query belongs to a different hypothetical source')
            _, edge, _, old, new = self.stream._bind(clause, add, self.revision, meter)
            if bool(old) != bool(new):
                return self.profiles.flip(edge, meter)
            meter.visit('reuse_unchanged_decision', 1)
            return self.profiles.baseline

    def checked_answer(self, clause, add, meter):
        """Return the hypothetical verdict and a source-checked placement for SAT."""
        with self.stream.index.lock:
            if not self.query(clause, add, meter):
                return False, None
            result, placement = self.stream.trial_answer(clause, add, self.revision, meter)
            if result['verdict'] != 'sat' or placement is None:
                raise AssertionError('the profile and witness solver disagree')
            return True, placement
