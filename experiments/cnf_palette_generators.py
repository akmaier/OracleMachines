"""Recover exact generators from distinct, unordered, verified not-all-equal scopes."""
from dataclasses import dataclass

from . import cnf_palette_single_edit as single

indexed = single.indexed


@dataclass(frozen=True)
class ScopeProducts:
    # The enclosing factor stores the vertex names in cell order.
    ends: tuple
    boxes: tuple

    @property
    def words(self):
        return 6 + len(self.ends) + sum(4 + len(box) for box in self.boxes)

    def point(self, colors, meter):
        with indexed.workspace(meter):
            meter.reserve(len(self.ends) + 4)
            meter.visit('collect_product_colors', 5 * len(colors) + 3 * len(self.ends))
            masks = []
            start = 0
            for end in self.ends:
                mask = 0
                for pos in range(start, end):
                    mask |= 1 << colors[pos]
                masks.append(mask)
                start = end
            for box in self.boxes:
                common = 7
                for cell in box:
                    meter.visit('intersect_product_colors', 3)
                    common &= masks[cell]
                    if not common:
                        break
                if common:
                    return False
            return True


def recover_products(scopes, arity, meter):
    """Vertices with equal open links are interchangeable in every scope."""
    with indexed.workspace(meter):
        entries = len(scopes) * arity
        meter.reserve((arity + 20) * entries + 16)
        meter.visit('construct_open_links', (4 * arity + 12) * entries)
        links = {}
        for edge in scopes:
            for i, v in enumerate(edge):
                links.setdefault(v, set()).add(edge[:i] + edge[i + 1:])
        meter.visit('classify_open_links', 8 * entries + (4 + len(links).bit_length()) * len(links))
        cells = {}
        for v in sorted(links):
            cells.setdefault(frozenset(links[v]), []).append(v)
        if len(cells) == len(links):
            return None
        position = {}
        names, ends = [], []
        for i, cell in enumerate(cells.values()):
            names.extend(cell)
            ends.append(len(names))
            position.update((v, i) for v in cell)
        meter.visit('quotient_scopes', (8 + arity.bit_length()) * entries)
        boxes = {tuple(sorted(position[v] for v in edge)) for edge in scopes}
        meter.visit('order_product_boxes', arity * (1 + len(boxes).bit_length()) * len(boxes))
        return tuple(names), ScopeProducts(tuple(ends), tuple(sorted(boxes)))


@dataclass(frozen=True)
class CyclicScopes:
    # Names in the enclosing factor are ordered first by shore, then by residue.
    modulus: int

    @property
    def words(self):
        return 4

    def point(self, colors, meter):
        m = self.modulus
        limbs = (m + 63) // 64
        with indexed.workspace(meter):
            meter.reserve(8 * limbs + 8)
            meter.visit('allocate_residue_mask', limbs + 1)
            full = (1 << m) - 1
            for color in indexed.DIGITS:
                sums = 1  # Empty-prefix sum zero.
                for start in range(0, len(colors), m):
                    following = 0
                    for residue in range(m):
                        meter.visit('read_cyclic_color', 3)
                        if colors[start + residue] == color:
                            meter.visit('rotate_residue_set', 8 * limbs + 2)
                            following |= ((sums << residue) & full) | (sums >> (m - residue))
                            if following == full:
                                break
                    sums = following
                    if not sums:
                        break
                if sums & 1:
                    return False
            return True


def transversal_lines(scopes, arity, meter):
    """Recover a total transversal function and its coordinate lines inside a caller workspace."""
    if arity < 3 or arity - 1 >= len(scopes).bit_length():
        return None
    entries = len(scopes) * arity
    meter.reserve(4 * entries + 16)
    meter.visit('collect_cyclic_names', 4 * entries)
    vertices = {v for edge in scopes for v in edge}
    m, remainder = divmod(len(vertices), arity)
    if remainder or m < 2 or m ** (arity - 1) != len(scopes):
        return None

    # In a group law every cross-shore pair occurs and no within-shore pair does.
    # Build pair sets sparsely and charge only for new incidences.
    neighbors = {v: set() for v in vertices}
    for edge in scopes:
        for v in edge:
            meter.visit('read_scope_pairs', 4 * arity)
            for u in edge:
                if u != v and u not in neighbors[v]:
                    meter.reserve(6)
                    neighbors[v].add(u)
    meter.visit('recover_cyclic_shores', 7 * sum(map(len, neighbors.values()))
                + (4 + len(vertices).bit_length()) * len(vertices))
    groups = {}
    for v in sorted(vertices):
        groups.setdefault(frozenset(neighbors[v]), []).append(v)
    shores = tuple(groups.values())
    if len(shores) != arity or any(len(group) != m for group in shores):
        return None

    meter.reserve((arity + 10) * len(scopes) + 20 * len(vertices) + 12)
    role = {v: i for i, group in enumerate(shores) for v in group}
    output = {}
    for edge in scopes:
        meter.visit('verify_transversal_function', 12 * arity)
        row = [None] * arity
        for v in edge:
            row[role[v]] = v
        if None in row:
            return None
        key = tuple(row[:-1])
        if key in output:
            return None
        output[key] = row[-1]

    # Each coordinate line through base translates one input alphabet onto the output.
    base = [group[0] for group in shores[:-1]]
    origin = output[tuple(base)]
    lines = []
    for i, group in enumerate(shores[:-1]):
        meter.visit('recover_coordinate_line', (5 + 2 * arity) * m)
        line = {}
        for v in group:
            base[i] = v
            line[v] = output[tuple(base)]
        base[i] = group[0]
        if len(set(line.values())) != m:
            return None
        lines.append(line)
    return shores, output, base, origin, lines


def recover_cyclic(scopes, arity, meter):
    """Recover a shuffled cyclic addition table and verify every listed scope."""
    with indexed.workspace(meter):
        frame = transversal_lines(scopes, arity, meter)
        if frame is None:
            return None
        shores, output, base, origin, lines = frame
        m = len(shores[0])
        # Try translations along the second coordinate. A generator visits all m labels.
        inverse_first = {y: x for x, y in lines[0].items()}
        for shift in shores[1]:
            current = origin
            rank = {}
            base[1] = shift
            while current not in rank:
                meter.visit('follow_cyclic_translation', 2 * arity + 8)
                rank[current] = len(rank)
                base[0] = inverse_first[current]
                current = output[tuple(base)]
            if current == origin and len(rank) == m:
                break
        else:
            return None

        residues = {v: rank[y] for line in lines for v, y in line.items()}
        residues.update((y, (-r) % m) for y, r in rank.items())
        for edge in scopes:
            meter.visit('certify_zero_sum_scope', 5 * arity)
            if sum(residues[v] for v in edge) % m:
                return None
        meter.visit('bind_verified_residues', (3 + m.bit_length()) * (arity * m))
        names = tuple(v for group in shores for v in sorted(group, key=residues.__getitem__))
        return names, CyclicScopes(m)


def compress_factors(table, meter, arithmetic=recover_cyclic):
    """Replace pure NAE buckets only when their standalone representation shrinks."""
    with indexed.workspace(meter):
        meter.reserve(16 * len(table.factors) + 16)
        meter.visit('bucket_nae_scopes', 8 * len(table.factors) + 1)
        buckets = {}
        for scope, nonmono, local in table.factors:
            if nonmono and local is None and len(scope) >= 2:
                buckets.setdefault(len(scope), []).append(scope)
        replacements = {}
        words = table.words
        for arity, scopes in buckets.items():
            if len(scopes) < 2:
                continue
            original = (8 + arity) * len(scopes)
            # A group law has singleton open-link classes. Try arithmetic after products.
            for recover in (recover_products, arithmetic):
                try:
                    candidate = recover(scopes, arity, meter)
                except indexed.frontier.packed.LimitReached as stop:
                    if recover is recover_products and stop.resource == 'storage':
                        continue  # Arithmetic recovery has a different workspace requirement.
                    raise
                if candidate is None:
                    continue
                names, evaluator = candidate
                cost = 8 + len(names) + evaluator.words
                if cost < original:
                    replacements[arity] = (names, False, evaluator)
                    words += cost - original
                    meter.reserve(cost)
                    break
        if not replacements:
            return table
        factors = []
        emitted = set()
        for factor in table.factors:
            scope, nonmono, local = factor
            arity = len(scope)
            if nonmono and local is None and arity in replacements:
                if arity not in emitted:
                    factors.append(replacements[arity])
                    emitted.add(arity)
            else:
                factors.append(factor)
        return type(table)(table.width, tuple(factors), words)
