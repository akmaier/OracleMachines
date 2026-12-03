"""Reproduce the daily watch on four-symbol tables with a designated output."""
from itertools import product
import json
from random import Random


def bits_from_partition(high):
    """Choose a low bit inside each two-symbol block, in observed order."""
    return tuple((h, high[:i].count(h)) for i, h in enumerate(high))


def quotient_tables(table, k):
    """Recover every candidate pair partition from its output and axis lines."""
    zero = (0,) * k
    for partner in set(range(4)) - {table[zero]}:
        first = {table[zero], partner}
        output = bits_from_partition(tuple(int(v not in first) for v in range(4)))
        inputs = []
        for i in range(k):
            high = tuple(output[table[zero[:i] + (v,) + zero[i+1:]]][0] for v in range(4))
            if high.count(0) != 2:
                break
            inputs.append(bits_from_partition(high))
        if len(inputs) != k:
            continue
        residual = {}
        for row, value in table.items():
            mask, low = encode_row(inputs, row)
            high_out, low_out = output[value]
            if high_out != mask.bit_count() % 2:
                break
            bit = low ^ low_out
            if residual.setdefault(mask, bit) != bit:
                break
        else:
            yield inputs, output, residual


def encode_row(inputs, row):
    mask = low = 0
    for i, (binding, symbol) in enumerate(zip(inputs, row)):
        upper, lower = binding[symbol]
        mask |= upper << i
        low ^= lower
    return mask, low


def layer(k, x):
    return int(x.bit_count() == k // 2)


def middle_description(residual, k):
    # Complementary centers have the same middle sphere for even k.
    for center in range(1 << (k-1)):
        def difference(x):
            return residual[x] ^ layer(k, x ^ center)

        offset = difference(0)
        linear = sum((difference(1 << i) ^ offset) << i for i in range(k))
        if all(difference(x) == (offset ^ ((linear & x).bit_count() % 2))
               for x in residual):
            return center, linear, offset
    return None


def make_table(k, switches, seed):
    rng = Random(seed)
    labels = [rng.sample(range(4), 4) for _ in range(k+1)]
    order = rng.sample(range(k), k)
    rows = []
    for row in product(range(4), repeat=k):
        upper = tuple(v // 2 for v in row)
        index = sum(bit << i for i, bit in enumerate(upper))
        high, low = sum(upper) % 2, sum(v % 2 for v in row) % 2
        low ^= int(sum(upper) == k//2) ^ int(index in switches)
        rows.append((tuple(labels[i][row[i]] for i in order), labels[-1][2*high + low]))
    rng.shuffle(rows)
    return dict(rows)


def audit(k, switches, seed):
    table = make_table(k, switches, seed)
    partitions = matches = 0
    for inputs, output, residual in quotient_tables(table, k):
        partitions += 1
        found = middle_description(residual, k)
        if found is None:
            continue
        center, linear, offset = found
        # Regenerate all outputs from the small descriptor, without the residual table.
        for row, y in table.items():
            x, low = encode_row(inputs, row)
            predicted_low = low ^ layer(k, x ^ center) ^ ((linear & x).bit_count() % 2) ^ offset
            assert output[y] == (x.bit_count() % 2, predicted_low)
        matches += 1
    return partitions, matches


def exhaustive_four_bit_check():
    # Independent reference: explicitly generate every translated layer and affine offset.
    orbit = set()
    for center, slopes, constant in product(range(16), range(16), range(2)):
        outputs = []
        for x in range(16):
            bits = [(x >> i) & 1 for i in range(4)]
            distance = sum(bit != ((center >> i) & 1) for i, bit in enumerate(bits))
            linear = sum(bit for i, bit in enumerate(bits) if (slopes >> i) & 1)
            outputs.append(((distance == 2) + linear + constant) % 2)
        orbit.add(sum(bit << x for x, bit in enumerate(outputs)))
    for truth in range(1 << 16):
        residual = {x: (truth >> x) & 1 for x in range(16)}
        assert (middle_description(residual, 4) is not None) == (truth in orbit)
    return len(orbit)


def main():
    cases = []
    for k, trials in ((4, 24), (6, 12), (8, 3)):
        for name, switches in (('middle', ()), ('one flip', (0,)), ('two flips', (0, 1))):
            scores = [audit(k, switches, 20261203 + i) for i in range(trials)]
            partitions = sum(score[0] > 0 for score in scores)
            accepted = sum(score[1] > 0 for score in scores)
            assert partitions == trials
            assert accepted == (trials if name == 'middle' else 0)
            cases.append(dict(inputs=k, kind=name, trials=trials, rows_each=4**k,
                              with_partition=partitions, compact_matches=accepted))
    print(json.dumps(dict(shuffled_tables=cases, four_bit_residuals=65536,
                          four_bit_middle_residuals=exhaustive_four_bit_check()), indent=2))


if __name__ == '__main__':
    main()
