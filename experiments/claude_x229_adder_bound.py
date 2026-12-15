"""X229: where the adder route leaves the 10 s clock as s grows (growing-family bound).

X227 / X228: v7k16's adder route (X198 recognition sliced at clauses / 2,500 in [1, 4] s, X150's certificate, checked in
process) certifies ripple / CLA UNSAT at s = 9 / 10, t = 80 in 7.8-9.6 s, all SAT chains in 2-4 s, and no carry-select
UNSAT chain at s = 9 / 10.
Here, for ripple / CLA / carry-select, s = 7, 8, 10, 12, 14, t = 72 / 120 / 200 (skipped where
2^s leaves fewer than 3 unreachable values: s = 7, t = 200), UNSAT and SAT (built as X225 / X228's
panels build them: R = the reachable set of the chain plus 3 extra values, SAT = one reachable value removed), plain and
X154-renamed, each step timed alone in a fresh process: the parse (verify_model.read_dimacs, X225's fast reader), X198's
recognition (60 s slice), X150.decide (60 s slice), writing the certificate in the input's literals as v7k16 does, and
the in-process check (verify_certificate.verify for RUP / verify_model.verify for models, 120 s slice). Reported: per
config the step CPUs, clause count, certificate lines, v7k16's slice for that size and whether recognition fits it, and
the parse + recognition + decide + check sum against the 10 s clock.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x229_adder_bound run WORK
Written by Opus (Claude Opus 5.5) for todo.md task X229.
"""
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x229-adder-bound')
KINDS = ('ripple', 'cla', 'csel')
SS = (7, 8, 10, 12, 14)
TS = (72, 120, 200)


def build(kind, s, t, tag, form):
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_x154_blind_adder as X154
    import experiments.claude_x162_other_adders as X162
    St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)})
    rr = random.Random(f'x229:adder:{s}:{t}')
    Ru = sorted(set(St) | set(rr.sample([v for v in range(2 ** s) if v not in St], 3)))
    Rs = sorted(set(Ru) - {St[rr.randrange(len(St))]})
    R = Ru if tag == 'unsat' else Rs
    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
    return orig if form == 'plain' else X154.rename(orig, f'x229:adder:{kind}:{s}:{t}:{tag}')


def one(cfg):
    kind, s, t, tag, form, work = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_x225_v7k15 as X225
    X225.install()
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x150_adder_route as X150
    import experiments.claude_x162_other_adders as X162
    import experiments.claude_x198_local_probing as X198
    import experiments.claude_x227_v7k16 as X227
    import verify_certificate as VC
    import verify_model as VM
    row = dict(kind=kind, s=s, t=t, tag=tag, form=form)
    cnf0 = build(kind, s, t, tag, form)
    nv = max(abs(l) for c in cnf0 for l in c)
    raw = (f'p cnf {nv} {len(cnf0)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf0)).encode()
    h = hashlib.sha256(raw).hexdigest()
    name = f'{kind}_{s}_{t}_{tag}_{form}'
    out = Path(work)
    (out / f'{name}.cnf').write_bytes(raw)
    row.update(clauses=len(cnf0), sha256=h, v7k16_slice=X227.adder_slice(len(cnf0)))

    def timed(f, cap):
        t0 = time.process_time()
        try:
            v = V93.run_slice(f, cap)
        except (V93.Slice, TimeoutError):
            v = 'slice'
        return v, round(time.process_time() - t0, 3)
    parsed, row['parse'] = timed(lambda: [tuple(c) for c in VM.read_dimacs(raw)], 60)
    rec, row['recognize'] = timed(lambda: X198.recover_x198(parsed), 60)
    row['recognized'] = 'slice' if rec == 'slice' else rec is not None
    row['fits_v7k16_slice'] = rec not in (None, 'slice') and row['recognize'] <= row['v7k16_slice']
    if rec in (None, 'slice'):
        return row
    s_, t_, R, lit = rec
    dec, row['decide'] = timed(lambda: X150.decide(s_, t_, R), 60)
    if dec == 'slice':
        row['verdict'] = 'slice'
        return row
    verdict, cert, _ = dec
    row['verdict'] = verdict
    x = lambda j, b: j * s_ + b + 1
    cv = lambda j: (t_ + 1) * s_ + j
    key = {x(j, b): ('x', j, b) for j in range(t_ + 1) for b in range(s_)} | {cv(j): ('c', j) for j in range(1, t_ + 1)}
    t0 = time.process_time()
    if verdict == 'SAT':
        A = {}
        for v, b in cert.items():
            if v in key and key[v] in lit:
                L = lit[key[v]]
                A[abs(L)] = b == (L > 0)
        val = X162.Prop(parsed).run(A) or {}
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in val.items() if b))))
        check = lambda: VM.verify(p)
        row['lines'] = 0
    else:
        lines = [[lit[key[abs(l)]] * (1 if l > 0 else -1) for l in ln] for ln in cert]
        (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
        check = lambda: VC.verify(p)
        row['lines'] = len(lines)
    row['write'] = round(time.process_time() - t0, 3)
    res, row['check'] = timed(check, 120)
    row['checked'] = 'slice' if res == 'slice' else bool(res[0])
    row['reason'] = None if res == 'slice' else res[1]
    row['wrong'] = row['checked'] is True and (verdict == 'SAT') != (tag == 'sat')
    row['sum'] = round(row['parse'] + row['recognize'] + row['decide'] + row['write'] + row['check'], 3)
    for q in out.glob(f'{name}.*'):
        q.unlink()
    return row


def run(work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    cfgs = [(k, s, t, tag, form, work) for s in SS for t in TS for k in KINDS for tag in ('unsat', 'sat') for form in ('plain', 'renamed')
            if 2 ** s - min(t + 1, 2 ** s) >= 3]
    rows = []
    with Pool(3, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, cfgs):
            rows.append(r)
            print(json.dumps(r), flush=True)
    key = lambda r: (KINDS.index(r['kind']), r['s'], r['t'], r['tag'], r['form'])
    rows.sort(key=key)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    fits = lambda r: r.get('checked') is True and r['sum'] <= 10
    first_out = {}
    for k in KINDS:
        for t in TS:
            for tag in ('unsat', 'sat'):
                for form in ('plain', 'renamed'):
                    rs = sorted((r for r in rows if (r['kind'], r['t'], r['tag'], r['form']) == (k, t, tag, form)), key=lambda r: r['s'])
                    bad = [r for r in rs if not fits(r)]
                    first_out[f'{k}_{t}_{tag}_{form}'] = None if not bad else dict(
                        s=bad[0]['s'], step='recognize' if bad[0]['recognized'] is not True else 'decide' if bad[0].get('verdict') in (None, 'slice')
                        else 'check' if bad[0].get('checked') is not True else 'sum', sum=bad[0].get('sum'))
    s = dict(configs=len(rows), checked=sum(r.get('checked') is True for r in rows), wrong=sum(bool(r.get('wrong')) for r in rows),
             rejected=[(r['kind'], r['s'], r['t'], r['tag'], r['form'], r.get('reason')) for r in rows if r.get('checked') is False],
             not_recognized=[(r['kind'], r['s'], r['t'], r['tag'], r['form'], r['recognized']) for r in rows if r['recognized'] is not True],
             recognize_over_v7k16_slice=[(r['kind'], r['s'], r['t'], r['tag'], r['form'], r['recognize'], r['v7k16_slice']) for r in rows
                                         if r['recognized'] is True and not r['fits_v7k16_slice']],
             first_s_out_of_clock=first_out)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        print(json.dumps(one((sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6], sys.argv[7]))))
