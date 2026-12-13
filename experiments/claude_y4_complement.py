"""Y4: name the efficient union's complement on W6 (December 12 review; X16).

Inputs: the 46 W6 sources v7 (X105) did not certify (25 SAT, 21 UNSAT; X105 run.jsonl, panel w6). Each source is run
through standalone arms, each its own cold process with RLIMIT_CPU = 10 s for the whole arm (parse, search,
certificate, check):
  cdcl     V89 CDCL on the whole CNF; a model (verify_model) or a RUP refutation (oracle-cert-1 kind 'rup',
           verify_certificate)
  tree     W116 tree recognition (with X98's batch recovery) + gadget lemmas, verify_certificate_v4
  binary   X90 binary-value adder lemmas (with X98's recovery), verify_certificate_v4
  shape    X73's tree-counter shape classes, verify_certificate_v4
  pair     X53 pair-first (seed 'pair', then 'any') with the whole 10 s, verify_model
  hole     X88's hole-guided model, verify_model
  ref      reference without the 10 s clock: V89 CDCL in a child process with a 120 s wall cap; a found model or
           refutation is written and checked like cdcl's (the "checked witness / proof where available")
Classification per source (from the arms' last reported step):
  certificate cost   a structural arm built a certificate but the clock ran out in writing / checking it
  recognition        every structural arm (tree, binary, shape, hole) declined at its structure / recognition step
  search timeout     otherwise (a structural or the CDCL arm ran out of clock inside its search)
  standalone arm certifies in 10 s   checked first: some single arm certifies within its own 10 s, so v7 missed it
                     only by splitting one clock across its steps (added after the run, recomputed from run.jsonl)
X53's pair-first raises on inputs without a pigeon family (random.sample on a too-small population; v7 only calls it
behind its sat-shape gate), so the pair arm's 'error' is counted as a precondition decline.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_y4_complement W6DIR WORKDIR
  python3 -m experiments.claude_y4_complement one ARM CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task Y4.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/y4-complement')
ARMS = ('cdcl', 'tree', 'binary', 'shape', 'pair', 'hole')
STRUCT = ('tree', 'binary', 'shape', 'hole')


def worker(arm, cnf_path, outdir):
    import random
    import resource
    import time
    if arm != 'ref':
        resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_certificate_v4 as V4
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    out = Path(outdir)
    name = Path(cnf_path).stem + f'__{arm}'
    say(step='parsed', clauses=len(cnf))

    def model_out(model):
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        nv = max(abs(l) for c in cnf for l in c)
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v in range(1, nv + 1) if model.get(v)))))
        say(step='check')
        ok, why = VM.verify(p)
        say(final='certified' if ok else 'rejected', answer=True, reason=why, bytes=p.stat().st_size)

    def cert_out(cert, v4=True, proof=None):
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        if proof is not None:
            (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in proof))
            cert = dict(kind='rup', proof=f'{name}.rup')
        p.write_text(json.dumps(dict(format='oracle-cert-4' if v4 else 'oracle-cert-1', cnf_sha256=h, **cert)))
        say(step='check', lines=len(proof) if proof is not None else None)
        ok, why = (V4.verify(p) if v4 else VC.verify(p))
        say(final='certified' if ok else 'rejected', answer=False, reason=why, bytes=p.stat().st_size)

    if arm in ('cdcl', 'ref'):
        import experiments.claude_v89_fast_cdcl as V89
        st, res = V89.cdcl(cnf, Counter())
        say(step='built', status=st)
        if st == 'SAT':
            model_out(res)
        elif st == 'UNSAT':
            cert_out(None, v4=False, proof=[list(c) for c in res])
        return
    if arm in ('tree', 'binary', 'shape'):
        import experiments.claude_w116_tree_recognition as W116
        import experiments.claude_x98_batch_recovery as X98
        W116.recover = X98.recover
        if arm == 'tree':
            cert, info = W116.construct(cnf)
        elif arm == 'binary':
            import experiments.claude_x90_binary_fallback as X90
            cert, info = X90.construct(cnf)
        else:
            import experiments.claude_x73_counter_choice as X73
            cert, info = X73.construct(cnf, 'tree')
        if cert is None:
            say(final='declined', stage=info.get('stage'), reason=info.get('reason'))
            return
        say(step='built', lines=info.get('proof_lines'))
        cert_out(cert)
        return
    if arm == 'pair':
        import experiments.claude_x53_pair_first_revise as X53
        for mode in ('pair', 'any'):
            X53.SEED_MODE = mode
            model = X53.solve(cnf, Counter(), random.Random(57))
            if model is not None:
                say(step='built', mode=mode)
                model_out(model)
                return
        say(final='declined', stage='no model')
        return
    if arm == 'hole':
        import experiments.claude_v89_fast_cdcl as V89
        import experiments.claude_x60_shape_classes as X60
        import experiments.claude_x88_counter_model as X88
        fam, holes = X60.holes_of(cnf)
        if len(fam) < 2 or len(holes) < 2:
            say(final='declined', stage='structure')
            return
        by, cap = {}, []
        for x in holes:
            key = V4.canon_signed(x['lits'], x['local'])
            if key not in by:
                by[key] = X88.capacity(x['lits'], x['local'], VC)
            cap.append(by[key])
        got = X88.place([list(q) for q in fam], holes, cap) if min(cap) >= 1 else None
        if got is None:
            say(final='declined', stage='no placement')
            return
        chosen = {l for _, l in got}
        st, model = V89.cdcl(cnf + [(l,) if l in chosen else (-l,) for x in holes for l in x['lits']], Counter())
        if st != 'SAT':
            say(final='declined', stage='completion')
            return
        say(step='built')
        model_out(model)
        return
    raise SystemExit(f'unknown arm {arm}')


def call(arm, cnf_path, d):
    try:
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_y4_complement', 'one', arm, str(cnf_path), str(d)],
                            capture_output=True, text=True, timeout=120 if arm == 'ref' else None)
        stdout, rc = pr.stdout, pr.returncode
    except subprocess.TimeoutExpired as e:
        stdout, rc = (e.stdout or b'').decode() if isinstance(e.stdout, bytes) else (e.stdout or ''), -9
    ev = [json.loads(l) for l in stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    last = [e.get('step') for e in ev if 'step' in e]
    res = dict(result=fin['final'] if fin else ('timeout' if rc in (-24, -9, 152, 137) else 'error'), answer=(fin or {}).get('answer'),
               stage=(fin or {}).get('stage'), reason=(fin or {}).get('reason'), cpu=(fin or {}).get('cpu', 10.0 if arm != 'ref' else None),
               last_step=last[-1] if last else None, lines=next((e.get('lines') for e in ev if e.get('step') in ('built', 'check') and e.get('lines')), None),
               bytes=(fin or {}).get('bytes'))
    return res


def classify(r):
    if any(r[a]['result'] == 'certified' for a in ARMS):
        return 'standalone arm certifies in 10 s'     # v7 missed it by splitting its one clock across steps
    if any(r[a]['result'] == 'timeout' and r[a]['last_step'] in ('built', 'check') for a in STRUCT):
        return 'certificate cost'
    if all(r[a]['result'] == 'declined' for a in STRUCT):
        return 'recognition'
    return 'search timeout'


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'out').mkdir(parents=True, exist_ok=True)
    src = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    todo = [json.loads(l) for l in open('experiments/results/x105-policy-v7/run.jsonl')]
    todo = [r for r in todo if r['panel'] == 'w6' and r['x105']['result'] != 'certified']

    def one(r):
        p = Path(w6) / 'src' / f"{r['id']}.cnf"
        row = dict(id=r['id'], name=(src[r['id']].get('aliases') or [{}])[0].get('name'), truth=r['truth'],
                   sha256=hashlib.sha256(p.read_bytes()).hexdigest(), v7=r['x105'])
        for a in ARMS + ('ref',):
            row[a] = call(a, p, work / 'out')
        row['class'] = classify(row)
        row['wrong'] = [a for a in ARMS + ('ref',) if row[a]['result'] == 'certified' and row[a]['answer'] is not None and row[a]['answer'] != row['truth']]
        print(json.dumps(dict(name=row['name'], truth=row['truth'], cls=row['class'], **{a: row[a]['result'] for a in ARMS + ('ref',)})), flush=True)
        return row
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(one, todo):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
    summarize(rows)


def summarize(rows):
    for r in rows:
        r['class'] = classify(r)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(n=len(rows), by_truth=dict(Counter(r['truth'] for r in rows)),
             certified_by_arm={a: sum(ok(r, a) for r in rows) for a in ARMS + ('ref',)},
             union_10s=sum(any(ok(r, a) for a in ARMS) for r in rows),
             classes={f"{'SAT' if t else 'UNSAT'} | {c}": n for (t, c), n in Counter((r['truth'], r['class']) for r in rows).items()},
             wrong=sum(bool(r['wrong']) for r in rows),
             ref_witnesses=[(r['name'], r['ref']['answer'], r['ref']['cpu']) for r in rows if ok(r, 'ref')],
             arm_certified_names={a: [r['name'] for r in rows if ok(r, a)] for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    elif sys.argv[1] == 'summarize':
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
    else:
        main(*sys.argv[1:3])
