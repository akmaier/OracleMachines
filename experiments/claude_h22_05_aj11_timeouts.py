"""H22-05: recorded history of the six AJ11 timeout files (02498 x3, 02894 x2, 02902 x1), records only.
For each file (G22-02's manifest = F21-06's inventory row) three kinds of evidence are kept apart:
  bytes      full sha256 / size of cert.json and cnf; equality with every other inventoried object -- the AJ11 success on
             the same source (02894__v7k23), the other arms, D21-13's V20-22 objects (v2022/<id>.cert.json / .cnf, the
             unclocked family construction) -- and the tracked bundle holding it (G22-02 leftovers.tar.gz, digest-checked);
  timestamps everything recorded about time: F21-06's mtime_before_result_commit flag, the commit dates of the AJ11 and
             V20-22 results, AJ11's per-call 'waited' / load (not a write time);
  receipts   AJ11's own call record (result, worker CPU, replay) and V20-22's record for the same source (construct CPU,
             v4 fast check), plus F21-06's later replay.
No deadline credit is derived from any timestamp or from byte equality: AE6.call deletes <tag>.* before the call, so the
file was written during or after its own timed-out call, and no record says when.
Output: experiments/results/h22-05-aj11-timeouts/history.json.
Run from the repository root: python3 -m experiments.claude_h22_05_aj11_timeouts
Written by Opus (Claude Opus 5.5) for todo.md task H22-05.
"""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'h22-05-aj11-timeouts'


def js(p):
    return json.loads((R / p).read_text())


def commit_date(p):
    out = subprocess.run(['git', 'log', '--format=%h %aI', '--', str(R / p)], capture_output=True, text=True).stdout.split('\n')
    out = [l for l in out if l]
    return dict(first=out[-1], last=out[0]) if out else None


def main():
    man = {c['call']: c for c in js('g22-02-unlinked-successes/manifest.json')['calls'] if c['run'] == 'AJ11'}
    f06 = {r['tag']: r for r in js('f21-06-check-files/run.json')['rows'] if r['run'] == 'AJ11'}
    aj = {r['id']: r for r in js('aj11-quiet-remainder/run.json')['rows']}
    v22 = {r['id']: r for r in js('v20-22-family-unclocked/run.json')}
    d13 = {}
    for o in js('d21-13-v20-retention/objects.json'):
        for p in o['paths']:
            d13[p] = o
    bmeta = js('g22-02-unlinked-successes/build.json')['bundles']['leftover']
    blob = (R / 'g22-02-unlinked-successes/leftovers.tar.gz').read_bytes()
    assert hashlib.sha256(blob).hexdigest() == bmeta['sha256']
    with tarfile.open(fileobj=io.BytesIO(blob)) as tf:
        held = {m.name: hashlib.sha256(tf.extractfile(m).read()).hexdigest() for m in tf.getmembers()}
    assert all(k == v for k, v in held.items())
    sblob = (R / 'g22-02-unlinked-successes/successes.tar.gz').read_bytes()
    with tarfile.open(fileobj=io.BytesIO(sblob)) as tf:
        held_s = {m.name for m in tf.getmembers()}
    leftovers = sorted(t for t, c in man.items() if c['cls'] != 'success')
    assert len(leftovers) == 6
    rows = []
    for tag in leftovers:
        c, f = man[tag], f06[tag]
        sid, arm = tag.split('__')
        files = {k: dict(sha256=v['sha256'], size=v['size']) for k, v in c['files'].items()}
        assert all(f['files'][k]['sha256'] == v['sha256'] for k, v in files.items())
        same = {}
        for k, v in files.items():
            eq = []
            for t2, c2 in man.items():
                if t2 != tag and c2['files'].get(k, {}).get('sha256') == v['sha256']:
                    eq.append(f"AJ11 {t2} ({'success' if c2['cls'] == 'success' else 'timeout'})")
            ext = 'cert.json' if k == 'cert.json' else 'cnf'
            o = d13.get(f'v2022/{sid}.{ext}')
            same[k] = dict(other_aj11=eq, v20_22_object=dict(path=f'v2022/{sid}.{ext}', sha256=o['sha256'], size=o['size'],
                                                             equal=o['sha256'] == v['sha256']) if o else None,
                           in_tracked_bundle='leftovers.tar.gz' if v['sha256'] in held else ('successes.tar.gz' if v['sha256'] in held_s else None))
        rec = aj[sid][arm]
        v = v22.get(sid)
        rows.append(dict(tag=tag, source=sid, arm=arm, bytes=dict(files=files, equality=same),
                         timestamps=dict(f21_06_mtime_before_result_commit={k: f['files'][k]['mtime_before_result_commit'] for k in files},
                                         aj11_call_waited_s=rec.get('waited'), aj11_load_at_start=rec.get('load'),
                                         write_time_recorded=False,
                                         note='waited / load are the pre-call load wait, not a write time; the flag only says the file existed before the AJ11 results commit'),
                         receipts=dict(aj11=dict(result=rec['result'], worker_cpu=rec['cpu'], replay=rec.get('replay'), checker_cpu=rec.get('checker_cpu')),
                                       f21_06=dict(cls=f['class'], digest_first_measured=f['digest_first_measured'], replay_now=f['replay_now'],
                                                   replay_now_v4_fast=f.get('replay_now_v4_fast')),
                                       v20_22=dict(result=v['result'], construct_cpu=v['construct_cpu'], clocked=False,
                                                   v4_fast=json.loads(v['v4_fast'].split('\n')[0])) if v else None),
                         deadline_credit=False))
    summ = dict(files=len(rows), sources=sorted({r['source'] for r in rows}),
                cert_equal_to_v20_22={r['tag']: r['bytes']['equality']['cert.json']['v20_22_object']['equal'] for r in rows},
                cnf_equal_to_v20_22={r['tag']: r['bytes']['equality']['cnf']['v20_22_object']['equal'] for r in rows},
                cert_equal_to_aj11_success={r['tag']: any('success' in e for e in r['bytes']['equality']['cert.json']['other_aj11']) for r in rows},
                distinct_cert_digests=len({r['bytes']['files']['cert.json']['sha256'] for r in rows}),
                all_in_tracked_bundle=all(e['in_tracked_bundle'] for r in rows for e in r['bytes']['equality'].values()),
                receipts=dict((r['tag'], r['receipts']['aj11']['result'] + f" {r['receipts']['aj11']['worker_cpu']}") for r in rows),
                write_time_recorded=0, deadline_credit=0,
                commits=dict(aj11=commit_date('aj11-quiet-remainder/run.json'), v20_22=commit_date('v20-22-family-unclocked/run.json'),
                             f21_06=commit_date('f21-06-check-files/run.json'), d21_13=commit_date('d21-13-v20-retention/objects.json'),
                             g22_02=commit_date('g22-02-unlinked-successes/manifest.json')),
                inventory_entries=dict(f21_06=len(rows), d21_13_same_source=sum(r['bytes']['equality']['cert.json']['v20_22_object'] is not None for r in rows)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'history.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
