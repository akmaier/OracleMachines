"""D20-10: reconcile T19-24's S19-07 and R19-08 comparisons with their December 19 originals. Read-only.
Per call: source sha256 (S19-07: AG1 ledger; R19-08: the frozen manifest, identical in both runs), original and rerun
result / route / CPU / load, the files each run left (sha256 of the exact bytes, mtime), whether the rerun was a fresh
worker call or reused an earlier worker, and which checks are missing (checker CPU, checker logs). Load-gate times:
T19-24's stages.json records each gate's wait and load but no timestamp; the stage is placed in time by the mtimes of
the files it wrote. Directories: S19-07 original SCRATCH/s1907, rerun SCRATCH/t1924/s1907; R19-08 original and rerun
both SCRATCH/r1908 (T19-24 called R19-08's evaluate on the original work directory). Files copied content-addressed to
ARCHIVE/objects/ (untracked). No causal reading of load.
Run from the repository root: python3 -m experiments.claude_d20_10_t1924_links SCRATCH ARCHIVE
Written by Opus (Claude Opus 5.5) for todo.md task D20-10.
"""
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path('experiments/results/d20-10-t1924-links')


def files(d, tag, objs):
    out = {}
    for p in sorted(Path(d).glob(tag + '.*')):
        if not p.name.startswith(tag + '.'):
            continue
        b = p.read_bytes()
        h = hashlib.sha256(b).hexdigest()
        out[p.name[len(tag) + 1:]] = dict(size=len(b), sha256=h, mtime=datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds'))
        if not (objs / h).exists():
            shutil.copyfile(p, objs / h)
    return out


def main(scratch, archive):
    S = Path(scratch)
    objs = Path(archive) / 'objects'
    objs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ledger = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    stages = json.loads(Path('experiments/results/t19-24-quiet/stages.json').read_text())
    res = dict(stages={k: v for k, v in stages.items() if k in ('s1907', 'r1908')})
    o = json.loads(Path('experiments/results/s19-07-wphp-sat/run.json').read_text())
    n = json.loads(Path('experiments/results/t19-24-quiet/s19-07/run.json').read_text())
    key = lambda r: (r['id'], r['arm'])
    on = {key(r): r for r in o}
    s7 = []
    for r in n:
        a = on.get(key(r))
        tag = f"{r['id']}__{r['arm']}"
        fo, fn = files(S / 's1907' / 'certs', tag, objs), files(S / 't1924' / 's1907' / 'certs', tag, objs)
        wo = next((v['sha256'] for k, v in fo.items() if k.endswith('model.json') or k.endswith('cert.json')), None)
        wn = next((v['sha256'] for k, v in fn.items() if k.endswith('model.json') or k.endswith('cert.json')), None)
        s7.append(dict(id=r['id'], arm=r['arm'], source_sha256=ledger[r['id']]['sha256'],
                       original=dict(result=a and a['result'], route=a and a['route'], cpu=a and a['cpu'], load=a and a['load'], replay=a and a.get('replay'), files=fo),
                       rerun=dict(result=r['result'], route=r['route'], cpu=r['cpu'], load=r['load'], replay=r.get('replay'), files=fn),
                       rerun_kind='fresh worker call (own process, own work directory)',
                       witness_identity=('identical bytes' if wo and wo == wn else 'different bytes' if wo and wn else 'not comparable (missing on one side)'),
                       source_copies_match=all(v['sha256'] == ledger[r['id']]['sha256'] for f in (fo, fn) for k, v in f.items() if k == 'cnf'),
                       missing=['checker CPU (only the replay verdict string was recorded)', 'checker log']))
    res['s19_07'] = s7
    man = {m['name']: m for m in json.loads(Path('experiments/results/r19-08-skyscrapers9/manifest.json').read_text())}
    ro = [json.loads(l) for l in open('experiments/results/r19-08-skyscrapers9/eval.jsonl')]
    rn = {r['name']: r for r in map(json.loads, open('experiments/results/t19-24-quiet/r19-08/eval.jsonl'))}
    r8 = []
    for a in ro:
        b = rn.get(a['name'])
        fl = files(S / 'r1908' / 'certs', a['name'], objs)
        r8.append(dict(name=a['name'], kind=a.get('kind'), source_sha256=man[a['name']].get('sha256'),
                       original=dict(result=a['result'], route=a['route'], cpu=a['cpu'], replay=a.get('replay'), files='overwritten by the rerun (same directory)'),
                       rerun=dict(result=b and b['result'], route=b and b['route'], cpu=b and b['cpu'], replay=b and b.get('replay'), files=fl),
                       rerun_kind='fresh worker call, written into the ORIGINAL work directory',
                       source_copy_matches=all(v['sha256'] == man[a['name']].get('sha256') for k, v in fl.items() if k == 'cnf'),
                       missing=['original witness files (overwritten)', 'per-call load in both runs (eval rows carry none)', 'checker CPU', 'checker log']))
    res['r19_08'] = r8
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    for x in s7:
        print('S19-07', x['id'], x['arm'], x['original']['result'], x['original']['cpu'], x['original']['load'], '->', x['rerun']['result'], x['rerun']['cpu'], x['rerun']['load'], x['witness_identity'], x['source_copies_match'])
    for x in r8:
        print('R19-08', x['name'], x['kind'], x['original']['result'], x['original']['cpu'], '->', x['rerun']['result'], x['rerun']['route'], x['rerun']['cpu'], sorted(x['rerun']['files']), x['source_copy_matches'])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
