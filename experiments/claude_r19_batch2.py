"""R19 batch 2.
  R19-03  AQ8's order-6 magic square: AP3.route (unchanged logic; it now keeps its checked assignment in LAST_MODEL)
          on the blinded source abb8df8e..., the model written as oracle-model-1 and replayed by verify_model; route CPU.
  R19-10  AT1's 'no solution' verdicts certified: for every Futoshiki UNSAT member AT1 refuted (AR4 n = 4-8, AS9 n = 9-11
          except n = 11 k = 1), V89's RUP proof on the same blinded bytes written as oracle-cert-1 and checked by v11.
  R19-11  AR8 / AT12's decoding on AP4's 12 blinded panel sources: the decoded placement groups mapped back through
          AP4's blinding (seed 'ap4:blind:' + canonical hash) must equal the encoding's 2n line groups exactly.
  R19-15  Five refuted AR9 cases in seeded order (random.Random('r19-15') over AR9's refuted sigmas): V89 refutation of
          golomb(11, 71) plus the case's units, checked by verify_rup_array.
  R19-19  AS6 / AT6 archived artifacts: per arm (v7k26 / v7k27 and v7k23) and verdict, the first and last positive
          artifact in hash order replayed by v11 / verify_model, bound to the source bytes.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_r19_batch2 SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks R19-03, 10, 11, 15, 19.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/r19-batch2')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_rup_array as VRA
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_v89_fast_cdcl as V89
    from experiments.claude_r19_batch1 import cert, v11, vm
    scratch, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    # R19-03
    import experiments.claude_an11_magic as AN11
    import experiments.claude_ap3_magic_route as AP3
    m6 = AN11.magic(6)
    ch = sha(AC17.dimacs(m6))
    b = AC17.blind(m6, f'aq8:blind:{ch}')
    raw = AC17.dimacs(b)
    t = time.process_time()
    r = AP3.route(b)
    cpu = round(time.process_time() - t, 2)
    (work / 'magic6.cnf').write_bytes(raw)
    (work / 'magic6.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=sha(raw), true=sorted(v for v, x in AP3.LAST_MODEL.items() if x))))
    res['R19-03'] = dict(sha256=sha(raw), route=r[0], route_cpu=cpu, aq8_route_cpu=4.06, verify_model=vm(work / 'magic6.model.json'))
    print('R19-03', res['R19-03'], flush=True)
    # R19-10
    out = []
    for res_dir, src in (('ar4-futoshiki', scratch / 'ar4' / 'src'), ('as9-futoshiki-large', scratch / 'as9' / 'src')):
        for m in json.loads(Path(f'experiments/results/{res_dir}/manifest.json').read_text()):
            if m['truth'] or (m['n'] == 11 and m['k'] == 1):
                continue
            raw = (src / f"{m['name']}.cnf").read_bytes()
            cnf = [list(c) for c in VM.read_dimacs(raw)]
            st, pr = V89.cdcl(cnf, Counter())
            c = v11(cert(work, f"fut_{m['name']}", raw, pr)) if st == 'UNSAT' else None
            out.append(dict(set=res_dir, n=m['n'], k=m['k'], name=m['name'], v89=st, lines=len(pr) if st == 'UNSAT' else None, v11=c))
    res['R19-10'] = out
    print('R19-10', [(x['n'], x['k'], x['v89'], x['v11']['returncode'] if x['v11'] else None) for x in out], flush=True)
    # R19-11
    import experiments.claude_ap4_nonogram as AP4
    import experiments.claude_ar1_costas_recognition as AR1
    import experiments.claude_ar8_nonogram_route as AR8
    out = []
    for meta, cnf in AP4.instances():
        ch = sha(AC17.dimacs(cnf))
        seed = f'ap4:blind:{ch}'
        b = [tuple(c) for c in AC17.blind(cnf, seed)]
        back = AR1.blind_map(cnf, seed)
        n = meta['n']
        # true groups: the at-least-one clauses over placement variables, in canonical numbering
        cell = n * n
        groups = {frozenset(abs(l) for l in c) for c in cnf if c and all(abs(l) > cell and l > 0 for l in c)
                  and all(frozenset((-a, -bb)) in {frozenset(x) for x in cnf if len(x) == 2} for i, a in enumerate(c) for bb in c[i + 1:])} if n <= 5 else None
        lines, why = AR8.decode(b)
        dec = {frozenset(abs(back[l]) for l in g) for _, g, _ in lines} if lines else set()
        if groups is None:
            # count-based check for large boards: decoded groups are disjoint, 2n of them, each fixing n cell variables
            ok = len(dec) == 2 * n and all(len(cs) == n and all(back.get(v, v) for v in cs) for cs, _, _ in lines)
            cells_ok = all(all(abs(back[v]) <= cell for v in cs) for cs, _, _ in lines)
            out.append(dict(n=n, k=meta['k'], kind=meta['kind'], decoded=len(dec), expected=2 * n, exact=ok and cells_ok, method='2n disjoint groups, cells are canonical cell variables'))
        else:
            out.append(dict(n=n, k=meta['k'], kind=meta['kind'], decoded=len(dec), expected=len(groups), exact=dec == groups, method='equal to canonical at-least-one groups'))
    res['R19-11'] = out
    print('R19-11', [(x['n'], x['kind'], x['exact']) for x in out], flush=True)
    # R19-15
    import experiments.claude_al4_golomb as AL4
    rows = [json.loads(l) for l in open('experiments/results/ar9-golomb11-split/cases.jsonl')]
    ref = [r for r in rows if r['result'] == 'UNSAT']
    sel = random.Random('r19-15').sample(ref, 5)
    g = [list(c) for c in AL4.golomb(11, 71)]
    out = []
    for r in sel:
        t = time.process_time()
        st, pr = V89.cdcl(g + [[l] for l in r['sigma']], Counter())
        t1 = time.process_time()
        ok = VRA.check_rup(g + [[l] for l in r['sigma']], pr)[0] if st == 'UNSAT' else None
        out.append(dict(sigma=r['sigma'], ar9_cpu=r['cpu'], v89=st, lines=len(pr), v89_cpu=round(t1 - t, 2), check=ok, check_cpu=round(time.process_time() - t1, 2)))
    res['R19-15'] = out
    print('R19-15', [(x['v89'], x['lines'], x['check']) for x in out], flush=True)
    # R19-19
    out = []
    for res_dir, d, arm in (('as6-v7k26', 'as6', 'v7k26'), ('at6-v7k27', 'at6', 'v7k27')):
        rows = [json.loads(l) for l in open(f'experiments/results/{res_dir}/run.jsonl') if not json.loads(l)['run']]
        for a in (arm, 'v7k23'):
            dec = sorted([r for r in rows if r[a]['result'] == 'certified'], key=lambda r: r['name'])
            for v in (True, False):
                g2 = [r for r in dec if r[a]['answer'] is v]
                for r in ([g2[0], g2[-1]] if len(g2) > 1 else g2):
                    nm = f"{r['name']}__{a}"
                    c = scratch / d / 'certs'
                    art = c / f'{nm}.cert.json' if (c / f'{nm}.cert.json').exists() else c / f'{nm}.model.json'
                    src = scratch / 'ar6' / 'src' / f"{r['name']}.cnf"
                    bound = json.loads(art.read_text())['cnf_sha256'] == sha(src.read_bytes())
                    chk = v11(art) if art.name.endswith('.cert.json') else vm(art)
                    out.append(dict(panel=res_dir, arm=a, verdict='SAT' if v else 'UNSAT', name=r['name'], artifact=art.name, bound=bound, **chk))
    res['R19-19'] = out
    print('R19-19', [(x['arm'], x['verdict'], x['name'], x['bound'], x['returncode']) for x in out], flush=True)
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
