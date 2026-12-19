"""U19-03: does the union decide the symmetry-broken order-6 Graeco-Latin formula? PROTOCOL FROZEN HERE BEFORE ANY RUN.
Sources (blinded as AC17, seed 'u19-03:blind:' + canonical hash): AS4's order-6 encoding plus T19-14's 17 units, and
plus U19-02's 18 units; and AS4's three misses at 10 s (order 6 no_pair, order 7 givens k = 0, 1; AS4's WORK/src bytes).
Arms: v7k23 (experiments.claude_x257_cdcl_first) with its 10 s clock, and the same union with a 60 s clock (this
module's worker: every RLIMIT_CPU request mapped to (60, 61) -- the union's layers set (10, 11) in several places --
and X1.LIMIT = 60, then X257.worker; the union's plans and slices unchanged, so the extra time goes to the final step).
(Correction before any 60 s result: the first run set only X1.LIMIT and failed in setrlimit, 'not allowed to raise
maximum limit', on all five sources.) One AE6.call per arm and source, v11 replay of every artifact.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_u19_03_tarry_union run WORK AS4_WORK
  python3 -m experiments.claude_u19_03_tarry_union one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task U19-03.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/u19-03-tarry-union')
ARMS = {'v7k23_10s': 'experiments.claude_x257_cdcl_first', 'v7k23_60s': 'experiments.claude_u19_03_tarry_union'}


def worker(*a):
    import resource
    base = resource.setrlimit

    def at60(which, lim):                       # the union's layers set (10, 11) in several places (X201, X209, X214, ...)
        return base(which, (60, 61) if which == resource.RLIMIT_CPU else lim)
    resource.setrlimit = at60
    import experiments.claude_x1_one_clock as X1
    X1.LIMIT = 60
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(*a)


def run(work, as4):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_as4_graeco_latin as AS4
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    n = 6
    a = lambda r, c, v: (r * n + c) * n + v + 1
    b = lambda r, c, v: n ** 3 + (r * n + c) * n + v + 1
    cnf = [tuple(c) for c in AS4.encode(n, {})]
    u17 = [(a(0, c, c),) for c in range(n)] + [(b(0, c, c),) for c in range(n)] + [(a(r, 0, r),) for r in range(1, n)]
    srcs = []
    for tag, f in (('order6_u17', cnf + u17), ('order6_u18', cnf + u17 + [(b(1, 0, 2),)])):
        ch = hashlib.sha256(AC17.dimacs(f)).hexdigest()
        raw = AC17.dimacs(AC17.blind(f, f'u19-03:blind:{ch}'))
        p = work / 'src' / f'{tag}.cnf'
        p.write_bytes(raw)
        srcs.append((tag, p, False))
    man = {m['name']: m for m in json.loads(Path('experiments/results/as4-graeco-latin/manifest.json').read_text())}
    for nm, m in sorted(man.items()):
        if (m['n'], m['kind']) in ((6, 'no_pair'), (7, 'givens')):
            srcs.append((f"as4_n{m['n']}_k{m['k']}_{m['kind']}", Path(as4) / 'src' / f'{nm}.cnf', m['truth']))
    rows = []
    for tag, p, truth in srcs:
        row = dict(source=tag, truth=truth, load=round(os.getloadavg()[0], 2))
        for arm, mod in ARMS.items():
            r = AE6.call(mod, p, certs, f'{tag}__{arm}')
            r.pop('pre_cpu', None)
            if r['result'] == 'timeout' and arm.endswith('60s'):
                r['cpu'] = 60.0
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f'{tag}__{arm}', verifier='verifier/verify_certificate_v11.py')
            row[arm] = r
        rows.append(row)
        print(json.dumps(row), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    s = dict(sources=len(rows), decided={arm: [r['source'] for r in rows if ok(r[arm])] for arm in ARMS},
             wrong=sum(ok(r[arm]) and r[arm]['answer'] != r['truth'] for r in rows for arm in ARMS), load_end=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
