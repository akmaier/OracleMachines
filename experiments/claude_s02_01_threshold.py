"""S02-01: the strict threshold of the January 2 08:00 review, Section 2, below the threshold.

The theorem needs m > B + p, far beyond exact reach (B >= 6 already for p = 1). This module asks whether its
conclusion already holds at m = 2 for p = 2, where exact strict decisions over all binary trees are feasible:

  * guard x = 1, private a = 2, b = 3, fresh 4, 5, all model units positive (renaming loses nothing);
  * cores: one or two satisfied nonunits of width two or three on {1, 2, 3} such that the private graph on {2, 3}
    is connected and some row has x as its only true literal (the theorem's hypotheses);
  * exteriors: one or two binaries (x v +-4), (x v +-5) and one row (x v +-4 v +-5), canonical under 4 <-> 5;
  * exact strict score from N29-10 `one_table_strict`;
  * the theorem's prediction: one iff the exterior nonunits are one all-false chain and the whole completed record
    set satisfies the four conditions of Section 1 (single true literal, common head of false occurrences, acyclic
    arrows, laminar false-occurrence sets), decided here directly from the rows.

Writes experiments/results/s02-01-threshold/threshold.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/s02-01-threshold'
POS = (1, 2, 3)
BIN = [(1, 4), (1, -4), (1, 5), (1, -5)]
TRI = [(1, 4 * s, 5 * t) for s in (1, -1) for t in (1, -1)]


def srt(r):
    return tuple(sorted(r, key=abs))


def satisfied_rows():
    rows = []
    for k in (2, 3):
        for sub in itertools.combinations(POS, k):
            for sg in itertools.product((1, -1), repeat=k):
                if 1 in sg:
                    rows.append(tuple(v * s for v, s in zip(sub, sg)))
    return rows


def hypotheses(core):
    connected = any(2 in {abs(l) for l in r} and 3 in {abs(l) for l in r} for r in core)
    forcing = any(1 in r and all(l < 0 for l in r if l != 1) for r in core)
    return connected and forcing


def clausal(rows):
    """Section 1 criterion on the nonunits of a completed, positively oriented record set."""
    rows = [r for r in rows if len(r) > 1]
    if any(sum(l > 0 for l in r) != 1 for r in rows):
        return False
    head = {r: next(l for l in r if l > 0) for r in rows}
    S = {}
    for r in rows:
        for l in r:
            if l < 0:
                S.setdefault(-l, set()).add(r)
    h = {}
    for y, rs in S.items():
        hs = {head[r] for r in rs}
        if len(hs) != 1:
            return False
        h[y] = hs.pop()
    for y in h:
        seen, q = set(), y
        while q in h:
            if q in seen:
                return False
            seen.add(q)
            q = h[q]
    for y, z in itertools.combinations(S, 2):
        if S[y] & S[z] and not (S[y] <= S[z] or S[z] <= S[y]):
            return False
    return True


def negative_chain(ext):
    """Exactly one row per width, nested, every fresh literal false."""
    widths = sorted(len(r) for r in ext)
    if widths != list(range(2, len(ext) + 2)):
        return False
    if any(l > 0 for r in ext for l in r if l != 1):
        return False
    sup = [set(r) for r in sorted(ext, key=len)]
    return all(a < b for a, b in zip(sup, sup[1:]))


def swap(r):
    return srt(l if abs(l) < 4 else (9 - abs(l)) * (1 if l > 0 else -1) for l in r)


def exteriors():
    seen, out = set(), []
    for kb in (1, 2):
        for bs in itertools.combinations(BIN, kb):
            for t in TRI:
                rows = sorted(bs + (srt(t),))
                key = min(tuple(rows), tuple(sorted(swap(r) for r in rows)))
                if key not in seen:
                    seen.add(key)
                    out.append(list(key))
    return out


def main():
    cores = [list(s) for k in (1, 2) for s in itertools.combinations(satisfied_rows(), k) if hypotheses(s)]
    exts = exteriors()
    table, ok = [], True
    for core in cores:
        for ext in exts:
            R = sorted(set([(v,) for v in range(1, 6)] + core + ext))
            st = bool(one_table_strict(R))
            pred = negative_chain(ext) and clausal(R)
            e = dict(core=[list(r) for r in core], exterior=[list(r) for r in ext], strict=1 if st else 2,
                     predicted=1 if pred else 2, core_clausal=clausal(core))
            table.append(e)
            print(e, flush=True)
    dis = [e for e in table if e['strict'] != e['predicted']]
    ok = not [e for e in dis if e['predicted'] == 1]
    data = dict(cores=len(cores), exteriors=len(exts), decisions=len(table),
                strict_one=sum(e['strict'] == 1 for e in table),
                predicted_one=sum(e['predicted'] == 1 for e in table),
                clausal_cores=sum(clausal(c) for c in cores),
                strict_one_unpredicted=[e for e in dis if e['strict'] == 1],
                predicted_one_but_two=[e for e in dis if e['predicted'] == 1],
                sufficiency_holds=ok, table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'threshold.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: (v if not isinstance(v, list) else len(v)) for k, v in data.items() if k != 'table'}, flush=True)
    print('sufficiency holds' if ok else 'a predicted one scores two', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
