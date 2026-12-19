"""U19-05: complete the Golomb m = 11, L = 71 split (AR9 depth 10: 1,014 refuted; T19-11 depth 16: 639 refuted; one
sub-case capped: positions 1-16 unmarked) and check it as one certificate.
  split3   the capped sub-case split on positions 17-22 (64 cases), V89 per case, 600 s cap; seeded order.
  build    every leaf of the split tree (sep = mark variables of positions 1..22 in order; a leaf assigns a prefix of it)
           refuted again by V89 (source + leaf units), proof hinted by AN6.hint_fast against source + units, written as
           verifier v18's 'oracle-cert-18' kind 'split_tree_hinted' (NAME.cnf beside it), then checked by
           verifier/verify_certificate_v18.py in a separate process.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_05_golomb_tree split3 | build WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-05.
"""
from collections import Counter
from itertools import product
import json
import os
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/u19-05-golomb-tree')


def split3():
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    pre = [-(p + 1) for p in range(1, 17)]
    subs = [[v if b else -v for v, b in zip([p + 1 for p in range(17, 23)], bits)] for bits in product((0, 1), repeat=6)]
    random.Random('u19-05').shuffle(subs)
    g = [list(c) for c in AL4.golomb(11, 71)]
    log = (OUT / 'split3.jsonl').open('w')
    for s3 in subs:
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl(g + [[l] for l in pre + s3], Counter()), 600.0)
        except V93.Slice:
            r = None
        row = dict(prefix=pre, sub=s3, result=r[0] if r else 'capped', cpu=round(time.process_time() - t, 2))
        log.write(json.dumps(row) + '\n')
        log.flush()
        print(json.dumps(row), flush=True)


def leaves():
    """the split tree's leaves as sigma prefixes over sep = variables 2..23 (positions 1..22), in sep order."""
    ar9 = [json.loads(l) for l in open('experiments/results/ar9-golomb11-split/cases.jsonl')]
    t11 = [json.loads(l) for l in open('experiments/results/t19-11-golomb-subsplit/subcases.jsonl')]
    s3 = [json.loads(l) for l in open(OUT / 'split3.jsonl')]
    out = [r['sigma'] for r in ar9 if r['result'] == 'UNSAT']
    out += [r['case'] + r['sub'] for r in t11 if r['result'] == 'UNSAT']
    out += [r['prefix'] + r['sub'] for r in s3 if r['result'] == 'UNSAT']
    open_ = [r for r in s3 if r['result'] != 'UNSAT'] + [r for r in t11 if r['result'] not in ('UNSAT',) and r['case'] + r['sub'] != [-(p + 1) for p in range(1, 17)]]
    return out, open_


def build(work):
    import hashlib
    import subprocess
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_v89_fast_cdcl as V89
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    lv, open_ = leaves()
    if open_:
        raise SystemExit(f'split not complete: {len(open_)} open leaves')
    sep = [p + 1 for p in range(1, 23)]
    g = [tuple(c) for c in AL4.golomb(11, 71)]
    raw = AC17.dimacs(g)
    (work / 'golomb11.cnf').write_bytes(raw)
    t0 = time.process_time()
    stats = dict(leaves=len(lv), depth=dict(Counter(len(s) for s in lv)), lines=0, v89_cpu=0.0, hint_cpu=0.0, largest=0)
    with open(work / 'cases.jsonl', 'w') as f:
        for k, sigma in enumerate(lv):
            cl = g + [(l,) for l in sigma]
            t = time.process_time()
            st, pr = V89.cdcl([list(c) for c in cl], Counter())
            assert st == 'UNSAT', sigma
            t1 = time.process_time()
            hp = AN6.hint_fast(cl, [], pr)
            stats['v89_cpu'] += t1 - t
            stats['hint_cpu'] += time.process_time() - t1
            stats['lines'] += len(pr)
            stats['largest'] = max(stats['largest'], len(pr))
            f.write(json.dumps(dict(sigma=sigma, proof=hp)) + '\n')
            if k % 100 == 0:
                print(json.dumps(dict(done=k, lines=stats['lines'], cpu=round(time.process_time() - t0))), flush=True)
    with open(work / 'golomb11.cert.json', 'w') as f:          # streamed: one case per line of cases.jsonl
        f.write(json.dumps(dict(format='oracle-cert-18', kind='split_tree_hinted', cnf_sha256=hashlib.sha256(raw).hexdigest(), sep=sep))[:-1])
        f.write(', "cases": [')
        for i, line in enumerate(open(work / 'cases.jsonl')):
            f.write((', ' if i else '') + line.strip())
        f.write(']}')
    stats.update(v89_cpu=round(stats['v89_cpu'], 1), hint_cpu=round(stats['hint_cpu'], 1), build_cpu=round(time.process_time() - t0, 1),
                 cert_bytes=(work / 'golomb11.cert.json').stat().st_size)
    print(json.dumps(stats), flush=True)
    pr = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v18.py', str(work / 'golomb11.cert.json')], capture_output=True, text=True)
    stats['v18'] = dict(returncode=pr.returncode, output=pr.stdout.strip()[-200:], time=[l.strip() for l in pr.stderr.splitlines() if 'user' in l or 'maximum resident' in l])
    (OUT / 'build.json').write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats))


if __name__ == '__main__':
    split3() if sys.argv[1] == 'split3' else build(sys.argv[2])
