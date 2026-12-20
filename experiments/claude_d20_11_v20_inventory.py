"""D20-11: reproducibility inventory for the December 20 V20 handoffs (V20-01 .. V20-24), following S19-23.
Per completed row (status Ready for review / reviewed): the doc (todo.md row's Doc path); the modules and result paths the
doc names (backticked experiments/... paths) -- tracked in git or not; the scratch work directories the row's launch used
(WORK below, from this session's launch commands) -- present or not, size, and how many witness files (*.cert.json,
*.model.json, *.rup, *.drup, *.cases.jsonl, *.lines.jsonl) they hold; the verifiers the modules call
(verifier/verify_*.py named in their source) with the commit that last changed each (the verifier revision). Class per
evidence type: tracked (committed), scratch-only (exists only under SCRATCH), missing, regenerable (a committed module
regenerates it: generators with committed manifests / deterministic constructions). Read-only.
Run from the repository root: python3 -m experiments.claude_d20_11_v20_inventory SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task D20-11.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

OUT = Path('experiments/results/d20-11-v20-inventory')
WORK = {'V20-01': ['v2001a', 'v2001b'], 'V20-02': ['v2002', 'v2002m', 'u1905'], 'V20-03': ['v2003'], 'V20-04': ['v2004'],
        'V20-05': [], 'V20-06': [], 'V20-07': [], 'V20-08': [], 'V20-09': [], 'V20-10': ['u1905'], 'V20-11': ['v2011'],
        'V20-12': ['v2012'], 'V20-13': ['v2013'], 'V20-14': [], 'V20-15': ['v2015'], 'V20-16': [], 'V20-17': ['v2017'],
        'V20-18': ['v2018'], 'V20-19': ['v2019'], 'V20-20': ['v2020'], 'V20-21': ['v2020'], 'V20-22': ['v2022'], 'V20-23': [],
        'V20-24': ['v2003']}
WIT = ('.cert.json', '.model.json', '.rup', '.drup', '.cases.jsonl', '.lines.jsonl', '.drat')


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True).stdout.strip()


def main(scratch):
    S = Path(scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    tracked = set(git('ls-files').splitlines())
    rows = []
    for l in open('todo.md'):
        m = re.match(r'^\| (V20-\d+) \|', l)
        if not m:
            continue
        rid = m.group(1)
        st = l.rsplit(' | ', 1)[-1]
        doc = re.search(r'Doc: `([^`]+)`', st)
        doc = doc.group(1) if doc else None
        paths = set()
        if doc and Path(doc).exists():
            paths |= set(re.findall(r'`((?:experiments|verifier)/[^`\s:]+)`', Path(doc).read_text()))
        mods = sorted(p for p in paths if p.endswith('.py'))
        results = sorted(p for p in paths if p.startswith('experiments/results/'))
        verifs = set(p for p in paths if p.startswith('verifier/'))
        for mpath in mods:
            if Path(mpath).exists():
                src = Path(mpath).read_text()
                verifs |= set(re.findall(r'verifier/verify_[a-z0-9_]+\.py', src))
                verifs |= {f'verifier/{x}.py' for x in re.findall(r'import (verify_certificate[a-z0-9_]*|verify_model)\b', src)}
        res_state = {}
        for r in results:
            p = Path(r.rstrip('/'))
            if p.is_dir():
                fs = [str(q) for q in p.rglob('*') if q.is_file()]
                res_state[r] = 'tracked' if fs and all(f in tracked for f in fs) else ('partly tracked' if any(f in tracked for f in fs) else ('untracked' if fs else 'missing'))
            else:
                res_state[r] = 'tracked' if str(p) in tracked else ('untracked' if p.exists() else 'missing')
        work = {}
        for w in WORK.get(rid, []):
            d = S / w
            if d.exists():
                n = sum(1 for q in d.rglob('*') if q.is_file() and q.name.endswith(WIT))
                size = sum(q.stat().st_size for q in d.rglob('*') if q.is_file())
                work[w] = dict(present=True, witness_files=n, bytes=size)
            else:
                work[w] = dict(present=False)
        rows.append(dict(row=rid, status=st.split(' · ')[0].strip(), doc=doc, doc_tracked=doc in tracked if doc else None,
                         modules={p: ('tracked' if p in tracked else 'untracked' if Path(p).exists() else 'missing') for p in mods},
                         results=res_state, scratch=work,
                         verifiers={v: dict(tracked=v in tracked, revision=git('log', '-1', '--format=%h %cs', '--', v)) for v in sorted(verifs)}))
    (OUT / 'inventory.json').write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(r['row'], r['status'][:18], 'doc', r['doc_tracked'], 'mods', list(r['modules'].values()), 'res', list(r['results'].values()),
              {k: (v.get('witness_files'), round(v.get('bytes', 0) / 2**20, 1)) if v['present'] else 'absent' for k, v in r['scratch'].items()},
              {k.split('/')[-1]: v['revision'] for k, v in r['verifiers'].items()})


if __name__ == '__main__':
    main(sys.argv[1])
