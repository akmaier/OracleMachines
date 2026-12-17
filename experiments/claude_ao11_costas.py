"""AO11: Costas arrays continued (AN4) -- orders 13 .. 16 against the frozen union (AN4's generator, truth by exhaustive search).
GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions Costas arrays before this module): a Costas array of
order n is a permutation pi of 0..n-1 whose displacement vectors (j - i, pi(j) - pi(i)), i < j, are pairwise distinct.
They exist for every n <= 31.
Encoding: x(i, v) "pi(i) = v" with exactly one per row and per column (at-least-one + pairwise at-most-one);
occurrence variables z(i, dx, dy) with (-x(i, v) v -x(i + dx, v + dy) v z(i, dx, dy)) for every v; pairwise at-most-one
over i of z(i, dx, dy) for every displacement (dx >= 1, dy != 0).
Instances, n = 13 .. 16:
  SAT     plain existence
  UNSAT   existence with a fixed prefix pi(0..k-1) = p_0..p_(k-1) (units), p drawn as a random partial permutation (seed
          'an4:prefix:n'), k the smallest prefix length (k >= 2) for which an exhaustive backtracking search finds no
          Costas array extending it (truth decided here, before the freeze)
Blinding as AC17 (seed 'ao11:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm and clock: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ao11_costas generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AO11 (from AN4's module).
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/ao11-costas')
NS = range(13, 17)


def extend(n, prefix):
    """True iff some Costas array of order n starts with prefix (exhaustive backtracking)."""
    perm, used, disp = list(prefix), set(prefix), set()
    for i, j in combinations(range(len(perm)), 2):
        d = (j - i, perm[j] - perm[i])
        if d in disp:
            return False
        disp.add(d)

    def rec():
        i = len(perm)
        if i == n:
            return True
        for v in range(n):
            if v in used:
                continue
            new = [(i - k, v - perm[k]) for k in range(i)]
            if any(d in disp for d in new) or len(set(new)) != len(new):
                continue
            perm.append(v)
            used.add(v)
            disp.update(new)
            if rec():
                return True
            perm.pop()
            used.discard(v)
            disp.difference_update(new)
        return False
    return rec()


def unsat_prefix(n):
    rng = random.Random(f'an4:prefix:{n}')
    order = list(range(n))
    rng.shuffle(order)
    for k in range(2, n + 1):
        if not extend(n, order[:k]):
            return order[:k]
    return None


def costas(n, prefix=()):
    x = lambda i, v: i * n + v + 1
    top = [n * n]

    def new():
        top[0] += 1
        return top[0]
    cnf = []
    for i in range(n):
        cnf.append(tuple(x(i, v) for v in range(n)))
        cnf += [(-x(i, a), -x(i, b)) for a, b in combinations(range(n), 2)]
    for v in range(n):
        cnf.append(tuple(x(i, v) for i in range(n)))
        cnf += [(-x(a, v), -x(b, v)) for a, b in combinations(range(n), 2)]
    for dx in range(1, n):
        for dy in range(-(n - 1), n):
            if dy == 0:
                continue
            zs = []
            for i in range(n - dx):
                cl = [(v, v + dy) for v in range(n) if 0 <= v + dy < n]
                if not cl:
                    continue
                z = new()
                zs.append(z)
                cnf += [(-x(i, v), -x(i + dx, w), z) for v, w in cl]
            cnf += [(-a, -b) for a, b in combinations(zs, 2)]
    cnf += [(x(i, v),) for i, v in enumerate(prefix)]
    return cnf


def instances():
    for n in NS:
        yield dict(n=n, kind='plain', prefix=[], truth=True), costas(n)
        p = unsat_prefix(n)
        yield dict(n=n, kind='prefix', prefix=p, truth=False), costas(n, p)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = list(instances())
    for m, _ in items:                              # truth re-checked by the exhaustive search
        assert extend(m['n'], m['prefix']) == m['truth'], m
    AG6.uniqueness_check(((m['n'], m['kind']), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'ao11:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, clauses=len(cnf), **m))
        print(m['n'], m['kind'], m['prefix'], len(cnf), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import os
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    d = Path(work)
    certs = d / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    load0 = os.getloadavg()
    runs = []
    for p in sorted((d / 'src').glob('*.cnf')):
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, p.stem)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, p.stem, verifier='verifier/verify_certificate_v11.py')
        runs.append(dict(name=p.stem, **r))
    man = {m['name']: m for m in json.loads((OUT / 'manifest.json').read_text())}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for r in runs:
        m = man[r['name']]
        r.update(n=m['n'], kind=m['kind'], truth=m['truth'], clauses=m['clauses'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: (r['n'], r['kind']))
    s = dict(load=[load0, os.getloadavg()], sources=len(runs), decided=sum(ok(r) for r in runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min((r['n'] for r in runs if r['truth'] is t and not ok(r)), default=None) for t in (True, False)},
             rows=[(r['n'], r['kind'], r['truth'], r['clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
