"""AJ9: verifier/verify_certificate_v4_fast.py (index the source once, cache reference canons) against v4 -- equal verdicts
on every oracle-cert-4 certificate on disk plus seeded mutations, and CPU before / after on the n = 64 sources.

Corpus: every *.cert.json with format oracle-cert-4 and a sibling .cnf under the given roots (repository results and the
scratch certificate directories of earlier rows, AF6 / AG9 / AH7 / AI5 / ...), deduplicated by certificate sha256; plus the
large certificates built here: AJ1's whole order sources (k = 2..5, n = 64), AJ6's W6 02582 (sinz_5_64) and AJ1's W6 02870
(order_4_64) routes. Equality is on the full verdict (accepted, reason); an exception counts as the verdict 'error'.
Mutations (seed 9, up to 400 certificates, one mutation each, chosen in turn): flip a literal in a local clause, c + 1,
ref -> another index, drop the signed flag, drop the last proof line, drop a pigeon, replace a pigeon literal, a pigeon
clause with one literal removed, a tautology appended to a local clause.
CPU: process time of verify() in the same process, best of 3 per certificate, for the large certificates.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj9_v4_fast W6DIR WORK ROOT...
Written by Opus (Claude Opus 5.5) for todo.md task AJ9.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402
import verify_certificate_v4_fast as VF   # noqa: E402

OUT = Path('experiments/results/aj9-v4-fast')
MUTS = ['flip_local', 'c_plus', 'ref_other', 'unsign', 'drop_proof_line', 'drop_pigeon', 'pigeon_lit', 'pigeon_short', 'taut_local']


def verdict(mod, p):
    t = time.process_time()
    try:
        ok, why = mod.verify(p)
        v = [bool(ok), why]
    except Exception as ex:
        v = ['error', type(ex).__name__]
    return v, time.process_time() - t


def corpus(roots):
    seen, out = set(), []
    for root in roots:
        for p in sorted(Path(root).rglob('*.cert.json')):
            try:
                b = p.read_bytes()
            except OSError:
                continue
            if b'"oracle-cert-4"' not in b:
                continue
            if not p.with_name(p.name[:-len('.cert.json')] + '.cnf').exists():
                continue
            h = hashlib.sha256(b).hexdigest()
            if h not in seen:
                seen.add(h)
                out.append(p)
    return out


def mutate(cert, kind, rng):
    holes, pig = cert['holes'], cert['pigeons']
    if kind == 'flip_local':
        hs = [h for h in holes if h.get('local')]
        if not hs:
            return False
        h = rng.choice(hs)
        cl = rng.choice(h['local'])
        j = rng.randrange(len(cl))
        cl[j] = -cl[j]
    elif kind == 'c_plus':
        rng.choice(holes)['c'] += 1
    elif kind == 'ref_other':
        hs = [h for h in holes if 'ref' in h]
        if not hs or len(holes) < 2:
            return False
        h = rng.choice(hs)
        h['ref'] = rng.choice([i for i in range(len(holes)) if i != h['ref']])
    elif kind == 'unsign':
        hs = [h for h in holes if h.get('signed')]
        if not hs:
            return False
        rng.choice(hs).pop('signed')
    elif kind == 'drop_proof_line':
        hs = [h for h in holes if h.get('proof')]
        if not hs:
            return False
        rng.choice(hs)['proof'].pop()
    elif kind == 'drop_pigeon':
        if len(pig) < 2:
            return False
        pig.pop(rng.randrange(len(pig)))
    elif kind == 'pigeon_lit':
        p = rng.choice(pig)
        p[rng.randrange(len(p))] = -p[0] if len(p) > 1 else 10 ** 7
    elif kind == 'pigeon_short':
        p = rng.choice(pig)
        if len(p) < 2:
            return False
        p.pop()
    elif kind == 'taut_local':
        hs = [h for h in holes if h.get('local')]
        if not hs:
            return False
        cl = rng.choice(rng.choice(hs)['local'])
        cl.append(-cl[0])
    return True


def build_large(w6, work):
    import experiments.claude_aj1_order_proof as AJ1
    w = Path(work) / 'large'
    w.mkdir(parents=True, exist_ok=True)
    unlink = Path.unlink
    Path.unlink = lambda self, missing_ok=False: None          # keep AJ1's whole-source certificates
    try:
        for k in (2, 3, 4, 5):
            AJ1.full_source(k, 64, w)
    finally:
        Path.unlink = unlink
    for mod, sid in (('experiments.claude_aj6_sinz_route', '02582'), ('experiments.claude_aj1_order_proof', '02870')):
        arg = 'one' if 'aj6' in mod else 'route'
        subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, arg, str(Path(w6) / 'src' / f'{sid}.cnf'), str(w), f'w6_{sid}'], capture_output=True)
    return sorted(w.glob('*.cert.json'))


def main(w6, work, *roots):
    OUT.mkdir(parents=True, exist_ok=True)
    large = build_large(w6, work)
    paths = corpus(roots)
    rows = []
    for p in paths:
        a, ta = verdict(V4, p)
        b, tb = verdict(VF, p)
        rows.append(dict(cert=str(p), v4=a, fast=b, equal=a == b, v4_cpu=round(ta, 4), fast_cpu=round(tb, 4)))
    rng = random.Random(9)
    mut_rows, mdir = [], Path(work) / 'mut'
    mdir.mkdir(parents=True, exist_ok=True)
    sample = rng.sample(paths, min(400, len(paths)))
    for i, p in enumerate(sample):
        cert = json.loads(p.read_text())
        kind = MUTS[i % len(MUTS)]
        if not mutate(cert, kind, rng):
            continue
        q = mdir / f'm{i}.cert.json'
        shutil.copyfile(p.with_name(p.name[:-len('.cert.json')] + '.cnf'), mdir / f'm{i}.cnf')
        q.write_text(json.dumps(cert))
        a, _ = verdict(V4, q)
        b, _ = verdict(VF, q)
        mut_rows.append(dict(cert=str(p), mutation=kind, v4=a, fast=b, equal=a == b))
        for f in (q, mdir / f'm{i}.cnf'):
            f.unlink()
    big = []
    for p in large:
        ta, tb, va, vb = [], [], None, None
        for _ in range(3):
            va, t = verdict(V4, p)
            ta.append(t)
            vb, t = verdict(VF, p)
            tb.append(t)
        n = sum(1 for _ in open(p.with_name(p.name[:-len('.cert.json')] + '.cnf')))
        big.append(dict(cert=p.name, lines=n, v4=va, fast=vb, equal=va == vb, v4_cpu=round(min(ta), 3), fast_cpu=round(min(tb), 3),
                        speedup=round(min(ta) / min(tb), 2)))
    s = dict(corpus=len(rows), equal=sum(r['equal'] for r in rows), verdicts=dict(Counter(str(r['v4'][0]) for r in rows)),
             corpus_cpu_v4=round(sum(r['v4_cpu'] for r in rows), 2), corpus_cpu_fast=round(sum(r['fast_cpu'] for r in rows), 2),
             mutations=len(mut_rows), mutations_equal=sum(r['equal'] for r in mut_rows),
             mutation_verdicts=dict(Counter(f"{r['mutation']}:{r['v4'][0]}" for r in mut_rows)),
             large=big, load=os.getloadavg(),
             dirs=dict(Counter(str(Path(r['cert']).parent).replace(str(Path(work).parent), '<scratch>') for r in rows)))
    (OUT / 'corpus.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'mutations.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in mut_rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'dirs'}, indent=1))
    for r in rows + mut_rows:
        if not r['equal']:
            print('DIFF', r)


if __name__ == '__main__':
    main(*sys.argv[1:])
