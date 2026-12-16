"""AC17: challenge the frozen union on two generator lineages absent from X188-X253 -- PROTOCOL FROZEN BEFORE ANY SOLVER RUN.

Lineages (no file in experiments/ mentions either before this module; both are specified outside this project):
  langford   Langford pairs L(2, n) (CSPLib problem 024): arrange two copies of 1..n in 2n positions so the two k's
             have exactly k numbers between them. Truth by the classical theorem: a solution exists iff n = 0 or 3 (mod
             4). Encoding (fixed here): variable y(k, p) = "the first k sits at position p" for 0 <= p < 2n - k - 1;
             exactly one p per k (one at-least-one clause, pairwise at-most-one); every position is covered by exactly
             one placement (at-least-one clause over all placements covering it, pairwise at-most-one).
             Sizes n = 5 .. 16: SAT n in {7, 8, 11, 12, 15, 16}, UNSAT n in {5, 6, 9, 10, 13, 14}.
  pebbling   XOR-substituted pyramid pebbling formulas (Ben-Sasson & Wigderson style): pyramid of height h (vertex
             (r, c), 0 <= c <= r < h; sources on the bottom row r = h - 1; (r, c) has predecessors (r + 1, c) and
             (r + 1, c + 1)); each vertex v carries two variables v1, v2 and "v is pebbled" means v1 XOR v2. Clauses:
             every source pebbled; for every non-source v with predecessors u, w: (u pebbled and w pebbled) -> v
             pebbled; UNSAT sibling adds "the sink (0, 0) is not pebbled", SAT sibling omits it. Every pebbled-literal
             combination expanded to CNF over the XOR variables (each implication becomes 2^3 = 8 clauses of width 6,
             each source 2 clauses, the sink 2 clauses). Truth: UNSAT with the sink clause (pebbling contradiction),
             SAT without (all vertices pebbled). Heights h = 8, 16, 24, 32, 48, 64.
Blinding (fixed here): every source is presented once, renamed by a signed variable permutation and clause shuffle
(seed = 'ac17:blind:' + the family's canonical byte hash), written as <sha256[:16]>.cnf; the manifest maps the blinded
name to (family, size, truth) and is read only by the evaluator. Workers receive the bytes and 'None' as truth.
Arms and clock (fixed here): the frozen v7k23 (experiments.claude_x257_cdcl_first), v7j (the panels' comparator,
experiments.claude_x125_policy_v7i worker as in X253's harness), and the reviewed candidate v7k23t
(experiments.claude_x251_php_table); one 10 s CPU clock per arm and source, arms alternating per source; every
certificate replayed by verifier v11; to be run on a quiet host (load average < 4, recorded) -- not at the time of the
freeze (load ~19, AD9). Reported: per family and size, each arm's result, gains / losses, overlap, the remainder
including every timeout.
Run from the repository root:
  python3 -m experiments.claude_ac17_lineages generate WORK      (writes WORK/src/*.cnf and the manifest; no solving)
Written by Opus (Claude Opus 5.5) for todo.md task AC17.
"""
from collections import Counter
from itertools import combinations, product
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/ac17-lineages')
LANGFORD_N = tuple(range(5, 17))
PEBBLING_H = (8, 16, 24, 32, 48, 64)


def langford(n):
    var = {}
    for k in range(1, n + 1):
        for p in range(2 * n - k - 1):
            var[(k, p)] = len(var) + 1
    cnf = []
    for k in range(1, n + 1):
        vs = [var[(k, p)] for p in range(2 * n - k - 1)]
        cnf.append(tuple(vs))
        cnf += [(-a, -b) for a, b in combinations(vs, 2)]
    for q in range(2 * n):
        cov = [var[(k, p)] for (k, p) in var if q in (p, p + k + 1)]
        cnf.append(tuple(cov))
        cnf += [(-a, -b) for a, b in combinations(cov, 2)]
    return cnf, n % 4 in (0, 3)


def pebbling(h, sink):
    idx = {}
    for r in range(h):
        for c in range(r + 1):
            idx[(r, c)] = (2 * len(idx) + 1, 2 * len(idx) + 2)

    def peb(v, val):
        """clauses forcing (v1 xor v2) == val"""
        a, b = idx[v]
        return [(a, b), (-a, -b)] if val else [(-a, b), (a, -b)]
    cnf = []
    for c in range(h):
        cnf += peb((h - 1, c), True)
    for r in range(h - 1):
        for c in range(r + 1):
            u, w, v = (r + 1, c), (r + 1, c + 1), (r, c)
            # (u xor) and (w xor) -> (v xor): for every assignment of u1,u2,w1,w2,v1,v2 violating it, one blocking clause
            vars6 = list(idx[u]) + list(idx[w]) + list(idx[v])
            for bits in product((False, True), repeat=6):
                pu, pw, pv = bits[0] != bits[1], bits[2] != bits[3], bits[4] != bits[5]
                if pu and pw and not pv:
                    cnf.append(tuple(-x if bt else x for x, bt in zip(vars6, bits)))
    if sink:
        cnf += peb((0, 0), False)
    return cnf, not sink


def dimacs(cnf):
    nv = max(abs(l) for c in cnf for l in c)
    return (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()


def blind(cnf, seed):
    rng = random.Random(seed)
    n = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, n + 1)}
    out = [tuple(sg[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    out = [tuple(rng.sample(c, len(c))) for c in out]
    rng.shuffle(out)
    return out


def generate(work):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = [('langford', n, *langford(n)) for n in LANGFORD_N]
    items += [('pebbling', h, *pebbling(h, sink)) for h in PEBBLING_H for sink in (True, False)]
    manifest = []
    for fam, size, cnf, truth in items:
        canon = dimacs(cnf)
        ch = hashlib.sha256(canon).hexdigest()
        raw = dimacs(blind(cnf, f'ac17:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        manifest.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, family=fam, size=size, truth=truth,
                             clauses=len(cnf), bytes=len(raw)))
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1))
    print(json.dumps(dict(sources=len(manifest), by=dict(Counter((m['family'], m['truth']) for m in manifest)).__repr__(),
                          max_bytes=max(m['bytes'] for m in manifest)), indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'generate':
        generate(sys.argv[2])


def evaluate(work):
    """The frozen protocol's evaluation: arms v7k23, v7j, v7k23t, one 10 s clock each (the X253 harness's call_full),
    arms rotated per source, v11 replay; the manifest is read only here, after the runs, to score them."""
    import os
    import subprocess
    import experiments.claude_x207_replay_v8 as R
    d = Path(work)
    certs = d / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    arms = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7j': 'experiments.claude_x125_policy_v7i',
            'v7k23t': 'experiments.claude_x251_php_table'}
    names = sorted(p.stem for p in (d / 'src').glob('*.cnf'))
    load0 = os.getloadavg()
    runs = []
    order = list(arms)
    for k, nm in enumerate(names):
        row = dict(name=nm)
        for a in order[k % 3:] + order[:k % 3]:
            tag = f'{nm}__{a}'
            for q in certs.glob(f'{tag}.*'):
                q.unlink()
            pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', arms[a], 'one', str(d / 'src' / f'{nm}.cnf'), 'None', str(certs), tag],
                                capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            fin = next((e for e in ev if 'final' in e), None)
            r = dict(result=fin['final'] if fin else 'timeout', route=fin.get('route') if fin else None, cpu=fin['cpu'] if fin else 10.0,
                     answer=fin.get('answer') if fin else None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        runs.append(row)
        print(json.dumps(row), flush=True)
    load1 = os.getloadavg()
    man = {m['name']: m for m in json.loads((OUT / 'manifest.json').read_text())}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for r in runs:
        r.update(family=man[r['name']]['family'], size=man[r['name']]['size'], truth=man[r['name']]['truth'])
        for a in arms:
            if ok(r[a]):
                r[a]['correct'] = r[a]['answer'] == r['truth']
    summ = {}
    for fam in ('langford', 'pebbling'):
        rs = [r for r in runs if r['family'] == fam]
        summ[fam] = {a: dict(decided=sum(ok(r[a]) for r in rs), wrong=sum(ok(r[a]) and not r[a]['correct'] for r in rs),
                             by_truth={str(t): sum(ok(r[a]) for r in rs if r['truth'] is t) for t in (True, False)},
                             routes=sorted({r[a]['route'] for r in rs if ok(r[a])})) for a in arms}
        summ[fam]['remainder'] = [(r['size'], r['truth']) for r in rs if not any(ok(r[a]) for a in arms)]
        summ[fam]['v7k23_only'] = [(r['size'], r['truth']) for r in rs if ok(r['v7k23']) and not ok(r['v7j'])]
        summ[fam]['v7j_only'] = [(r['size'], r['truth']) for r in rs if ok(r['v7j']) and not ok(r['v7k23'])]
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(dict(summary=summ, load=[load0, load1]), indent=1))
    print(json.dumps(dict(summary=summ, load=[load0, load1]), indent=1))


if __name__ == '__main__' and sys.argv[1] == 'evaluate':
    evaluate(sys.argv[2])
