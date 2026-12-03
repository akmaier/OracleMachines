"""Recognize read-once trees of binary Latin operations in anonymous NAE scopes."""
from dataclasses import dataclass
from itertools import combinations

from . import cnf_palette_generators as shared

indexed = shared.indexed


@dataclass(frozen=True)
class LatinTree:
    order: int
    tables: tuple
    # Gate indices start after the input shores. The last shore is the output.
    gates: tuple

    @property
    def words(self):
        return 10 + 7*len(self.gates) + sum(4 + len(table) for table in self.tables)

    def point(self, colors, meter):
        m = self.order
        width = len(self.gates) + 2
        if len(colors) != width*m:
            raise ValueError('expected one color for each named Latin-tree symbol')
        with indexed.workspace(meter):
            meter.reserve((12*m + 16)*width + 12)
            all_symbols = set(range(m))
            for color in indexed.DIGITS:
                meter.visit('read_latin_tree_color', 5*m*width)
                sets = [{v for v in range(m) if colors[m*i+v] == color} for i in range(width)]
                if not all(sets):
                    continue
                target = sets.pop()
                for left, right, operation in self.gates:
                    a, b = sets[left], sets[right]
                    meter.visit('apply_latin_gate', 8)
                    if len(a) == m or len(b) == m:
                        sets.append(all_symbols)  # Every complete Latin row or column contains all m.
                    else:
                        table = self.tables[operation]
                        meter.visit('propagate_latin_pairs', 6 * len(a) * len(b))
                        sets.append({table[m*x+y] for x in a for y in b})
                meter.visit('meet_latin_output', 3*m)
                if not target.isdisjoint(sets[-1]):
                    return False
        return True


def certified_pair(values, m, stride_i, stride_j, meter):
    """Propose the baseline plane and certify substitution into its first position."""
    meter.visit('try_latin_pair')
    with indexed.workspace(meter):
        meter.reserve(2*m*m + 8*m + 8)
        meter.visit('read_latin_binary_plane', 10*m*m)
        table = tuple(values[x*stride_i + y*stride_j] for x in range(m) for y in range(m))
        if any(len(set(table[x*m:(x+1)*m])) != m or len(set(table[x::m])) != m for x in range(m)):
            return None
        if len(values) > m*m:
            for row, expected in enumerate(values):
                x = (row // stride_i) % m
                y = (row // stride_j) % m
                z = table[x*m + y]
                meter.visit('check_latin_substitution', 12)
                if values[row + (z-x)*stride_i - y*stride_j] != expected:
                    return None
        return table


def recover(scopes, arity, meter):
    """Contract any certified pair. Its residual is a restriction of the original function."""
    with indexed.workspace(meter):
        frame = shared.transversal_lines(scopes, arity, meter)
        if frame is None:
            return None
        shores, output, _, origin, lines = frame
        symbols = [origin] + [v for v in shores[-1] if v != origin]
        m = len(symbols)
        k = arity - 1
        meter.reserve(3*len(output) + 16*m*arity + 12*k*k + 32)
        meter.visit('normalize_latin_function', (8 + 5*k)*len(output) + (5+m.bit_length())*arity*m)
        ranks = {v: i for i, v in enumerate(symbols)}
        values_by_name = {v: ranks[y] for line in lines for v, y in line.items()}
        values = [0]*len(output)
        for row, y in output.items():
            pos = 0
            for v in row:
                pos = m*pos + values_by_name[v]
            values[pos] = ranks[y]
        names = tuple(v for shore in shores[:-1] for v in sorted(shore, key=values_by_name.__getitem__)) + tuple(symbols)
        nodes = list(range(k))
        heights = [0]*k
        gates = []
        operations = {}
        while len(nodes) > 1:
            n = len(nodes)
            strides = [m**j for j in reversed(range(n))]
            # On ambiguous cuts, prefer shallow children; keep just one exact tree.
            meter.visit('order_latin_pairs', (6 + 2*n.bit_length())*n*n)
            pairs = sorted(combinations(range(n), 2), key=lambda p: max(heights[p[0]], heights[p[1]]))
            for i, j in pairs:
                table = certified_pair(values, m, strides[i], strides[j], meter)
                if table is not None:
                    break
            else:
                return None
            left, right = nodes[i], nodes[j]
            meter.visit('intern_latin_gate', 9*m*m + 10)
            meter.reserve(2*m*m + 12)
            opposite = tuple(table[y*m+x] for x in range(m) for y in range(m))
            if opposite < table:
                table, left, right = opposite, right, left
            operation = operations.setdefault(table, len(operations))
            nodes[i] = k + len(gates)
            gates.append((left, right, operation))
            heights[i] = 1 + max(heights[i], heights[j])
            del nodes[j], heights[j]
            if len(nodes) > 1:
                stride = strides[j]
                meter.visit('restrict_latin_function', 3*(len(values)//m))
                values = [v for start in range(0, len(values), m*stride)
                          for v in values[start:start+stride]]
        return names, LatinTree(m, tuple(operations), tuple(gates))
