"""W18: negative control for W6's one-alias attempts.

W6 attempts only the first presentation of each normalized source; its
other presentations are listed as aliases. Premise: the end-to-end status
does not depend on which alias is attempted. Sources tested (W6's
sources.json): every source with >= 2 aliases whose frozen-run decisions
differ, plus 200 sampled multi-alias sources (seed 18). Every alias of these
sources is attempted with W6's cold protocol (fresh process, RLIMIT_CPU
10 s, W8 -> V67 -> CDCL, certificate / model checked standalone on that
alias's own DIMACS bytes).

Run from the repository root: python3 -m experiments.claude_w18_alias_control WORKDIR [JOBS]
  (WORKDIR = W6's prepared directory)
Written by Opus (Claude Opus 5.5) for todo.md task W18.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import sys

import experiments.claude_w6_cold_union as W6

OUT = Path('experiments/results/w18-alias-control')


def main(work_dir, jobs):
    import experiments.claude_v67_ordered_certified as V67
    import experiments.claude_w8_blind_modular as W8
    OUT.mkdir(parents=True, exist_ok=True)
    sources = json.loads((Path(work_dir) / 'sources.json').read_text())
    multi = [s for s in sources if len(s['aliases']) >= 2]
    differ = [s for s in multi if len({a['frozen_decided'] for a in s['aliases']}) > 1]
    rest = [s for s in multi if s not in differ]
    pick = differ + random.Random(18).sample(rest, min(200, len(rest)))
    want = {(a['run'], a['group'], a['name']): (s['id'], k) for s in pick for k, a in enumerate(s['aliases'])}
    adir = Path(work_dir) / 'alias_src'
    adir.mkdir(exist_ok=True)
    v67 = [('v67', g, n, raw) for g, p, n, raw, t in V67.items()]
    w8 = [('w8', g, n, raw) for g, p, n, raw, t in W8.items()]
    used = Counter()
    for run, g, n, raw in v67 + w8:
        key = (run, g, n)
        if key in want:
            sid, k = want[key]
            used[(sid, k)] += 1
            if used[(sid, k)] == 1:
                (adir / f'{sid}_{k}.cnf').write_text(W6.dimacs([list(c) for c in raw]))

    def one(job):
        s, k = job
        src = dict(s, id=f'{s["id"]}_{k}')
        p = adir / f'{src["id"]}.cnf'
        if not p.exists():
            return dict(id=s['id'], alias=k, missing=True)
        atts = []
        for route in W6.ORDER:
            d = Path(work_dir) / 'alias_certs'
            d.mkdir(exist_ok=True)
            import subprocess
            r = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w6_cold_union', 'one', route,
                                str(p), str(s['truth']), str(d), f'{src["id"]}__{route}'], capture_output=True, text=True)
            lines = [json.loads(l) for l in r.stdout.splitlines() if l.startswith('{')]
            res = next((l for l in lines if 'result' in l), None)
            a = dict(route=route, **(res or dict(result='timeout' if r.returncode in (-24, -9) else 'error',
                                                   stage=next((l['stage'] for l in reversed(lines) if 'stage' in l), None))))
            atts.append(a)
            if a['result'] in ('certified', 'wrong'):
                break
        st = next((a['result'] for a in atts if a['result'] in ('certified', 'wrong')), 'open')
        return dict(id=s['id'], alias=k, alias_name=s['aliases'][k]['name'], run=s['aliases'][k]['run'],
                    frozen_decided=s['aliases'][k]['frozen_decided'], truth=s['truth'], status=st,
                    certified_by=next((a['route'] for a in atts if a['result'] == 'certified'), None), attempts=atts)
    jobs_list = [(s, k) for s in pick for k in range(len(s['aliases']))]
    with ThreadPoolExecutor(jobs) as ex:
        rows = list(ex.map(one, jobs_list))
    with open(OUT / 'run.jsonl', 'w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    w6 = {json.loads(l)['id']: json.loads(l)['status'] for l in open(W6.OUT / 'run.jsonl')}
    by = {}
    for r in rows:
        by.setdefault(r['id'], []).append(r)
    changed = [sid for sid, rs in by.items() if len({r['status'] for r in rs if not r.get('missing')}) > 1]
    s = dict(sources=len(by), differ_in_frozen=len(differ), sampled=len(pick) - len(differ),
             alias_attempts=len(rows), missing=sum(bool(r.get('missing')) for r in rows),
             wrong=sum(r.get('status') == 'wrong' for r in rows),
             status_depends_on_alias=len(changed),
             changed=[dict(id=sid, w6=w6.get(sid), aliases=[(r.get('alias_name'), r.get('run'), r.get('status'), r.get('certified_by'))
                                                        for r in by[sid]]) for sid in changed],
             w6_status_matches_alias0=sum(any(r['alias'] == 0 and r.get('status') == w6.get(sid) for r in rs) for sid, rs in by.items()))
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
