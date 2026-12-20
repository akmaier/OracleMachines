"""K20-02: rebuild U19-05's full Golomb m = 11, L = 71 split tree with Z20-15's cdcl_hinted (hints from V89's own conflict
analysis) instead of V89 + AN6.hint_fast, and check it with verifier v25. FROZEN HERE BEFORE THE RUN.
Leaves: U19-05's (experiments.claude_u19_05_golomb_tree.leaves(), same order); per leaf cdcl_hinted on AL4.golomb(11, 71)
+ sigma units, written as one v25 case line {"sigma": ..., "proof": [[clause, hints], ...]}; certificate oracle-cert-25
split_tree_hinted_stream (sep = positions 2..23 as U19-05). Recorded: leaves, lines, build CPU, file size; v25 verdict /
user CPU / max RSS (/usr/bin/time -l). Identity with U19-05: total proof lines equal to U19-05's recorded total, and for
20 seeded leaves the proof clauses equal U19-05's stored case line (SCRATCH/u1905/cases.jsonl, read line by line).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_02_golomb11_hinted SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task K20-02.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/k20-02-golomb11-hinted')


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_u19_05_golomb_tree as U05
    import experiments.claude_z20_15_v89_hints as Z15
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    lv, open_ = U05.leaves()
    assert not open_
    g = [tuple(c) for c in AL4.golomb(11, 71)]
    raw = AC17.dimacs(g)
    (work / 'golomb11.cnf').write_bytes(raw)
    sep = [p + 1 for p in range(1, 23)]
    t0 = time.process_time()
    st = dict(leaves=len(lv), lines=0, largest=0)
    per = []
    with open(work / 'golomb11.cases.jsonl', 'w') as f:
        for k, sigma in enumerate(lv):
            cl = g + [(l,) for l in sigma]
            s, hp = Z15.cdcl_hinted([list(c) for c in cl], Counter())
            assert s == 'UNSAT', sigma
            st['lines'] += len(hp)
            st['largest'] = max(st['largest'], len(hp))
            per.append(len(hp))
            f.write(json.dumps(dict(sigma=sigma, proof=hp)) + '\n')
            if k % 200 == 0:
                print(json.dumps(dict(done=k, lines=st['lines'], cpu=round(time.process_time() - t0))), flush=True)
    st['build_cpu'] = round(time.process_time() - t0, 1)
    st['bytes'] = (work / 'golomb11.cases.jsonl').stat().st_size
    (work / 'golomb11.cert.json').write_text(json.dumps(dict(format='oracle-cert-25', kind='split_tree_hinted_stream', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                             sep=sep, cases_file='golomb11.cases.jsonl')))
    print(json.dumps(st), flush=True)
    old = Path(scratch) / 'u1905' / 'cases.jsonl'
    pick = set(random.Random('k20-02').sample(range(len(lv)), 20))
    same = {}
    if old.exists():
        with open(old) as fo, open(work / 'golomb11.cases.jsonl') as fn:
            for k, (a, b) in enumerate(zip(fo, fn)):
                if k in pick:
                    x, y = json.loads(a), json.loads(b)
                    same[k] = x['sigma'] == y['sigma'] and [c for c, _ in x['proof']] == [c for c, _ in y['proof']]
    st['sample_identical'] = dict(checked=len(same), identical=sum(same.values()))
    pr = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v25.py', str(work / 'golomb11.cert.json')], capture_output=True, text=True)
    info = json.loads(pr.stdout.strip().splitlines()[-1]) if pr.stdout.strip() else {}
    tl = next((x for x in pr.stderr.splitlines() if 'real' in x and 'user' in x), '').replace(',', '.').split()
    rss = next((int(x.split()[0]) for x in pr.stderr.splitlines() if 'maximum resident set size' in x), None)
    st['v25'] = dict(verified=info.get('verified'), reason=info.get('reason'), real=tl and float(tl[0]), user=tl and float(tl[2]),
                     max_rss_mb=rss and round(rss / 2 ** 20), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(dict(st, per_leaf_lines=per), indent=1))
    print(json.dumps(st, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
