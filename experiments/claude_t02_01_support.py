"""T02-01: the common-support bound of the January 2 noon review, Section 1, at equality |J| = p.

The claim needs |J| > p. This module decides the boundary case exactly:

  * p = 2, G = 2: guard x = 1, private a = 2, b = 3, fresh 4, 5, 6 (m = 3, W = 4 = 2G), all model units positive;
  * cores: two or three satisfied binaries on {1, 2, 3} with a row on {2, 3} (connected private graph) and a row
    (x v -a) or (x v -b) whose only true literal is x (the claim's hypotheses);
  * exteriors: one guarded row of each width 2, 3, 4 with all fresh literals false; at m = 3 the rows of width at
    least W + 1 - G = 3 always meet in exactly two fresh positions, so |J| = 2 = p throughout. Every core meets the
    nested chain; the clausal cores also meet the other support orbits (canonical under permutations of the fresh
    positions). Each strict decision takes one to three minutes, which limits the domain;
  * exact strict score from N29-10 `one_table_strict`;
  * the statement's prediction: one iff the completed record set satisfies the clausal criterion of the 08:00
    review, Section 1, and the exterior nonunits are one nested all-false chain.

A strict one outside the prediction shows that |J| > p cannot be relaxed to |J| >= p.

Writes experiments/results/t02-01-support/support.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_10_counts import one_table_strict
from experiments.claude_s02_01_threshold import clausal, negative_chain

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/t02-01-support'
FRESH = (4, 5, 6)


def srt(r):
    return tuple(sorted(r, key=abs))


def cores():
    rows = [tuple(v * s for v, s in zip(sub, sg)) for sub in itertools.combinations((1, 2, 3), 2)
            for sg in itertools.product((1, -1), repeat=2) if 1 in sg]
    out = []
    for k in (2, 3):
        for s in itertools.combinations(rows, k):
            if any({abs(l) for l in r} == {2, 3} for r in s) and ((1, -2) in s or (1, -3) in s):
                out.append(list(s))
    return out


def canon(rows):
    best = None
    for perm in itertools.permutations(FRESH):
        mp = dict(zip(FRESH, perm))
        key = tuple(sorted(srt(l if abs(l) == 1 else (mp[abs(l)] if l > 0 else -mp[abs(l)]) for l in r) for r in rows))
        best = key if best is None or key < best else best
    return best


def exteriors():
    """The nested all-false chain first, then the other all-false support orbits."""
    seen, out = set(), []
    for s2 in ((4,), (5,), (6,)):
        for s3 in itertools.combinations(FRESH, 2):
            rows = [(1, -s2[0]), srt((1,) + tuple(-v for v in s3)), (1, -4, -5, -6)]
            key = canon(rows)
            if key not in seen:
                seen.add(key)
                out.append([list(r) for r in key])
    out.sort(key=lambda e: not negative_chain([tuple(r) for r in e]))
    return out


def main():
    cs, exts = cores(), exteriors()
    table = []
    for core in cs:
        for ext in (exts if clausal(core) else exts[:1]):
            kind = 'chain' if negative_chain([tuple(r) for r in ext]) else 'other supports'
            R = sorted(set([(v,) for v in range(1, 7)] + core + [tuple(r) for r in ext]))
            st = bool(one_table_strict(R))
            pred = negative_chain([tuple(r) for r in ext]) and clausal(R)
            e = dict(core=[list(r) for r in core], kind=kind, exterior=ext, strict=1 if st else 2,
                     predicted=1 if pred else 2, core_clausal=clausal(core))
            table.append(e)
            print(e, flush=True)
    dis = [e for e in table if e['strict'] != e['predicted']]
    data = dict(cores=len(cs), clausal_cores=sum(clausal(c) for c in cs), exteriors=len(exts),
                decisions=len(table), strict_one=sum(e['strict'] == 1 for e in table),
                predicted_one=sum(e['predicted'] == 1 for e in table),
                strict_one_unpredicted=[e for e in dis if e['strict'] == 1],
                predicted_one_but_two=[e for e in dis if e['predicted'] == 1], table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'support.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: (v if not isinstance(v, list) else len(v)) for k, v in data.items() if k != 'table'}, flush=True)
    ok = not data['predicted_one_but_two']
    print('sufficiency holds' if ok else 'a predicted one scores two', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
