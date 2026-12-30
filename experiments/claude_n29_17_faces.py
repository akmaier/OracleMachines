"""N29-17: checks for the audit of section 5 of the December 29 afternoon proof (recovering faces from two ranks).

Abstract model of the proved columns: marks have zero-based lexicographic ranks 0..k-1 (k = 2^r); the isolated-unit
column at count q returns, for a set S of marks, the set {1 if rank < c(q) else 2 : rank in S}, where the cut c(q) is
nondecreasing in q (adding isolated units preserves one) and the interior columns q_1..q_(k-1) have cuts 1..k-1.

  * endpoints and polarity (r = 1..6): on every face, #columns answering {2} = least rank, #columns containing 2 =
    greatest rank, and (least, greatest) determines the face; this holds for both sign conventions of the ranks;
  * fixed lists: a mark's answers over any p columns form one of p+1 monotone patterns, so k-1 columns are needed;
  * adaptive: least worst-case number of adaptively chosen interior columns identifying the mark (r = 1..4) and the
    face (r = 1..3);
  * beyond faces: over all nonempty sets of marks, the answer at every cut depends only on (least, greatest) rank;
    the first collision (fewest marks, then smallest r) and whether it involves a face; collisions per r.

Writes experiments/results/n29-17-faces/faces.json.
"""
import itertools
import json
import sys
from functools import lru_cache
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-17-faces'


def faces(r, flip=False):
    out = []
    for f in itertools.product('*01', repeat=r):
        ranks = []
        for v in range(1 << r):
            bits = format(v, f'0{r}b')
            if flip:
                bits = ''.join('1' if b == '0' else '0' for b in bits)
            if all(c in ('*', b) for c, b in zip(f, bits)):
                ranks.append(v)
        out.append((''.join(f), tuple(ranks)))
    return out


def answer(S, cut):
    return frozenset(1 if s < cut else 2 for s in S)


def endpoints(r):
    k = 1 << r
    ok = True
    for flip in (False, True):
        seen = {}
        for name, S in faces(r, flip):
            cols = [answer(S, c) for c in range(1, k)]
            ok &= sum(c == frozenset({2}) for c in cols) == min(S)
            ok &= sum(2 in c for c in cols) == max(S)
            key = (min(S), max(S))
            ok &= key not in seen
            seen[key] = name
    return ok


def fixed_patterns(k):
    return all(len({tuple(int(s < c) for c in cuts) for s in range(k)}) <= len(cuts) + 1
               for p in range(1, k) for cuts in itertools.combinations(range(1, k), p))


def adaptive_depth(objects, k):
    objs = tuple(objects)

    @lru_cache(maxsize=None)
    def depth(cand):
        if len(cand) <= 1:
            return 0
        best = None
        for c in range(1, k):
            parts = {}
            for S in cand:
                parts.setdefault(answer(S, c), []).append(S)
            if len(parts) == 1:
                continue
            d = 1 + max(depth(tuple(p)) for p in parts.values())
            best = d if best is None or d < best else best
        return best if best is not None else 10 ** 9
    return depth(objs)


def beyond_faces(r):
    k = 1 << r
    face_sets = {frozenset(S) for _, S in faces(r)}
    groups = {}
    for size in range(1, k + 1):
        for S in itertools.combinations(range(k), size):
            groups.setdefault((S[0], S[-1]), []).append(S)
    ok = all(len({answer(S, c) for S in g}) == 1 for g in groups.values() for c in range(0, k + 1))
    first = None
    for g in groups.values():
        if len(g) > 1:
            a, b = sorted(g, key=len)[:2]
            cand = (len(a) + len(b), a, b)
            first = cand if first is None or cand < first else first
    colliding = sum(len(g) - 1 for g in groups.values())
    return dict(r=r, sets=2 ** k - 1, classes=len(groups), extra_sets=colliding, ok=ok,
                first=None if first is None else dict(sets=[list(first[1]), list(first[2])],
                                                      faces=[frozenset(first[1]) in face_sets,
                                                             frozenset(first[2]) in face_sets]))


def main():
    ends = {r: endpoints(r) for r in range(1, 7)}
    fixed = {k: fixed_patterns(k) for k in (2, 4, 8)}
    ad_marks = {r: adaptive_depth([(v,) for v in range(1 << r)], 1 << r) for r in range(1, 5)}
    ad_faces = {r: adaptive_depth([S for _, S in faces(r)], 1 << r) for r in range(1, 4)}
    beyond = [beyond_faces(r) for r in (1, 2, 3)]
    ok = all(ends.values()) and all(fixed.values()) and all(b['ok'] for b in beyond)
    ok &= ad_marks == {r: r for r in range(1, 5)}
    data = dict(endpoints={str(k): v for k, v in ends.items()}, fixed_patterns={str(k): v for k, v in fixed.items()},
                adaptive_marks={str(k): v for k, v in ad_marks.items()},
                adaptive_faces={str(k): v for k, v in ad_faces.items()}, beyond_faces=beyond)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'faces.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
