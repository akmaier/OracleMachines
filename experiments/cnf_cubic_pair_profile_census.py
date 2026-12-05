"""Exhaust full marked-profile fibers at a fixed depth-one circumference."""
from collections import defaultdict
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path
from time import perf_counter

from .cnf_cubic_cross_components import Work
from .cnf_cubic_marked_decoder import SeedProbe
from .cnf_cubic_pair_mark_decoder import append_pair, pair_letters, reverse_complement
from .cnf_cubic_tile_algebra import trace_polynomial


def profile_census(n):
    """Sort a necessary physical fingerprint, then certify every tie in characteristic zero."""
    import numpy as np

    start = perf_counter()
    length = n-1
    half, odd = divmod(length, 2)
    count = 1 << half
    words = list(product((0, 1), repeat=half))
    matrices = [(1, 0, 0, 1)]
    for _ in range(half):
        matrices = [append_pair(m, bit) for m in matrices for bit in (0, 1)]
    columns = np.array(matrices, dtype=np.uint64).T.copy()
    # The right half is the reverse complement of catalog word j, so its
    # matrix is the transpose. Visit i < j, plus the canonical middle at i=j.
    # Any actual collision agrees on m_plus + mix*m_minus, including modulo 2**64.
    mix = 0x9E3779B185EBCA87
    modulus = 1 << 64
    h, k, l = 4+4*mix, 6+2*mix, 10+2*mix
    def rows():
        for i, prefix in enumerate(matrices):
            for middle in ((0, 1) if odd else (None,)):
                a, b, c, e = prefix if middle is None else append_pair(prefix, middle)
                first = i+int(middle == 1)
                weights = (h*a+k*c, h*b+k*e, k*a+l*c, k*b+l*e)
                values = np.uint64(weights[0] % modulus)*columns[0, first:]
                for column, weight in zip(columns[1:], weights[1:]):
                    values += np.uint64(weight % modulus)*column[first:]
                yield i, middle, first, values

    orbits = (2**length+(0 if odd else count))//2
    # Limit the in-memory sort to about 32 million uint64s by splitting on high bits.
    # Row counts are measured per bucket so uneven distributions remain exact.
    bucket_bits = max(0, length-26)
    buckets = 1 << bucket_bits
    key_shift = 64-bucket_bits
    sizes = [orbits]
    if bucket_bits:
        sizes = np.zeros(buckets, dtype=np.int64)
        for _, _, _, values in rows():
            sizes += np.bincount((values >> key_shift).astype(np.intp), minlength=buckets)
        sizes = list(map(int, sizes))
    assert sum(sizes) == orbits
    tied = set()
    for bucket, size in enumerate(sizes):
        hashes = np.empty(size, dtype=np.uint64)
        offset = 0
        for _, _, _, values in rows():
            if bucket_bits:
                values = values[(values >> key_shift) == bucket]
            hashes[offset:offset+len(values)] = values
            offset += len(values)
        assert offset == size
        hashes.sort()
        tied.update(map(int, hashes[1:][hashes[1:] == hashes[:-1]]))
        del hashes

    candidates = defaultdict(list)
    if tied:
        keys = np.array(sorted(tied), dtype=np.uint64)
        for i, middle, first, values in rows():
            # Use binary search in the short list of colliding keys.
            at = np.searchsorted(keys, values)
            for j in np.flatnonzero(keys[np.minimum(at, len(keys)-1)] == values):
                word = words[i]+(() if middle is None else (middle,))+reverse_complement(words[first+j])
                candidates[int(values[j])].append(word)
    assert len(candidates) == len(tied)
    classes = []
    meter = Work(None)
    for group in candidates.values():
        by_formal = defaultdict(list)
        for word in group:
            terms, _ = trace_polynomial(pair_letters(word), meter)
            by_formal[tuple(sorted(terms.items()))].append(''.join(map(str, word)))
        # A second admissible signed-slice evaluation must separate distinct
        # formal classes within the bucket before they count as different profiles.
        values = {SeedProbe(3, 1, 7).formal(dict(terms), 2*n, (1 << 61)-1, meter)
                  for terms in by_formal}
        assert len(values) == len(by_formal)
        classes.extend(sorted(items) for items in by_formal.values() if len(items) > 1)
    return dict(n=n, words=2**length, orbits=orbits,
                full_profiles=orbits-sum(len(row)-1 for row in classes),
                max_orbits=max((len(row) for row in classes), default=1),
                collision_classes=sorted(classes), hash_ties=len(tied),
                formal_candidates=sum(map(len, candidates.values())), formal_check_steps=meter.steps,
                largest_sort_bytes=max(sizes)*8, seconds=perf_counter()-start)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('sizes', nargs='+', type=int)
    args = parser.parse_args()
    if any(n < 2 for n in args.sizes):
        parser.error('circumferences must be at least two')
    result = []
    for n in args.sizes:
        row = profile_census(n)
        result.append(row)
        print(n, row['full_profiles'], row['max_orbits'], flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
