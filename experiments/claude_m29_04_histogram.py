"""M29-04: fragments with a common width histogram, variable count, spectrum and projection, at binary singleton caps.

Census of L28-05 (fragments on {x1, x2}, contexts on {x1, x3}, at most three clauses of width at most two, identity
wiring, b at (L, D) = (1, 2)). Group the 68 fragments by (width histogram, variable count, spectrum, projection onto
x1); within each group, compare behaviour (glued spectra over all 68 contexts). For every split group: one pair from
different behaviour classes, a separating context with both glued spectra, the model counts, and whether the pair is
related by a signed renaming fixing x1 up to sign (it never is: the separations are not interface flips).

Writes experiments/results/m29-04-histogram/histogram.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_l28_05_glue import spectrum, projection, fragments, models

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/m29-04-histogram'


def key(F):
    return tuple(sorted(tuple(sorted(c, key=abs)) for c in F))


def images(F):
    """All signed renamings of {x1, x2} that fix the variable x1 (signs of x1 and x2 free)."""
    out = set()
    for s1, s2 in itertools.product((1, -1), repeat=2):
        g = {1: s1, -1: -s1, 2: 2 * s2, -2: -2 * s2}
        out.add(key([tuple(g[l] for l in c) for c in F]))
    return out


def main():
    A, C = fragments(2), fragments(3)
    groups = {}
    for F in A:
        h = tuple(sorted(len(c) for c in F))
        nv = len({abs(l) for c in F for l in c})
        groups.setdefault((h, nv, spectrum(F), projection(F)), []).append(F)
    rows = []
    for k, v in sorted(groups.items()):
        beh = {}
        for F in v:
            beh.setdefault(tuple(spectrum(F + G) for G in C), []).append(F)
        if len(beh) < 2:
            continue
        (b1, f1), (b2, f2) = list(beh.items())[:2]
        F, G = f1[0], f2[0]
        j = next(i for i in range(len(C)) if b1[i] != b2[i])
        rows.append(dict(histogram=k[0], variables=k[1], spectrum=k[2], projection=k[3], group=len(v),
                         behaviours=len(beh), pair=[F, G], context=C[j], glued=[b1[j], b2[j]],
                         models=[len(list(models(F))), len(list(models(G)))],
                         related_by_interface_renaming=key(G) in images(F)))
    out = dict(fragments=len(A), contexts=len(C), groups=len(groups), split_groups=len(rows), splits=rows)
    print(json.dumps(out), flush=True)
    ok = len(rows) > 0 and any(r['models'][0] == r['models'][1] and not r['related_by_interface_renaming']
                               for r in rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'histogram.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
