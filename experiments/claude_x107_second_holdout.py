"""X107: a second locked holdout, v7b (Y2) against v7 (X105) on fresh bases (test on untouched inputs, after Y2 / X13).

X13's holdout has been used twice (v7 vs v6, then v7b vs v7 in Y2), so v7b is checked on a new one. Route,
comparator, training hashes and the acceptance rule are frozen in experiments/results/x107-second-holdout/protocol.json
and committed BEFORE any holdout input is generated; `run` refuses to start unless the module hash and both
manifests still match. Copied from claude_x13_locked_holdout.py with these changes only:
  families   G1 sinz/adder (alternating), G2 order/commander/totalizer (period 3), G3 bubble/sinz/commander (period 3);
             none of these mixes was used by X75 / X89 / X102 / X105 / X13
  sizes      k = 2, 3; n = 16, 24, 32
  truth      UNSAT (kn + 1 pigeons) and a SAT sibling (last pigeon clause dropped)
  presentations  the base bytes plus X75's transform at seeds 107107 + 10 b + t,
             t < 3 (b = base index)
Arms: v7b (Y2) and v7 (X105), each its own single cold 10 s clock, paired and
alternating, truth withheld from the workers (the comparison is scored
afterwards), 3 jobs.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x107_second_holdout freeze       (writes protocol.json; commit it first)
  python3 -m experiments.claude_x107_second_holdout run PANELDIR (checks the protocol, generates, runs)
Written by Opus (Claude Opus 5.5) for todo.md task X107 (derived from X13).
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import sys

OUT = Path('experiments/results/x107-second-holdout')
PROTOCOL = OUT / 'protocol.json'
FAMILIES = {'G1': ('sinz', 'adder'), 'G2': ('order', 'commander', 'totalizer'), 'G3': ('bubble', 'sinz', 'commander')}
KS, NS, T = (2, 3), (16, 24, 32), 3
RULE = ('Keep v7b over v7 on this holdout iff (a) 0 wrong answers in both arms and 0 rejected certificates, and (b) v7b-only '
        'certified presentations >= v7-only certified presentations. Report the paired sign test, first-presentation '
        '(base bytes) coverage per base, all-presentation coverage per base, timeouts and the residual list; significance '
        'is reported, not required. No threshold, gate or route is changed after generation.')


def bases():
    import experiments.claude_x58_shape_refusal as X58
    out = []
    for fam, pat in FAMILIES.items():
        for k in KS:
            for n in NS:
                cnf = X58.php(k, n, [pat[j % len(pat)] for j in range(n)])
                m = k * n + 1
                out.append((f'{fam}_k{k}_n{n}_unsat', fam, k, n, False, cnf))
                out.append((f'{fam}_k{k}_n{n}_sat', fam, k, n, True, cnf[:m - 1] + cnf[m:]))
    return out


def freeze():
    import experiments.claude_u1_union as U
    import experiments.claude_x105_policy_v7 as X105
    import experiments.claude_y2_policy_v7b as Y2
    OUT.mkdir(parents=True, exist_ok=True)
    train = sorted(json.loads(l)['sha256'] for l in open('experiments/results/x102-untouched-mixes-policy/run.jsonl'))
    train += sorted(json.loads(l)['sha256'] for l in open('experiments/results/x96-canon-binary/run.jsonl') if json.loads(l)['seed'] is not None)
    train += sorted(json.loads(l)['sha256'] for l in open('experiments/results/x13-locked-holdout/run.jsonl'))
    proto = dict(task='X107', candidate=dict(policy='v7b', module='experiments/claude_y2_policy_v7b.py', manifest=str(Y2.MANIFEST),
                                             manifest_sha256=U.file_hash(str(Y2.MANIFEST))),
                 comparator=dict(policy='v7', module='experiments/claude_x105_policy_v7.py', manifest=str(X105.MANIFEST),
                                 manifest_sha256=U.file_hash(str(X105.MANIFEST))),
                 training_panels=dict(x102=80, x96_transformed=180, x13=96, count=len(train), sha256_of_sorted_hashes=hashlib.sha256('\n'.join(train).encode()).hexdigest()),
                 holdout=dict(generator='X58.php (W69 encodings)', families={k: list(v) for k, v in FAMILIES.items()}, k=list(KS), n=list(NS),
                              truth='UNSAT (kn + 1 pigeons) and SAT sibling (last pigeon clause dropped)',
                              presentations='base bytes + X75.transform seeds 107107 + 10 b + t, t < 3', module='experiments/claude_x107_second_holdout.py',
                              module_sha256=U.file_hash('experiments/claude_x107_second_holdout.py')),
                 budget='one cold process per arm per input, RLIMIT_CPU = 10 s, truth withheld from workers', acceptance_rule=RULE)
    PROTOCOL.write_text(json.dumps(proto, indent=1))
    print(PROTOCOL.read_text())


def call_policy(module, tag, pdir, sid):
    """As the frozen policies' own one_* helpers, keeping the worker's `answer` (truth is passed as None)."""
    import subprocess
    d = Path(pdir) / f'certs_{tag}'
    d.mkdir(exist_ok=True)
    name = f'{sid}__{tag}'
    for q in d.glob(f'{name}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', module, 'one', str(Path(pdir) / 'src' / f'{sid}.cnf'), 'None', str(d), name],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'))
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, answer=None, stderr=None if to else pr.stderr[-300:])


def run(panel):
    import experiments.claude_u1_union as U
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_x105_policy_v7 as X105
    import experiments.claude_y2_policy_v7b as Y2
    proto = json.loads(PROTOCOL.read_text())
    assert proto['holdout']['module_sha256'] == U.file_hash('experiments/claude_x107_second_holdout.py'), 'module changed after freezing'
    for side, mod in (('candidate', Y2), ('comparator', X105)):
        assert proto[side]['manifest_sha256'] == U.file_hash(str(mod.MANIFEST))
        for f, hh in json.loads(mod.MANIFEST.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    panel = Path(panel)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    srcs = []
    for b, (bid, fam, k, n, sat, cnf) in enumerate(bases()):
        for t in [None] + list(range(T)):
            c = cnf if t is None else X75.transform(cnf, 107107 + 10 * b + t)
            text = W6.dimacs([list(x) for x in c]).encode()
            sid = f'{bid}_{"base" if t is None else t}'
            (panel / 'src' / f'{sid}.cnf').write_bytes(text)
            srcs.append(dict(id=sid, base=bid, family=fam, k=k, n=n, truth=sat, presentation='base' if t is None else f't{t}',
                             sha256=hashlib.sha256(text).hexdigest(), aliases=[dict(name=bid, group='x107', truth=sat)]))
    (panel / 'sources.json').write_text(json.dumps(srcs, indent=1))
    OUT.mkdir(parents=True, exist_ok=True)

    def pair(t):
        i, s = t
        res = {}                                              # truth withheld from both workers
        for a in (('v7b', 'v7') if i % 2 == 0 else ('v7', 'v7b')):
            res[a] = call_policy('experiments.claude_y2_policy_v7b' if a == 'v7b' else 'experiments.claude_x105_policy_v7', a, panel, s['id'])
        return dict({k: s[k] for k in ('id', 'base', 'family', 'k', 'n', 'truth', 'presentation', 'sha256')}, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(srcs)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], v7b=(r['v7b']['result'], r['v7b']['route'], r['v7b']['cpu']), v7=(r['v7']['result'], r['v7']['route'], r['v7']['cpu']))), flush=True)
    summarize(rows)


def summarize(rows):
    ok = lambda r, a: r[a]['result'] == 'certified'
    # scored after the run: a checked answer that contradicts the generator's truth is wrong
    wrong = lambda r, a: ok(r, a) and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    plus = sum(ok(r, 'v7b') and not ok(r, 'v7') for r in rows)
    minus = sum(ok(r, 'v7') and not ok(r, 'v7b') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    per_base = {}
    for b in dict.fromkeys(r['base'] for r in rows):
        g = [r for r in rows if r['base'] == b]
        per_base[b] = {a: dict(first=ok(next(r for r in g if r['presentation'] == 'base'), a), all=all(ok(r, a) for r in g),
                               any=any(ok(r, a) for r in g), count=sum(ok(r, a) for r in g)) for a in ('v7b', 'v7')}
    s = dict(n=len(rows), v7b=sum(ok(r, 'v7b') for r in rows), v7=sum(ok(r, 'v7') for r in rows), v7b_only=plus, v7_only=minus, sign_test_p=p,
             union=sum(ok(r, 'v7b') or ok(r, 'v7') for r in rows),
             wrong={a: sum(wrong(r, a) for r in rows) for a in ('v7b', 'v7')}, answer_missing={a: sum(ok(r, a) and r[a].get('answer') is None for r in rows) for a in ('v7b', 'v7')},
             errors_or_rejected={a: sum(r[a]['result'] in ('error', 'rejected', 'wrong') for r in rows) for a in ('v7b', 'v7')},
             timeouts={a: sum(r[a]['result'] == 'timeout' for r in rows) for a in ('v7b', 'v7')},
             first_presentation={a: sum(v[a]['first'] for v in per_base.values()) for a in ('v7b', 'v7')},
             all_presentations={a: sum(v[a]['all'] for v in per_base.values()) for a in ('v7b', 'v7')},
             any_presentation={a: sum(v[a]['any'] for v in per_base.values()) for a in ('v7b', 'v7')},
             bases=len(per_base),
             by_truth={str(t): {a: sum(ok(r, a) for r in rows if r['truth'] is t) for a in ('v7b', 'v7')} | dict(n=sum(r['truth'] is t for r in rows)) for t in (True, False)},
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r, a))) for a in ('v7b', 'v7')},
             gains=[r['id'] for r in rows if ok(r, 'v7b') and not ok(r, 'v7')], losses=[r['id'] for r in rows if ok(r, 'v7') and not ok(r, 'v7b')],
             residual=[r['id'] for r in rows if not ok(r, 'v7b') and not ok(r, 'v7')], per_base=per_base)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'per_base'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
