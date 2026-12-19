"""D17-P12-C: witness replay for ac14-mixed-ablation. AC14's arms decided in-process and kept no files; its 'generic'
arm (V89 CDCL) is reproduced for the first and last presentation in hash order per verdict (hashes as D17-10 rebuilds
them), the model / RUP proof written beside the original bytes and checked by verify_model / v11 in a separate
process.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_p12c_ac14 WORK
Written by Opus (Claude Opus 5.5) for todo.md task D17-P12 (column C).
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/d17-p12c-ac14')


def main(work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ac4_mixed_eval as E
    import experiments.claude_v89_fast_cdcl as V89
    from experiments.claude_r19_batch1 import cert, v11, vm
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    src = [json.loads(l) for l in open('experiments/results/ac4-mixed-chain/run.jsonl')]
    rows = [json.loads(l) for l in open('experiments/results/ac14-mixed-ablation/run.jsonl')]
    items = []
    for k, (r, a) in enumerate(zip(src, rows)):
        s, t, pat, tag, pres, ctl = r['s'], r['t'], r['pattern'], r['tag'], r['pres'], r['control']
        St, Ru, Rs = E.end_sets(s, t)
        kw = {}
        if ctl == 'rotated':
            kw['rotate_at'] = t // 2
        elif ctl == 'missing':
            kw['drop'] = (t // 2 + 1, f'ac4:drop:{s}:{t}:{tag}')
        cnf, _, _ = M.mixed(s, t, pat, Ru if tag == 'unsat' else Rs, **kw)
        x = cnf if pres == 'canonical' else AB3.signed_perm(cnf, f'ac4:perm:{s}:{t}:{pat}:{tag}:{ctl}')
        raw = AC17.dimacs(x)
        items.append(dict(k=k, verdict=a['generic']['result'], raw=raw, sha=hashlib.sha256(raw).hexdigest(), cnf=x))
    out = []
    for v in ('SAT', 'UNSAT'):
        g = sorted((i for i in items if i['verdict'] == v), key=lambda i: i['sha'])
        for i in (g[0], g[-1]):
            st, ev = V89.cdcl([list(c) for c in i['cnf']], Counter())
            nm = f"ac14_{i['k']}"
            if st == 'SAT':
                (work / f'{nm}.cnf').write_bytes(i['raw'])
                (work / f'{nm}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=i['sha'], true=sorted(x for x, b in ev.items() if b))))
                chk = vm(work / f'{nm}.model.json')
            else:
                chk = v11(cert(work, nm, i['raw'], ev))
            out.append(dict(row=i['k'], sha256=i['sha'], recorded=v, reproduced=st, **chk))
            print(json.dumps(out[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
