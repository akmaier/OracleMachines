"""Z20-22: does v7k43's size-triggered Skyscraper gate (Y20-13: header variables <= 5,000, U19-24's route via V20-15's
gate, 3 s) generalise to Skyscraper encodings from another generator? GENERATOR, PANEL AND PROTOCOL FROZEN HERE BEFORE
ANY RUN; manifest written before evaluation.
Clue sets: AQ4's twelve (n = 4, 5, 6, k = 0, 1; true clues = SAT, one changed clue = UNSAT by AQ4's exhaustive search),
captured from AQ4.instances() unchanged. Encoding 2 (new; differs from AQ4's everywhere except the one-hot cells):
  * cells: x(r, c, h) one-hot (at-least-one + pairwise at-most-one), Latin rows / columns as at-most-one per height only
    (the at-least-one per height is implied and omitted);
  * visibility directly: t(j, h) <-> cell j has height h and no earlier cell has height >= h (t -> x(j, h); t -> not
    x(i, h') for i < j, h' >= h; x(j, h) and no earlier blocker -> t), vis(j) <-> OR_h t(j, h);
  * exactly k visible by a totalizer (unary sums over a balanced binary tree of the line's vis variables), then the
    output unit for '>= k' and the negated unit for '>= k + 1';
  * variables renumbered by a seeded permutation and clauses shuffled (seed 'z20-22:' + n + k + kind), then blinded as
    AC17 (seed 'z20-22:blind:' + canonical hash).
Evaluate: v7k43 (experiments.claude_y20_13_v7k43) and v7k23, one AE6.call each (10 s clock), order alternating, v11
replay; per source the header variables (trigger <= 5,000?), whether v7k43 certified by the gate (route 'skyscraper'),
routes, CPU; 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_z20_22_skyscraper_enc2 generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task Z20-22.
"""
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/z20-22-skyscraper-enc2')
ARMS = {'v7k43': 'experiments.claude_y20_13_v7k43', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def encode2(n, clues, lines):
    x = lambda r, c, h: (r * n + c) * n + h
    top = [n * n * n]

    def new():
        top[0] += 1
        return top[0]
    cnf = []
    for r in range(n):
        for c in range(n):
            cnf.append(tuple(x(r, c, h) for h in range(1, n + 1)))
            cnf += [(-x(r, c, a), -x(r, c, b)) for a, b in combinations(range(1, n + 1), 2)]
    for h in range(1, n + 1):
        for i in range(n):
            for grp in ([x(i, c, h) for c in range(n)], [x(r, i, h) for r in range(n)]):
                cnf += [(-a, -b) for a, b in combinations(grp, 2)]

    def totalizer(ins):
        if len(ins) == 1:
            return ins
        a, b = totalizer(ins[:len(ins) // 2]), totalizer(ins[len(ins) // 2:])
        out = [new() for _ in range(len(a) + len(b))]
        for i in range(len(a) + 1):
            for j in range(len(b) + 1):
                if i + j >= 1:
                    cnf.append(tuple(([-a[i - 1]] if i else []) + ([-b[j - 1]] if j else []) + [out[i + j - 1]]))
                if i + j < len(out):
                    cnf.append(tuple(([a[i]] if i < len(a) else []) + ([b[j]] if j < len(b) else []) + [-out[i + j]]))
        return out
    for key, cells in lines.items():
        k = clues[key]
        vis = []
        for j, (r, c) in enumerate(cells):
            ts = []
            for h in range(1, n + 1):
                t = new()
                ts.append(t)
                blockers = [x(rr, cc, hh) for (rr, cc) in cells[:j] for hh in range(h, n + 1)]
                cnf.append((-t, x(r, c, h)))
                cnf += [(-t, -bl) for bl in blockers]
                cnf.append(tuple([-x(r, c, h)] + blockers + [t]))
            v = new()
            vis.append(v)
            cnf += [(v, -t) for t in ts]
            cnf.append(tuple([-v] + ts))
        out = totalizer(vis)
        cnf.append((out[k - 1],))
        if k < len(out):
            cnf.append((-out[k],))
    return cnf


def shuffle(cnf, seed):
    rng = random.Random(seed)
    nv = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    cnf = [tuple((perm[abs(l) - 1]) * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(cnf)
    return cnf


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_aq4_skyscrapers as AQ4
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    captured = []
    orig = AQ4.encode
    AQ4.encode = lambda n, clues: (captured.append((n, dict(clues))), [])[1]
    try:
        metas = [m for m, _ in AQ4.instances()]
    finally:
        AQ4.encode = orig
    assert len(metas) == len(captured) == 12
    man = []
    for m, (n, clues) in zip(metas, captured):
        assert m['n'] == n
        cnf = shuffle(encode2(n, clues, AQ4.lines_of(n)), f"z20-22:{n}:{m['k']}:{m['kind']}")
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'z20-22:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        nv = int(raw.split(b'\n', 1)[0].split()[2]) if raw.startswith(b'p') else max(abs(l) for c in cnf for l in c)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, **m, n_clauses=len(cnf), header_vars=nv))
        print(json.dumps(man[-1]), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, m in enumerate(json.loads((OUT / 'manifest.json').read_text())):
        p = work / 'src' / f"{m['name']}.cnf"
        row = dict(m, load=round(os.getloadavg()[0], 1))
        for a in (('v7k43', 'v7k23') if k % 2 == 0 else ('v7k23', 'v7k43')):
            r = AE6.call(ARMS[a], p, certs, f"{m['name']}__{a}")
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{m['name']}__{a}", verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(sources=len(rows), decided={a: sum(ok(r[a]) for r in rows) for a in ARMS},
             gate_fired=sum(r['v7k43'].get('route') == 'skyscraper' for r in rows),
             under_trigger=sum(r['header_vars'] <= 5000 for r in rows),
             wrong=[(r['name'], a) for r in rows for a in ARMS if ok(r[a]) and r[a].get('answer') != r['truth']])
    (OUT / 'eval.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
