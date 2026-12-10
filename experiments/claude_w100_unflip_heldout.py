"""W100: un-flip certification on the held-out sources W31's cold union left open.

W31 (V85 cold union) left 92 of W24's 380 held-out sources open (W10 61,
W14 19, W23 12). Here W98's cold worker (fresh process, RLIMIT_CPU = 10 s:
orient with W52, else W84's pigeon-first orientation; V74's capacity
certificate on the oriented copy; un-flip; standalone verification on the
source's original bytes) is run on each open UNSAT source, once with W52
first and once with pigeon-first first. SAT sources are skipped (a model
is not a capacity certificate); their count is reported.

Run from the repository root: python3 -m experiments.claude_w100_unflip_heldout W24WORKDIR [JOBS]
  (W101: ... W6WORKDIR 4 w6 -- W31's open sources of W6's panel)
Written by Opus (Claude Opus 5.5) for todo.md task W100.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/w100-unflip-heldout')


def attempt(wd, sid, flag):
    d = Path(wd) / 'certs_w100'
    d.mkdir(exist_ok=True)
    t0 = time.time()
    args = [sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w98_unflip', 'one', str(Path(wd) / 'src' / f'{sid}.cnf'),
            str(d), f'{sid}_{flag or "w52"}'] + ([flag] if flag else [])
    p = subprocess.run(args, capture_output=True, text=True)
    res = next((json.loads(l) for l in p.stdout.splitlines() if l.startswith('{') and 'result' in l), None)
    r = res['result'] if res else ('timeout' if p.returncode in (-24, -9, 152, 137) else 'error')
    return r, (res or {}).get('orientation'), round(time.time() - t0, 2)


def main(wd, jobs, panel='w24'):
    out = OUT if panel == 'w24' else Path('experiments/results/w101-unflip-w6')
    out.mkdir(parents=True, exist_ok=True)
    w31 = [json.loads(l) for l in open('experiments/results/w31-v85-cold-union/run.jsonl')]
    open_ = [r for r in w31 if r['panel'] == panel and r['status'] != 'certified']
    unsat = [r for r in open_ if r['truth'] in (False, 'False')]

    def one(r):
        row = dict(id=r['id'], group=r['aliases'][0]['group'], name=r['aliases'][0]['name'])
        for tag, flag in (('w52_first', None), ('pigeon_first', '--pigeon-first')):
            row[tag], row[f'{tag}_orientation'], row[f'{tag}_wall'] = attempt(wd, r['id'], flag)
        return row
    rows = []
    with ThreadPoolExecutor(jobs) as ex, open(out / 'run.jsonl', 'w') as f:
        for row in ex.map(one, unsat):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
    s = dict(open_in_w31=len(open_), open_unsat=len(unsat), open_sat_or_unknown=len(open_) - len(unsat),
             w52_first=sum(r['w52_first'] == 'certified' for r in rows),
             pigeon_first=sum(r['pigeon_first'] == 'certified' for r in rows),
             either=sum('certified' in (r['w52_first'], r['pigeon_first']) for r in rows),
             rejected=sum('rejected' in (r['w52_first'], r['pigeon_first']) for r in rows),
             by_group={g: f"{sum('certified' in (r['w52_first'], r['pigeon_first']) for r in rows if r['group'] == g)} / "
                          f"{sum(r['group'] == g for r in rows)}" for g in dict.fromkeys(r['group'] for r in rows)})
    (out / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4, sys.argv[3] if len(sys.argv) > 3 else 'w24')
