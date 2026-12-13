"""X127: a third locked holdout for v7j = v7i (v7g + X125's gated probSAT) against v7 (X105) (test on untouched inputs).

v7d -> v7g and v7i were each checked against their predecessor only. X125's v7i is v7g's routes with the gated probSAT
slice, i.e. the combination the row calls v7j; it is used unchanged (its frozen manifest). The comparator is v7
(X105), the last baseline adopted on a locked holdout (X13). Route, comparator, training hashes and the acceptance
rule are frozen in experiments/results/x127-third-holdout/protocol.json and committed BEFORE any holdout input is
generated; `run` refuses to start unless the module hash and both manifests still match.
Copied from claude_x107_second_holdout.py with these changes only:
  families   H1 totalizer/commander (alternating), H2 adder/bubble/totalizer (period 3), H3 order/adder/commander
             (period 3); none of these mixes is used by X75 / X89 / X102 / X105 / X13 / X107 / X113-X124
  sizes      k = 2, 3; n = 16, 24, 32
  random     20 uniform random 3-SAT instances, n = 200, m = 852 (ratio 4.26), seeds 'x127r:<i>', base bytes only;
             truth unknown and not scored for 'wrong' (every answer is still checked by the verifiers)
  seeds      X75.transform at 127127 + 10 b + t
Written by Opus (Claude Opus 5.5) for todo.md task X127 (derived from X107).
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import sys

OUT = Path('experiments/results/x127-third-holdout')
PROTOCOL = OUT / 'protocol.json'
FAMILIES = {'H1': ('totalizer', 'commander'), 'H2': ('adder', 'bubble', 'totalizer'), 'H3': ('order', 'adder', 'commander')}
KS, NS, T = (2, 3), (16, 24, 32), 3
RULE = ('Keep v7j over v7 on this holdout iff (a) 0 wrong answers in both arms and 0 rejected certificates, and (b) v7j-only '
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
    import random
    for i in range(20):
        rng = random.Random(f'x127r:{i}')
        cnf = []
        while len(cnf) < 852:
            vs = rng.sample(range(1, 201), 3)
            cnf.append(tuple(v if rng.random() < 0.5 else -v for v in vs))
        out.append((f'R_n200_{i}', 'R', 3, 200, None, cnf))
    return out


def freeze():
    import experiments.claude_u1_union as U
    import experiments.claude_x105_policy_v7 as X105
    import experiments.claude_x125_policy_v7i as Y2
    OUT.mkdir(parents=True, exist_ok=True)
    train = sorted(json.loads(l)['sha256'] for l in open('experiments/results/x102-untouched-mixes-policy/run.jsonl'))
    train += sorted(json.loads(l)['sha256'] for l in open('experiments/results/x96-canon-binary/run.jsonl') if json.loads(l)['seed'] is not None)
    train += sorted(json.loads(l)['sha256'] for l in open('experiments/results/x13-locked-holdout/run.jsonl'))
    train += sorted(json.loads(l)['sha256'] for l in open('experiments/results/x107-second-holdout/run.jsonl'))
    proto = dict(task='X127', candidate=dict(policy='v7j (= X125 v7i: v7g + gated probSAT)', module='experiments/claude_x125_policy_v7i.py', manifest=str(Y2.MANIFEST),
                                             manifest_sha256=U.file_hash(str(Y2.MANIFEST))),
                 comparator=dict(policy='v7', module='experiments/claude_x105_policy_v7.py', manifest=str(X105.MANIFEST),
                                 manifest_sha256=U.file_hash(str(X105.MANIFEST))),
                 training_panels=dict(x102=80, x96_transformed=180, x13=96, x107=144, count=len(train), sha256_of_sorted_hashes=hashlib.sha256('\n'.join(train).encode()).hexdigest()),
                 holdout=dict(generator='X58.php (W69 encodings)', families={k: list(v) for k, v in FAMILIES.items()}, k=list(KS), n=list(NS),
                              truth='UNSAT (kn + 1 pigeons) and SAT sibling (last pigeon clause dropped); random 3-SAT n = 200 ratio 4.26: unknown, not scored for wrong',
                              presentations='base bytes + X75.transform seeds 127127 + 10 b + t, t < 3 (random: base bytes only)', module='experiments/claude_x127_third_holdout.py',
                              module_sha256=U.file_hash('experiments/claude_x127_third_holdout.py')),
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
    import experiments.claude_x125_policy_v7i as Y2
    proto = json.loads(PROTOCOL.read_text())
    assert proto['holdout']['module_sha256'] == U.file_hash('experiments/claude_x127_third_holdout.py'), 'module changed after freezing'
    for side, mod in (('candidate', Y2), ('comparator', X105)):
        assert proto[side]['manifest_sha256'] == U.file_hash(str(mod.MANIFEST))
        for f, hh in json.loads(mod.MANIFEST.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    panel = Path(panel)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    srcs = []
    for b, (bid, fam, k, n, sat, cnf) in enumerate(bases()):
        for t in [None] + (list(range(T)) if fam != 'R' else []):
            c = cnf if t is None else X75.transform(cnf, 127127 + 10 * b + t)
            text = W6.dimacs([list(x) for x in c]).encode()
            sid = f'{bid}_{"base" if t is None else t}'
            (panel / 'src' / f'{sid}.cnf').write_bytes(text)
            srcs.append(dict(id=sid, base=bid, family=fam, k=k, n=n, truth=sat, presentation='base' if t is None else f't{t}',
                             sha256=hashlib.sha256(text).hexdigest(), aliases=[dict(name=bid, group='x127', truth=sat)]))
    (panel / 'sources.json').write_text(json.dumps(srcs, indent=1))
    OUT.mkdir(parents=True, exist_ok=True)

    def pair(t):
        i, s = t
        res = {}                                              # truth withheld from both workers
        for a in (('v7j', 'v7') if i % 2 == 0 else ('v7', 'v7j')):
            res[a] = call_policy('experiments.claude_x125_policy_v7i' if a == 'v7j' else 'experiments.claude_x105_policy_v7', a, panel, s['id'])
        return dict({k: s[k] for k in ('id', 'base', 'family', 'k', 'n', 'truth', 'presentation', 'sha256')}, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(srcs)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], v7j=(r['v7j']['result'], r['v7j']['route'], r['v7j']['cpu']), v7=(r['v7']['result'], r['v7']['route'], r['v7']['cpu']))), flush=True)
    summarize(rows)


def summarize(rows):
    ok = lambda r, a: r[a]['result'] == 'certified'
    # scored after the run: a checked answer that contradicts the generator's truth is wrong
    wrong = lambda r, a: ok(r, a) and r['truth'] is not None and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    plus = sum(ok(r, 'v7j') and not ok(r, 'v7') for r in rows)
    minus = sum(ok(r, 'v7') and not ok(r, 'v7j') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    per_base = {}
    for b in dict.fromkeys(r['base'] for r in rows):
        g = [r for r in rows if r['base'] == b]
        per_base[b] = {a: dict(first=ok(next(r for r in g if r['presentation'] == 'base'), a), all=all(ok(r, a) for r in g),
                               any=any(ok(r, a) for r in g), count=sum(ok(r, a) for r in g)) for a in ('v7j', 'v7')}
    s = dict(n=len(rows), v7j=sum(ok(r, 'v7j') for r in rows), v7=sum(ok(r, 'v7') for r in rows), v7j_only=plus, v7_only=minus, sign_test_p=p,
             union=sum(ok(r, 'v7j') or ok(r, 'v7') for r in rows),
             wrong={a: sum(wrong(r, a) for r in rows) for a in ('v7j', 'v7')}, answer_missing={a: sum(ok(r, a) and r[a].get('answer') is None for r in rows) for a in ('v7j', 'v7')},
             errors_or_rejected={a: sum(r[a]['result'] in ('error', 'rejected', 'wrong') for r in rows) for a in ('v7j', 'v7')},
             timeouts={a: sum(r[a]['result'] == 'timeout' for r in rows) for a in ('v7j', 'v7')},
             first_presentation={a: sum(v[a]['first'] for v in per_base.values()) for a in ('v7j', 'v7')},
             all_presentations={a: sum(v[a]['all'] for v in per_base.values()) for a in ('v7j', 'v7')},
             any_presentation={a: sum(v[a]['any'] for v in per_base.values()) for a in ('v7j', 'v7')},
             bases=len(per_base),
             by_truth={str(t): {a: sum(ok(r, a) for r in rows if r['truth'] is t) for a in ('v7j', 'v7')} | dict(n=sum(r['truth'] is t for r in rows)) for t in (True, False, None)},
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r, a))) for a in ('v7j', 'v7')},
             gains=[r['id'] for r in rows if ok(r, 'v7j') and not ok(r, 'v7')], losses=[r['id'] for r in rows if ok(r, 'v7') and not ok(r, 'v7j')],
             residual=[r['id'] for r in rows if not ok(r, 'v7j') and not ok(r, 'v7')], per_base=per_base)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'per_base'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
