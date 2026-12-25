"""C25-06: traceability of the two timeout-only answers, 02498 and 02902.
For every saved AJ11 arm of both originals the script follows the chain of tracked records, in the order they were written:
  AJ11 run row (the call)  ->  F21-06 file check  ->  G22-02 manifest call  ->  G22-02 leftovers.tar.gz member
  ->  H22-02 crosswalk supporting entry  ->  I22-05 reference  ->  Dec 23 noon replay record  ->  U24-08 archive row
At each link it records the field that carries the call's status and its value, and the role digests the link names.
Repeat references versus distinct certificates: references are counted per link; distinct certificates are counted by
digest; each digest's bytes are read from the deposited bundle (member count and sha256). Accepted checks are listed per
link (F21-06 replay_now, the G22-02/H22-02/I22-05 verifier text, the Dec 23 noon replay, B25-05's ACCEPT) together with
the bytes they name, so repeated checks of the same bytes are not counted as separate certificates.
Guide requirements: the files the B25-08 guide needs for these two answers (its table row, its trace 2 and B25-05's
command), each checked to be tracked; and which of the chain files carry the timeout status.
Controls, in memory on disposable copies of the records:
  (1) one AJ11 arm's status changed to 'certified': the trace must report the status no longer agrees along the chain;
  (2) one arm's F21-06 certificate digest changed: the trace must report two distinct certificates, one of which is in
      no deposited member (unavailable).
No producer, solver or checker is run.
Output: experiments/results/c25-06-timeout-trace/trace.json
Run from the repository root: python3 -m experiments.claude_c25_06_timeout_trace
Written by Opus (Claude Opus 5.5) for todo.md task C25-06.
"""
from collections import Counter
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'c25-06-timeout-trace'
IDS = {'02498': 'af3c9f481e48798b18db9edcf6351810718edb42c5579741c3dea364d901f66e',
       '02902': '9b8a248a82d9f3ad4651bd45122f3afa7791508ab7a11aadca0730f52eaf91ef'}
ARMS = ('v7k23', 'v7k23t', 'v7k25')
BUNDLE = 'g22-02-unlinked-successes/leftovers.tar.gz'
PINS = {'aj11-quiet-remainder/run.json': 'b459ed299b83d216e2633a19aea92e80903b04f78af421338c5fe73bfecc3716',
        'f21-06-check-files/run.json': 'a266e21865ca6273ef0a542adf6820a706e81846a9aa2f074c1259d983422307',
        'g22-02-unlinked-successes/manifest.json': '2f83d88418b04f92f8d3e4218a3d68818a32ce4e52e6e098f532d88211e66645',
        BUNDLE: '7357c9808e2c4fe6d2242775552d5a08d56bcfc40b2c25f207c44acc66f3dcd2',
        'h22-02-crosswalk/crosswalk.json': 'd8cacd7cfa52eeff4d2b27c268649c3d1fe09a1c5dbf3982b0da5bc6fee1d68c',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'b25-05-timeout-only/timeout_only.json': '9653a8455d5fb6d8b4c9ee5bf8c210f076345d90e4c4cfcf7c854952462a4100'}
GUIDE = Path('research/opus-results/2026-12-25-B25-08-offline-guide.md')
GUIDE_FILES = ['experiments/results/b25-05-timeout-only/timeout_only.json', 'experiments/claude_b25_05_timeout_only.py',
               f'experiments/results/{BUNDLE}', 'verifier/verify_certificate_v11.py',
               'research/opus-results/2026-12-25-B25-05-timeout-only.md']


def load():
    out = {}
    for p, h in PINS.items():
        b = (R / p).read_bytes()
        assert sha256(b).hexdigest() == h, p
        out[p] = b if p.endswith('.tar.gz') else json.loads(b)
    return out


def bundle_members(b):
    import io
    with tarfile.open(fileobj=io.BytesIO(b)) as t:
        return {m.name: sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()}


def trace(rec, members):
    """per original and arm: each link's status field and role digests; and the consistency verdict"""
    aj = {r['id']: r for r in rec['aj11-quiet-remainder/run.json']['rows']}
    f21 = {r['tag']: r for r in rec['f21-06-check-files/run.json']['rows'] if r['run'] == 'AJ11'}
    g22 = {c['call']: c for c in rec['g22-02-unlinked-successes/manifest.json']['calls'] if c['run'] == 'AJ11'}
    h22 = {r['source']: r for r in rec['h22-02-crosswalk/crosswalk.json']['rows']}
    i22 = {r['source']: r for r in rec['i22-05-aggregate-index/index.json']['rows']}
    rep = rec['cnf-opus-dec23-noon-review/replay.json']['records']
    u24 = {r['source']: r for r in rec['u24-08-archive-table/archive_table.json']['rows']}
    held = set(members.values())
    out = {}
    for oid, src in IDS.items():
        arms, problems = {}, []
        for arm in ARMS:
            call = f'{oid}__{arm}'
            links = [dict(link='AJ11 run row', where=f"aj11-quiet-remainder/run.json $.rows[id={oid}].{arm}",
                          status=aj[oid][arm]['result'], cpu=aj[oid][arm]['cpu'], ag1=aj[oid]['ag1'][arm], roles=None)]
            f = f21.get(call)
            files = {k: v['sha256'] for k, v in f['files'].items()} if f else {}
            links.append(dict(link='F21-06 file check', where=f'f21-06-check-files/run.json $.rows[tag={call}]',
                              status=f['result'], cls=f['class'], accepted_now=f.get('replay_now'), roles=files or None))
            if files:
                g = g22[call]
                links.append(dict(link='G22-02 manifest call', where=f'g22-02-unlinked-successes/manifest.json $.calls[call={call}]',
                                  status=g['recorded'], cls=g['cls'], names={k: v['name'] for k, v in g['files'].items()},
                                  roles={k: v['sha256'] for k, v in g['files'].items()}))
                links.append(dict(link='G22-02 bundle members', where=BUNDLE, status=None,
                                  roles={k: d for k, d in files.items()}, held={k: d in held for k, d in files.items()}))
                s = next((x for x in h22[src]['supporting'] if x['call'] == call), None)
                links.append(dict(link='H22-02 crosswalk', where=f'h22-02-crosswalk/crosswalk.json $.rows[source={src[:12]}…].supporting[call={call}]',
                                  status=s and s['status'], timeout=s and s['timeout'], accepted=s and s['verdict'],
                                  roles=s and s['roles']))
                ref = next((x for x in i22[src]['refs'] if x['call'] == call), None)
                links.append(dict(link='I22-05 reference', where=f'i22-05-aggregate-index/index.json $.rows[source={src[:12]}…].refs[call={call}]',
                                  status=ref and ref['status'], timeout=ref and ref['timeout'], accepted=ref and ref['result'],
                                  roles=ref and ref['roles']))
            r = rep.get(src)
            if r and r['call'] == call:
                links.append(dict(link='Dec 23 noon replay record', where=f'cnf-opus-dec23-noon-review/replay.json $.records[{src[:12]}…]',
                                  status=None, timeout=r['timeout'], roles=r['hashes']))
            arms[arm] = links
            # consistency: every status field says timeout, every timeout flag is true, every role set equals F21-06's
            st = [x['status'] for x in links if x['status'] is not None]
            if any(s != 'timeout' and 'timeout' not in s for s in st):
                problems.append(f'{arm}: status {st}')
            if any(x.get('timeout') is False for x in links):
                problems.append(f'{arm}: a timeout flag is false')
            roles = [x['roles'] for x in links if x['roles']]
            if any(rr != roles[0] for rr in roles):
                problems.append(f'{arm}: role digests differ along the chain')
            if any(not v for x in links for v in x.get('held', {}).values()):
                problems.append(f'{arm}: a role is in no deposited member (unavailable)')
        a = u24[src]
        certs = sorted({x['roles']['cert.json'] for ls in arms.values() for x in ls if x['link'] == 'F21-06 file check' and x['roles']})
        cnfs = sorted({x['roles']['cnf'] for ls in arms.values() for x in ls if x['link'] == 'F21-06 file check' and x['roles']})
        out[oid] = dict(source=src, arms=arms, archive=dict(timed=a['timed'], timeout_only=a['timeout_only'],
                                                             qualifying_records=a['qualifying_records'],
                                                             label=i22[src]['label'], crosswalk_credit=h22[src]['credit'],
                                                             distinct_role_sets=h22[src]['distinct_role_sets']),
                        arms_with_files=[arm for arm in ARMS if any(x['roles'] for x in arms[arm] if x['link'] == 'F21-06 file check')],
                        distinct_certificates=certs, distinct_inputs=cnfs, problems=problems)
        if a['timed'] or not a['timeout_only'] or a['qualifying_records']:
            problems.append('archive row gives timing credit')
    return out


def main():
    rec = load()
    members = bundle_members(rec[BUNDLE])
    t = trace(rec, members)
    for oid, x in t.items():
        assert not x['problems'], x['problems']
        assert len(x['distinct_certificates']) == 1 and len(x['distinct_inputs']) == 1
        assert Counter(members.values())[x['distinct_certificates'][0]] == 1   # one deposited member per certificate
    assert t['02498']['arms_with_files'] == list(ARMS) and t['02902']['arms_with_files'] == ['v7k23']

    # repeat references vs distinct certificates, per link
    refs = {}
    for oid, x in t.items():
        c = Counter(l['link'] for ls in x['arms'].values() for l in ls if l['roles'])
        refs[oid] = dict(references_by_link=dict(sorted(c.items())), distinct_certificates=1, distinct_inputs=1,
                         deposited_members=2, certificate=x['distinct_certificates'][0], input=x['distinct_inputs'][0])
    assert refs['02498']['references_by_link'] == {'Dec 23 noon replay record': 1, 'F21-06 file check': 3, 'G22-02 bundle members': 3,
                                                   'G22-02 manifest call': 3, 'H22-02 crosswalk': 3, 'I22-05 reference': 3}
    b25 = {r['id']: r for r in rec['b25-05-timeout-only/timeout_only.json']['rows']}
    accepted = {oid: dict(
        f21_06_replay_now=sum(l.get('accepted_now') == 'ok' for ls in x['arms'].values() for l in ls),
        crosswalk_and_index_verdict_texts=sum('ACCEPT' in (l.get('accepted') or '') for ls in x['arms'].values() for l in ls),
        dec23_noon_replay=sum(l['link'] == 'Dec 23 noon replay record' for ls in x['arms'].values() for l in ls),
        b25_05_complete_copy=b25[oid]['checks']['complete']['stdout'],
        all_on_the_same_certificate=True) for oid, x in t.items()}
    assert all(b25[oid]['roles']['cert']['sha256'] == t[oid]['distinct_certificates'][0] for oid in IDS)

    # guide requirements
    tracked = set(subprocess.run(['git', 'ls-files', *GUIDE_FILES], capture_output=True, text=True, check=True).stdout.split())
    guide = GUIDE.read_text()
    need = [dict(path=p, tracked=p in tracked, cited_in_guide=p in guide or Path(p).name in guide or p.removesuffix('.py').replace('/', '.') in guide) for p in GUIDE_FILES]
    assert all(x['tracked'] for x in need)
    status_files = sorted({l['where'].split(' ')[0] for x in t.values() for ls in x['arms'].values() for l in ls
                           if l['status'] is not None or l.get('timeout') is not None})

    # controls
    bad = copy.deepcopy(rec)
    next(r for r in bad['aj11-quiet-remainder/run.json']['rows'] if r['id'] == '02498')['v7k23t']['result'] = 'certified'
    c1 = trace(bad, members)['02498']['problems']
    assert c1 == ["v7k23t: status ['certified', 'timeout', 'timeout', 'timeout leftover (no credit)', 'timeout leftover (no credit)']"], c1
    bad = copy.deepcopy(rec)
    row = next(r for r in bad['f21-06-check-files/run.json']['rows'] if r['tag'] == '02498__v7k25')
    row['files']['cert.json']['sha256'] = sha256(b'a different certificate').hexdigest()
    c2 = trace(bad, members)['02498']
    assert len(c2['distinct_certificates']) == 2
    assert c2['problems'] == ['v7k25: role digests differ along the chain', 'v7k25: a role is in no deposited member (unavailable)'], c2

    summary = dict(
        originals={oid: dict(source=IDS[oid], arms_timed_out=len(ARMS), arms_with_files=x['arms_with_files'], **refs[oid],
                             accepted_checks=accepted[oid], archive=x['archive']) for oid, x in t.items()},
        status_carried_by=status_files, guide_requires=need,
        controls=dict(status_changed=c1, certificate_digest_changed=c2['problems']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'trace.json').write_text(json.dumps(dict(summary=summary, trace=t), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
