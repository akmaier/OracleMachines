"""X140: small CDCL-late UNSAT against AA17's size gate (test on untouched inputs).

AA17's v7k = v7j + X116's 2 s probSAT slice also where m <= 4,000 (v7j runs it only behind X125's random-CNF gate). On
AA17's fresh split every UNSAT was v67-easy, so the slice never ran before a late CDCL certification. Here the inputs
are small (m <= 4,000) families on which X125's gate fails (so the arms differ) and v7j must rely on CDCL:
  R3hi   random 3-CNF at ratio 6.0 (outside the gate's [0.75, 1.25] x 4.27 window), n = 100, 130, 160, 190
  R4hi   random 4-CNF at ratio 13.0 (outside 1.25 x 9.93), n = 50, 60, 70, 80
  MIX    random 3-CNF at ratio 4.6 plus 0.3 n random binary clauses (mixed widths), n = 120, 150, 180, 210
  TS     Tseitin parity, random connected 3-regular graph, odd charge (AA9's 'verbatim' generator), n = 16, 20, 24, 28
         three seeds each (seed 'x140:<family>:<n>:<s>'), and
  PHP    plain pairwise pigeonhole, h + 1 pigeons into h holes, h = 6, 7, 8, 9
Truth is not filtered in advance: a certified answer is checked by the worker (RUP trace or model), so a loss is an
input v7j certifies and v7k does not; truth for TS / PHP is known (UNSAT), the random families are UNSAT w.h.p.
Protocol, the two manifests and this module's hash frozen in protocol.json before generation.
Comparison: paired, one cold process per arm per input, RLIMIT_CPU = 10 s, arm order alternating, 3 jobs.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x140_small_unsat freeze
  python3 -m experiments.claude_x140_small_unsat run PANELDIR
Written by Opus (Claude Opus 5.5) for todo.md task X140.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x140-small-unsat')
PROTOCOL = OUT / 'protocol.json'
RULE = ('v7k keeps AA17\'s adoption case only if v7j-only = 0 here (no UNSAT or SAT lost to the slice); every loss is '
        'named with its m and v7j CPU. Nothing is changed after generation.')


def rand_k(rng, n, m, k):
    out = []
    while len(out) < m:
        vs = rng.sample(range(1, n + 1), k)
        out.append(tuple(v if rng.random() < 0.5 else -v for v in vs))
    return out


def php(h):
    x = lambda i, j: i * h + j + 1
    cnf = [tuple(x(i, j) for j in range(h)) for i in range(h + 1)]
    cnf += [(-x(i, j), -x(i2, j)) for j in range(h) for i in range(h + 1) for i2 in range(i + 1, h + 1)]
    return cnf


def inputs():
    import experiments.claude_aa9_row_transcript as AA9
    items = []
    for fam, ns in (('R3hi', (100, 130, 160, 190)), ('R4hi', (50, 60, 70, 80)), ('MIX', (120, 150, 180, 210)), ('TS', (16, 20, 24, 28))):
        for n in ns:
            for s in range(3):
                seed = f'x140:{fam}:{n}:{s}'
                rng = random.Random(seed)
                if fam == 'R3hi':
                    cnf = rand_k(rng, n, round(6.0 * n), 3)
                elif fam == 'R4hi':
                    cnf = rand_k(rng, n, round(13.0 * n), 4)
                elif fam == 'MIX':
                    cnf = rand_k(rng, n, round(4.6 * n), 3) + rand_k(rng, n, round(0.3 * n), 2)
                else:
                    cnf, _ = AA9.instance(n, seed, 'verbatim')
                items.append((f'{fam}_{n}_{s}', fam, n, None if fam != 'TS' else False, cnf))
    for h in (6, 7, 8, 9):
        items.append((f'PHP_{h}', 'PHP', h, False, php(h)))
    return items


def freeze():
    import experiments.claude_u1_union as U
    import experiments.claude_aa17_cost_gate as AA17
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X140', candidate='v7k (AA17)', comparator='v7j (X125 v7i)',
                                        manifests={str(AA17.MANIFEST): U.file_hash(str(AA17.MANIFEST)), str(V7J.MANIFEST): U.file_hash(str(V7J.MANIFEST))},
                                        module_sha256=U.file_hash('experiments/claude_x140_small_unsat.py'),
                                        budget='one cold process per arm per input, RLIMIT_CPU = 10 s', acceptance_rule=RULE), indent=1))
    print(PROTOCOL.read_text())


def run(panel):
    import experiments.claude_u1_union as U
    import experiments.claude_aa17_cost_gate as AA17
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x125_policy_v7i as V7J
    proto = json.loads(PROTOCOL.read_text())
    assert proto['module_sha256'] == U.file_hash('experiments/claude_x140_small_unsat.py'), 'module changed after freezing'
    for mf, hh in proto['manifests'].items():
        assert U.file_hash(mf) == hh
        for f, h2 in json.loads(Path(mf).read_text())['files'].items():
            assert U.file_hash(f) == h2, f'{f} changed after freezing'
    T = AA17.threshold()
    panel = Path(panel)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    (panel / 'certs').mkdir(exist_ok=True)
    srcs = []
    for sid, fam, n, truth, cnf in inputs():
        text = W6.dimacs([list(c) for c in cnf]).encode()
        (panel / 'src' / f'{sid}.cnf').write_bytes(text)
        srcs.append(dict(id=sid, family=fam, n=n, truth=truth, m=len(cnf), size_gate=len(cnf) <= T, sha256=hashlib.sha256(text).hexdigest()))
    (panel / 'sources.json').write_text(json.dumps(srcs, indent=1))

    def pair(t):
        i, s = t
        res = {}
        for a in (('v7k', 'v7j') if i % 2 == 0 else ('v7j', 'v7k')):
            mod = 'experiments.claude_aa17_cost_gate' if a == 'v7k' else 'experiments.claude_x125_policy_v7i'
            res[a] = V7J.call_full(mod, panel / 'src' / f"{s['id']}.cnf", 'None', panel / 'certs', f"{s['id']}__{a}")
        return dict(s, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(srcs)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], m=r['m'], v7k=(r['v7k']['result'], r['v7k']['route'], r['v7k']['cpu']),
                                  v7j=(r['v7j']['result'], r['v7j']['route'], r['v7j']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    plus = [r['id'] for r in rows if ok(r, 'v7k') and not ok(r, 'v7j')]
    minus = [r['id'] for r in rows if ok(r, 'v7j') and not ok(r, 'v7k')]
    nn = len(plus) + len(minus)
    p = min(1.0, 2 * sum(comb(nn, i) for i in range(min(len(plus), len(minus)) + 1)) / 2 ** nn) if nn else 1.0
    fams = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam]
        both = [r for r in g if ok(r, 'v7k') and ok(r, 'v7j')]
        fams[fam] = dict(n=len(g), v7k=sum(ok(r, 'v7k') for r in g), v7j=sum(ok(r, 'v7j') for r in g),
                         m_range=[min(r['m'] for r in g), max(r['m'] for r in g)],
                         v7j_cpu_on_certified=sorted(round(r['v7j']['cpu'], 2) for r in g if ok(r, 'v7j')),
                         cpu_v7k_minus_v7j_on_both=round(sum(r['v7k']['cpu'] - r['v7j']['cpu'] for r in both), 2),
                         routes_v7k=sorted({r['v7k']['route'] for r in g if ok(r, 'v7k')}), routes_v7j=sorted({r['v7j']['route'] for r in g if ok(r, 'v7j')}))
    s = dict(n=len(rows), v7k=sum(ok(r, 'v7k') for r in rows), v7j=sum(ok(r, 'v7j') for r in rows), v7k_only=plus, v7j_only=minus, sign_test_p=p,
             wrong_or_rejected={a: sum(r[a]['result'] in ('wrong', 'rejected', 'error') for r in rows) for a in ('v7k', 'v7j')},
             answers={a: dict(sat=sum(ok(r, a) and r[a]['route'] == 'probsat' for r in rows)) for a in ('v7k', 'v7j')},
             first_loss_m=min((r['m'] for r in rows if r['id'] in minus), default=None), families=fams,
             residual=[r['id'] for r in rows if not ok(r, 'v7k') and not ok(r, 'v7j')])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
