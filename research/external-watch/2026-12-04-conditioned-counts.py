"""Exhaustively check the independent-set reduction for every graph on 2–5 vertices."""

from functools import lru_cache
from itertools import combinations
import json


def graph_blocks(vertices, edges):
    seen = set()
    width = vertices + len(edges)
    blocks = []
    for index, edge in enumerate(edges):
        factors = []
        for vertex in edge:
            mask = 1 << vertex
            if vertex in seen:
                mask |= 1 << width
                width += 1
            seen.add(vertex)
            factors.append(mask)
        blocks.append((*factors, 1 << (vertices + index)))
    return blocks, width, vertices - len(seen)


def rank(rows):
    pivots = {}
    for row in rows:
        while row:
            i = row.bit_length() - 1
            if i not in pivots:
                pivots[i] = row
                break
            row ^= pivots[i]
    return len(pivots)


@lru_cache(maxsize=None)
def truth_columns(width):
    # Bit j of column i is the value of input i in assignment j.
    row_count = 1 << width
    columns = []
    for i in range(width):
        run = 1 << i
        pattern = ((1 << run) - 1) << run
        length = 2 * run
        while length < row_count:
            pattern |= pattern << length
            length *= 2
        columns.append(pattern)
    return columns


def exact_count(blocks, free):
    columns = truth_columns(free)
    all_rows = (1 << (1 << free)) - 1
    outputs = 0
    for factors in blocks:
        product = all_rows
        for mask in factors:
            values = 0
            for i, column in enumerate(columns):
                if mask & (1 << i):
                    values ^= column
            product &= values
        outputs ^= product
    return outputs.bit_count()


def main():
    census = {}
    for vertices in range(2, 6):
        possible_edges = list(combinations(range(vertices), 2))
        conditioned = 0
        unrestricted = 0
        for edge_count in range(len(possible_edges) + 1):
            for edges in combinations(possible_edges, edge_count):
                blocks, width, isolates = graph_blocks(vertices, edges)
                assert width == 3 * edge_count + isolates
                assert rank(f for block in blocks for f in block) == 3 * edge_count
                edge_masks = [(1 << u) | (1 << v) for u, v in edges]
                independent = sum(
                    all(assignment & edge != edge for edge in edge_masks)
                    for assignment in range(1 << vertices)
                )
                # All difference bits follow the vertex and selector bits.
                count = exact_count(blocks, vertices + edge_count)
                if edge_count:
                    assert count == ((1 << vertices) - independent) * (1 << (edge_count - 1))
                else:
                    assert count == 0 and independent == 1 << vertices
                conditioned += 1
                if width <= 12:
                    generic = (8**edge_count - 6**edge_count) * (1 << isolates) // 2
                    assert exact_count(blocks, width) == generic
                    unrestricted += 1
        census[vertices] = {"conditioned": conditioned, "unrestricted": unrestricted}
    print(json.dumps(census, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
