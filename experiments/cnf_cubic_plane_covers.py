"""Exact-cover choices from binary incidence constraints and their counting costs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CoverChoices:
    status: str
    alternatives: tuple
    discarded: int

    @property
    def cover_count(self):
        if self.status == "unresolved":
            return None
        if self.status != "resolved":
            return 0
        return 1 << sum(len(component) == 2 for component in self.alternatives)


def _colors(cells, fixed):
    """Two participating supports must have opposite labels. Vertex fixed denotes false."""
    neighbors = {}
    for cell in cells:
        if len(cell) == 1:
            a, b = cell[0], fixed
        elif len(cell) == 2:
            a, b = cell
        else:
            continue
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)
    colors = {}
    for root in (fixed, *neighbors):
        if root in colors:
            continue
        colors[root] = (root, 0)
        stack = [root]
        while stack:
            i = stack.pop()
            opposite = (root, 1 - colors[i][1])
            for other in neighbors.get(i, ()):
                if other not in colors:
                    colors[other] = opposite
                    stack.append(other)
                elif colors[other] != opposite:
                    return None
    return colors


def cover_choices(count, supports):
    """Recover every cover when exactly-one constraints reduce to binary choices."""
    cells = [[] for _ in range(count)]
    for i, support in enumerate(supports):
        for j in support:
            cells[j].append(i)
    fixed = len(supports)
    discarded = 0
    while True:
        if any(not cell for cell in cells):
            return CoverChoices("uncovered", (), discarded)
        colors = _colors(cells, fixed)
        if colors is None:
            return CoverChoices("inconsistent", (), discarded)
        forbidden = set()
        multiple = False
        for cell in cells:
            if len(cell) <= 2:
                continue
            multiple = True
            seen = {}
            for i in cell:
                root, side = colors.get(i, (i, 0))
                if root == fixed:
                    if side:
                        forbidden.update(j for j in cell if j != i)
                    else:
                        forbidden.add(i)
                if (root, 1 - side) in seen:
                    # The complementary pair already covers this block in either orientation.
                    pair = (i, seen[root, 1 - side])
                    forbidden.update(j for j in cell if j not in pair)
                if (root, side) in seen:
                    # Both of these supports would be selected together.
                    forbidden.update((seen[root, side], i))
                seen[root, side] = i
        if not forbidden:
            if multiple:
                return CoverChoices("unresolved", (), discarded)
            break
        discarded += len(forbidden)
        cells = [[i for i in cell if i not in forbidden] for cell in cells]

    sides = {}
    for i, (root, side) in colors.items():
        if i != fixed:
            sides.setdefault(root, [[], []])[side].append(supports[i])
    alternatives = []
    for root, (left, right) in sides.items():
        if root == fixed:
            alternatives.append((tuple(right),))
        else:
            alternatives.append((tuple(left), tuple(right)))
    return CoverChoices("resolved", tuple(alternatives), discarded)


@dataclass(frozen=True)
class PricedCover:
    groups: tuple
    states: int
    optimal_covers: int
    peak_ranks: int


def cheapest_cover(choices, group_price, joint_rank):
    """Minimize 2^crossing_rank times (1 + local work) over independent orientations."""
    if choices.status != "resolved":
        raise ValueError("pricing requires resolved cover choices")
    # At equal total rank, larger local work can never improve a completed cover.
    frontier = {0: (0, 1)}
    history = []
    peak = 1
    for alternatives in choices.alternatives:
        updated, previous = {}, {}
        for index, option in enumerate(alternatives):
            prices = [group_price(group) for group in option]
            rank = sum(r for r, _ in prices)
            work = sum(w for _, w in prices)
            for old_rank, (old_work, ways) in frontier.items():
                r, w = old_rank + rank, old_work + work
                if r not in updated or w < updated[r][0]:
                    updated[r] = (w, ways)
                    previous[r] = old_rank, index
                elif w == updated[r][0]:
                    updated[r] = (w, ways + updated[r][1])
        history.append(previous)
        frontier = updated
        peak = max(peak, len(frontier))
    costs = {r: (1 + work) << (r - joint_rank) for r, (work, _) in frontier.items()}
    rank = min(costs, key=costs.get)
    cost = costs[rank]
    ways = sum(frontier[r][1] for r in costs if costs[r] == cost)
    groups = []
    for alternatives, previous in zip(reversed(choices.alternatives), reversed(history)):
        rank, index = previous[rank]
        groups.extend(alternatives[index])
    return PricedCover(tuple(sorted(groups)), cost, ways, peak)
