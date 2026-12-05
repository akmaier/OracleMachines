"""Replay the two primary examples. Pass the pinned L_pcx_711.lean file as argv[1]."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import re
import sys


def history_states():
    pairs = false_merges = missed_matches = 0
    states = histories = 0
    for depth in range(13):
        reached = []
        for word in product((0, 1), repeat=depth):
            reflection = 0
            for bit in word:
                reflection = bit - reflection
            reached.append((sum(word), reflection))
        sizes = [len({pair[i] for pair in reached}) for i in (0, 1)]
        assert sizes == [depth + 1, depth + 1]
        states += sizes[0]
        histories += len(reached)
        if depth <= 6:
            for (a, b), (c, d) in combinations(reached, 2):
                pairs += 1
                false_merges += a == c and b != d
                missed_matches += a != c and b == d
    assert (histories, states, pairs, false_merges, missed_matches) == (8191, 91, 2667, 350, 350)
    print("history expansions, states, compared pairs, false merges, missed merges:",
          histories, states, pairs, false_merges, missed_matches)


def terms(expression):
    """Parse the inner literal sets of the pinned, explicit Lean certificate."""
    result = []
    for group in re.findall(r"\{([^{}]*)\}", expression):
        literals = []
        for row, col, sign in re.findall(r"\(\((\d+), (\d+)\), (true|false)\)", group):
            assert 0 <= int(row) < 4 and 0 <= int(col) < 3
            var = 1 + 3 * int(row) + int(col)
            literals.append(var if sign == "true" else -var)
        assert literals
        result.append(frozenset(literals))
    return result


def check_certificate(path):
    source = path.read_bytes()
    assert sha256(source).hexdigest() == "4a3b0e0f003f295916784a65d78fc17c21d13f068aa6902ac98e8852dee806c6"
    text = source.decode().split("def cert :", 1)[1].split("\n]", 1)[0]
    source_lines = [line.strip() for line in text.splitlines() if line.startswith("  (")]
    axioms = {frozenset(range(3*i+1, 3*i+4)) for i in range(4)}
    axioms.update(frozenset((-3*i-j, -3*k-j)) for i, k in combinations(range(4), 2)
                  for j in range(1, 4))
    checked = []
    operations = Counter()
    for line in reversed(source_lines):
        target, operation = line.split(", .", 1)
        result = frozenset(terms(target))
        assert all(1 <= len(term) <= 2 for term in result)
        rule = operation.split()[0]
        operands = terms(operation)
        if rule == "ax":
            clause, = operands
            assert clause in axioms
            expected = {frozenset([literal]) for literal in clause}
        else:
            _, i, j, _ = operation.split(maxsplit=3)
            left, right = checked[-1-int(i)], checked[-1-int(j)]
            a = operands[0]
            assert a in left
            if rule == "ai":
                _, b = operands
                assert b in right
                expected = (left - {a}) | (right - {b}) | {a | b}
            else:
                assert rule == "cut" and len(operands) == 1
                opposite = {frozenset([-literal]) for literal in a}
                assert opposite <= right
                expected = (left - {a}) | (right - opposite)
        assert result == expected
        checked.append(result)
        operations[rule] += 1
    assert checked[-1] == frozenset() and len(checked) == 53
    print("Res(2) certificate lines:", len(checked), dict(sorted(operations.items())))


if __name__ == "__main__":
    history_states()
    check_certificate(Path(sys.argv[1]))
