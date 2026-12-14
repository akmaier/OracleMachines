"""X199: where the pigeon routes fail on wphp at n = 64 / 96 (per stage, per encoding, plain vs X75-transformed).

X191: all 12 fresh n = 96 and 9 / 12 fresh n = 64 wphp sources (X75-transformed) are uncertified by v7j and v7jf, while
W6's plain wphp_*_64 are mostly certified; X195: every n = 80 wphp source and commander / order at n = 48 uncertified.
Here v7jf (X125's v7j worker with X191's exact memoizations) runs with its overall clock raised to 60 s (its route
slices unchanged: shape_first 8 s, tree 5 s, construct 5 s, shape 5 s, ...), so the event stream shows every stage's
outcome and CPU and the total CPU a certificate would need.
Inputs: V62.wphp (sinz, totalizer) / V72.wphp (commander, order, bubble, adder), k drawn per encoding (seed
'x199:k:<enc>', from 2..4), n = 48, 64, 96, UNSAT and SAT, plain (the generator's numbering, as W6) and X75-transformed
(seed 'x199:<enc>:<n>:<sat>'); 72 sources, one process each, 3 jobs; certificates re-verified.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x199_wphp_stages run WORK
  python3 -m experiments.claude_x199_wphp_stages one CNF TRUTH OUTDIR NAME   (v7jf worker, 60 s)
Written by Opus (Claude Opus 5.5) for todo.md task X199.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/x199-wphp-stages')
ENCS = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x191_tree_decline as X191
    P.LIMIT = 60
    X191.install()
    P.worker(cnf_path, truth, outdir, name)


def run(work):
    import experiments.claude_aa18_portfolio as AA18
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_x172_transcript_kind as K
    import experiments.claude_x75_class_invariance as X75
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    items = []
    for enc in ENCS:
        gen = V72.wphp if enc in V72.ENC else V62.wphp
        k = random.Random(f'x199:k:{enc}').choice((2, 3, 4))
        for n in (48, 64, 96):
            for sat in (False, True):
                raw = [tuple(c) for c in gen(k, n, sat, enc)]
                for form, cnf in (('plain', raw), ('transformed', X75.transform(raw, f'x199:{enc}:{n}:{sat}'))):
                    sid = f"{enc}{'_sat' if sat else ''}_{k}_{n}_{form}"
                    p = work / 'src' / f'{sid}.cnf'
                    p.write_bytes(K.dimacs([tuple(c) for c in cnf]))
                    items.append(dict(id=sid, enc=enc, k=k, n=n, sat=sat, form=form, path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), clauses=len(cnf)))

    def go(it):
        for q in (work / 'certs').glob(f"{it['id']}.*"):
            q.unlink()
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x199_wphp_stages', 'one', it['path'], 'None', str(work / 'certs'), it['id']],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        fin = next((e for e in ev if 'final' in e), None)
        r = dict(it, result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
                 route=fin.get('route') if fin else None, cpu=fin['cpu'] if fin else None,
                 stages=[(e['attempt'], e.get('result'), e.get('route_cpu'), e.get('stage')) for e in ev if 'attempt' in e])
        if r['result'] == 'certified':
            r['replay'] = AA18.replay(work / 'certs', it['id'])
        return r
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(go, items):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], result=r['result'], route=r['route'], cpu=r['cpu'], stages=r['stages'])), flush=True)
    ok = lambda r: r['result'] == 'certified'
    s = dict(n=len(rows), certified=sum(ok(r) for r in rows), within_10s=sum(ok(r) and r['cpu'] <= 10 for r in rows),
             replay_failures=[r['id'] for r in rows if ok(r) and not str(r.get('replay', '')).endswith('ok')],
             by_form_n={f'{form}/{n}/{"sat" if sat else "unsat"}': dict(n=len(g), certified=sum(ok(r) for r in g), within_10s=sum(ok(r) and r['cpu'] <= 10 for r in g),
                                                                         routes=dict(Counter(r['route'] for r in g if ok(r))))
                        for form in ('plain', 'transformed') for n in (48, 64, 96) for sat in (False, True)
                        for g in [[r for r in rows if r['form'] == form and r['n'] == n and r['sat'] == sat]]},
             table={r['id']: (r['result'], r['route'], r['cpu']) for r in rows})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'table'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
