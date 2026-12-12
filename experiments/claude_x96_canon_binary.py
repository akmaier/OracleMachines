"""X96: X87's canonical hole order + X90's binary-value lemmas on renamed, shuffled adders (test on untouched inputs, after X87 / X90 / X92).

X92: full renamings (variable permutation, sign flips, clause shuffle) split
W116's shape classes into one per hole; X87 restores them; X90 certifies
adders blind. Inputs: W94's 24 adder sources and W6's 12 UNSAT wphp_adder
sources, each with X75's transform at seeds 96096 + i, i < T (untouched
bytes), plus the untransformed sources.
Arms, cold, RLIMIT_CPU = 10 s, 2 jobs:
  canon    X87's order patched into X60.holes_of, then X90's construct
  plain    X90's construct alone (as X90; source order)
  canon98  canon with X98's batch recovery in place of W116's recover (added
           after a smoke check: transformed adder_k2_16 / adder_k3_16 decline
           with W116's `no home` in both canon and plain)
Every certificate is checked by verifier/verify_certificate_v4.py. The
worker reports the order / construct / verify CPU split and the class count.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x96_canon_binary W6DIR W94DIR WORKDIR
  python3 -m experiments.claude_x96_canon_binary one ARM CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X96.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x96-canon-binary')
T = 5


def worker(arm, cnf_path, outdir):
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x87_fast_canon as X87
    import experiments.claude_x90_binary_fallback as X90
    import verify_certificate_v4 as V4
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    order_cpu = [0.0]
    if arm == 'canon98':
        import experiments.claude_w116_tree_recognition as W116
        import experiments.claude_x98_batch_recovery as X98
        W116.recover = X98.recover
    if arm in ('canon', 'canon98'):
        base = X60.holes_of
        stats, known = Counter(), set()

        def holes_of(c):
            fam, holes = base(c)
            t0 = time.process_time()
            out = [dict(zip(('lits', 'local'), X87.order_hole(x['lits'], x['local'], stats, known))) for x in holes]
            order_cpu[0] += time.process_time() - t0
            say(step='order', step_cpu=round(time.process_time() - t0, 3), holes=len(holes), known_hits=stats['known_hits'])
            return fam, out
        X60.holes_of = holes_of
    t0 = time.process_time()
    cert, info = X90.construct(cnf)
    say(step='construct', step_cpu=round(time.process_time() - t0, 3), order_cpu=round(order_cpu[0], 3),
        **{k: v for k, v in info.items() if k != 'stats'})
    if cert is None:
        say(final='declined', stage=info.get('stage'), reason=info.get('reason'))
        return
    name = Path(cnf_path).stem + f'__x96{arm}'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p = Path(outdir) / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
    t0 = time.process_time()
    ok, why = V4.verify(p)
    say(step='verify', verified=ok, reason=why, step_cpu=round(time.process_time() - t0, 3))
    say(final='certified' if ok else 'rejected', proof_lines=info.get('proof_lines'))
    p.unlink()
    (Path(outdir) / f'{name}.cnf').unlink()


def call(arm, cnf_path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x96_canon_binary', 'one', arm, str(cnf_path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    con = next((e for e in ev if e.get('step') == 'construct'), {})
    ver = next((e for e in ev if e.get('step') == 'verify'), {})
    od = [e for e in ev if e.get('step') == 'order']
    res = dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
               cpu=fin['cpu'] if fin else 10.0, stage=con.get('stage'), reason=con.get('reason') or ver.get('reason'),
               classes=con.get('classes'), lines=con.get('proof_lines'), construct_cpu=con.get('step_cpu'),
               order_cpu=con.get('order_cpu') if con else (od[-1]['step_cpu'] if od else None), verify_cpu=ver.get('step_cpu'),
               last_step=ev[-1].get('step') if ev else None)
    if res['result'] == 'error':
        res['stderr'] = pr.stderr[-300:]
    return res


def main(w6, w94, work):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x75_class_invariance as X75
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    items = []
    for panel, d, keep in (('w6', w6, lambda n: n.startswith('wphp_adder_') and '_sat_' not in n), ('w94', w94, lambda n: 'adder' in n)):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            name = (s.get('aliases') or [{}])[0].get('name', '')
            if not keep(name):
                continue
            path = Path(d) / 'src' / f"{s['id']}.cnf"
            base = dict(panel=panel, id=s['id'], name=name, truth=s.get('truth'))
            items.append(dict(base, seed=None, path=str(path), sha256=s['sha256']))
            cnf = [tuple(c) for c in VM.read_dimacs(path.read_bytes())]
            for i in range(T):
                t = X75.transform(cnf, 96096 + i)
                text = W6.dimacs([list(c) for c in t]).encode()
                p = work / 'src' / f"{panel}_{s['id']}_{96096 + i}.cnf"
                p.write_bytes(text)
                items.append(dict(base, seed=96096 + i, path=str(p), sha256=hashlib.sha256(text).hexdigest()))

    def one(t):
        i, it = t
        arms = ('canon98', 'canon', 'plain') if i % 2 == 0 else ('plain', 'canon', 'canon98')
        res = {a: call(a, it['path'], work / 'certs') for a in arms}
        return dict({k: v for k, v in it.items() if k != 'path'}, **res)
    rows = []
    with ThreadPoolExecutor(2) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, enumerate(items)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(name=r['name'], seed=r['seed'], canon98=(r['canon98']['result'], r['canon98']['classes'], r['canon98']['cpu']), canon=(r['canon']['result'], r['canon']['classes'], r['canon']['cpu'], r['canon']['order_cpu']),
                                  plain=(r['plain']['result'], r['plain']['classes'], r['plain']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for part, g in (('untransformed', [r for r in rows if r['seed'] is None]), ('transformed', [r for r in rows if r['seed'] is not None])):
        s[part] = dict(n=len(g), **{a: sum(ok(r, a) for r in g) for a in ('canon98', 'canon', 'plain')},
                       rejected=sum(r[a]['result'] == 'rejected' for r in g for a in ('canon98', 'canon', 'plain')),
                       wrong=sum(ok(r, a) and r['truth'] is True for r in g for a in ('canon98', 'canon', 'plain')),
                       **{f'{a}_results': dict(Counter(r[a]['result'] if r[a]['result'] != 'declined' else f"declined:{r[a]['stage']}:{r[a]['reason']}"
                                                         for r in g)) for a in ('canon98', 'canon', 'plain')},
                       canon98_classes=dict(Counter(r['canon98']['classes'] for r in g if ok(r, 'canon98'))),
                       canon98_by_name={n: sum(ok(r, 'canon98') for r in g if r['name'] == n) for n in sorted({r['name'] for r in g})})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(*sys.argv[1:4])
