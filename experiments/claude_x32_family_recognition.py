"""X32: recognize the generator family of an encoded weak-PHP source from its clauses.

X21 chose the explicit construction by the source's alias. Here the alias
is not used. From the clauses only:
  1. pigeons  W84.pigeon_family -> m pigeon clauses; hole components
              (connected components of the other clauses) containing
              pigeon variables -> n holes
  2. (k, sat) candidates: m = k n + 1 (UNSAT) or m = k n (SAT), 1 <= k <= 6
  3. for each candidate and each generator encoding (V62: sinz, totalizer,
     subset; V72: bubble, commander, order, adder), regenerate the CNF
     (skipped above 600,000 clauses) and compare a cheap signature: clause
     count, clause-length histogram, sorted signed occurrence counts per
     variable. Equal signature = 'recognized'.
  4. 'confirmed' = the regenerated DIMACS bytes equal the source's bytes.
Inputs: X21's 36 explicitly certified sources (W6 bytes), a signed renaming
and a clause shuffle of each (seed 32032), and 200 W6 sources whose alias
is not a weak-PHP encoding (seeded sample, negatives).
Reported: recognized (unique / ambiguous / none), confirmed, false
recognitions on negatives, CPU per source.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x32_family_recognition W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X32.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x32-family-recognition')
ENCS = (('v62', 'sinz'), ('v62', 'totalizer'), ('v62', 'subset'),
        ('v72', 'bubble'), ('v72', 'commander'), ('v72', 'order'), ('v72', 'adder'))


def signature(cls):
    deg = Counter((abs(l), l > 0) for c in cls for l in c)
    vs = {abs(l) for c in cls for l in c}
    return (len(cls), tuple(sorted(Counter(len(c) for c in cls).items())),
            tuple(sorted((deg[(v, True)], deg[(v, False)]) for v in vs)))


def structure(cnf):
    import experiments.claude_w84_pigeon_orientation as W84
    fam = W84.pigeon_family(cnf)
    famset = {tuple(c) for c in fam}
    parent = {}

    def find(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    for c in cnf:
        if tuple(c) in famset:
            continue
        for l in c[1:]:
            a, b = find(abs(c[0])), find(abs(l))
            if a != b:
                parent[a] = b
    holes = {find(abs(l)) for c in fam for l in c}
    return len(fam), len(holes)


def recognize(cnf, text, cache):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_w6_cold_union as W6
    m, n = structure(cnf)
    sig = signature(cnf)
    hits, confirmed = [], []
    if m < 3 or n < 2:
        return hits, confirmed, m, n
    for k in range(1, 7):
        for sat in (False, True):
            if m != k * n + (0 if sat else 1):
                continue
            for mod, enc in ENCS:
                key = (mod, enc, k, n, sat)
                if key not in cache:
                    gen = (V62 if mod == 'v62' else V72).wphp
                    try:
                        raw = gen(k, n, sat, enc)
                    except Exception:
                        raw = None
                    if raw is None or len(raw) > 600_000:
                        cache[key] = None
                    else:
                        raw = [tuple(c) for c in raw]
                        cache[key] = (signature(raw), W6.dimacs([list(c) for c in raw]).encode())
                if cache[key] is None:
                    continue
                gsig, gbytes = cache[key]
                if gsig == sig:
                    hits.append(f'{enc}_k{k}_{"sat" if sat else "unsat"}')
                    if gbytes == text:
                        confirmed.append(hits[-1])
    return hits, confirmed, m, n


def main(w6dir):
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_w6_cold_union as W6
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    x21 = json.loads(Path('experiments/results/x21-open-census/run.json').read_text())['rows']
    pos = [r for r in x21 if r['explicit'] == 'verified']
    w6 = [json.loads(l) for l in open('experiments/results/w6-cold-union/run.jsonl')]
    rng = random.Random(32032)
    negpool = [r for r in w6 if 'wphp' not in r['aliases'][0]['name']]
    neg = rng.sample(negpool, 200)
    cases = []
    for r in pos:
        text = (Path(w6dir) / 'src' / f'{r["id"]}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(text)]
        cases.append(('positive_original', r['name'], cnf, text))
        ren = V88.rename(cnf, f'x32:{r["id"]}')
        cases.append(('positive_renamed', r['name'], ren, W6.dimacs([list(c) for c in ren]).encode()))
        sh = list(cnf)
        rng.shuffle(sh)
        cases.append(('positive_shuffled', r['name'], sh, W6.dimacs([list(c) for c in sh]).encode()))
    for r in neg:
        text = (Path(w6dir) / 'src' / f'{r["id"]}.cnf').read_bytes()
        cases.append(('negative', r['aliases'][0]['name'], [tuple(c) for c in VM.read_dimacs(text)], text))
    cache, rows = {}, []
    for kind, name, cnf, text in cases:
        t0 = time.process_time()
        hits, conf, m, n = recognize(cnf, text, cache)
        rows.append(dict(kind=kind, name=name, m=m, n=n, recognized=hits, confirmed=conf, cpu=round(time.process_time() - t0, 3)))
    s = {}
    for kind in ('positive_original', 'positive_renamed', 'positive_shuffled', 'negative'):
        g = [r for r in rows if r['kind'] == kind]
        s[kind] = dict(n=len(g), recognized_unique=sum(len(r['recognized']) == 1 for r in g),
                       recognized_ambiguous=sum(len(r['recognized']) > 1 for r in g),
                       not_recognized=sum(not r['recognized'] for r in g), confirmed=sum(bool(r['confirmed']) for r in g),
                       recognized_correct=sum(any(h.split('_k')[0] in r['name'] for h in r['recognized']) for r in g),
                       cpu_mean=round(sum(r['cpu'] for r in g) / max(1, len(g)), 3))
    s['false_recognitions_on_negatives'] = [dict(name=r['name'], recognized=r['recognized'], confirmed=r['confirmed'])
                                            for r in rows if r['kind'] == 'negative' and r['recognized']]
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
