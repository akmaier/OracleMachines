"""L28-09: the SAT mixed spectrum at the (3, 3) boundary.

Census: every satisfiable original on at most three variables with at most seven clauses (up to signed renaming of
the three variables), every model, at (L, D) = (3, 3): b(M(F, a)) by K28-03's dpc over every tree and exposure.
Reports how many originals have spectrum {1}, {2} or {1, 2}.

Writes experiments/results/l28-09-sat/sat.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import options
from experiments.claude_k28_03_caps import dpc

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-09-sat'
L, D = 3, 3


def b(R):
    o = options(R)
    return next(c for c in (1, 2, 3) if dpc(R, c, o, L, D))


def main():
    n = 3
    V = range(1, n + 1)
    OM = [tuple(s * v for s, v in zip(sg, c)) for k in range(1, n + 1) for c in itertools.combinations(V, k)
          for sg in itertools.product((1, -1), repeat=k)]
    G = [{s * v: s * sg[i] * p[i] for i, v in enumerate(V) for s in (1, -1)}
         for p in itertools.permutations(V) for sg in itertools.product((1, -1), repeat=n)]
    key = lambda S: min(tuple(sorted(tuple(sorted((g[l] for l in c), key=abs)) for c in S)) for g in G)
    seen, by_k = set(), {}
    for k in range(1, 8):
        counts = {}
        for F in itertools.combinations(OM, k):
            if {abs(l) for c in F for l in c} != set(V):
                continue
            models = [p for p in itertools.product((1, -1), repeat=n)
                      if all(any(p[abs(l) - 1] * l > 0 for l in c) for c in F)]
            if not models:
                continue
            kk = key(F)
            if kk in seen:
                continue
            seen.add(kk)
            spec = sorted({b(sorted(set(F) | {(s * (i + 1),) for i, s in enumerate(p)})) for p in models})
            counts[str(spec)] = counts.get(str(spec), 0) + 1
        by_k[k] = counts
        print(k, counts, flush=True)
    out = dict(caps=[L, D], variables=n, by_clauses=by_k)
    ok = all('[1, 2]' not in c for c in by_k.values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'sat.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
