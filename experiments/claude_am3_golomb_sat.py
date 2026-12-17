"""AM3: SAT recovery for AL4's Golomb miss (m = 9, L = 44) -- a branch-and-bound ruler search with distinct-difference
pruning, the ruler written as a full model of AL4's encoding (marks x_p; counter registers s(p, j) = at least j marks
among 0..p; z(p, d) = x_p and x_(p+d), in golomb()'s allocation order), checked on every canonical clause and, mapped
through AC17.blind's signed permutation (seed 'al4:blind:' + canonical hash), on AL4's blinded source (sha256 =
manifest).
Search: marks in increasing order; a candidate a is skipped if a difference a - b (b an earlier mark) or L - a is already
used (L is the last mark); the first complete ruler is returned.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am3_golomb_sat
Written by Opus (Claude Opus 5.5) for todo.md task AM3.
"""
import hashlib
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/am3-golomb-sat')


def search(m, L):
    marks, used, nodes = [0], set(), [0]

    def rec():
        nodes[0] += 1
        k = len(marks)
        if k == m - 1:
            ds = [L - a for a in marks]
            if any(d in used for d in ds) or len(set(ds)) != len(ds):
                return False
            marks.append(L)
            return True
        for a in range(marks[-1] + 1, L - (m - k - 1) + 1):
            ds = [a - b for b in marks]
            if any(d in used for d in ds) or (L - a) in used or (L - a) in ds:
                continue
            marks.append(a)
            used.update(ds)
            if rec():
                return True
            marks.pop()
            used.difference_update(ds)
        return False
    return (list(marks) if rec() else None), nodes[0]


def model(m, L, ruler):
    """canonical variable -> bool, in experiments.claude_al4_golomb.golomb's allocation order."""
    val = {p + 1: p in ruler for p in range(L + 1)}
    top = L + 1
    cnt = 0
    for p in range(L + 1):
        cnt += p in ruler
        for j in range(1, m + 2):
            top += 1
            val[top] = cnt >= j
    for d in range(1, L + 1):
        for p in range(0, L - d + 1):
            top += 1
            val[top] = p in ruler and (p + d) in ruler
    return val


def main():
    import random
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_al4_golomb as AL4
    OUT.mkdir(parents=True, exist_ok=True)
    m, L = 9, 44
    t0 = time.process_time()
    ruler, nodes = search(m, L)
    t1 = time.process_time()
    cnf = AL4.golomb(m, L)
    val = model(m, L, set(ruler))
    canon_ok = all(any(val[abs(l)] == (l > 0) for l in c) for c in cnf)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    seed = f'al4:blind:{ch}'
    blinded = AC17.blind(cnf, seed)
    rng = random.Random(seed)
    nv = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, nv + 1)}
    bval = {perm[v - 1]: (val[v] if sg[v] == 1 else not val[v]) for v in range(1, nv + 1)}
    blind_ok = all(any(bval[abs(l)] == (l > 0) for l in c) for c in blinded)
    t2 = time.process_time()
    man = json.loads(Path('experiments/results/al4-golomb/manifest.json').read_text())
    e = next(x for x in man if x['canonical_sha256'] == ch)
    diffs = sorted(b - a for a in ruler for b in ruler if b > a)
    r = dict(marks=m, length=L, ruler=ruler, distinct_differences=len(diffs) == len(set(diffs)), search_nodes=nodes,
             search_cpu=round(t1 - t0, 3), model_canonical_ok=canon_ok, source=e['name'],
             manifest_match=hashlib.sha256(AC17.dimacs(blinded)).hexdigest() == e['sha256'], model_blinded_ok=blind_ok,
             total_cpu=round(t2 - t0, 3), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(r, indent=1))
    print(json.dumps(r, indent=1))


if __name__ == '__main__':
    main()
