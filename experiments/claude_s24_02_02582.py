"""S24-02: the cross-run example 02582 (wphp_sinz_5_64, UNSAT).
Inputs (read only): the Dec 14 review's w6-audit.json, check_w6.py and source-witnesses.tar.gz at 50f7b5ba1 (= HEAD);
D17-02's and S19-02's logs at their result commits; D20-01's inventory, D20-05's index, D21-01's manifest and objects;
I22-05's index; the Dec 23 evening and Dec 24 noon review outputs; P24-08's calls. All pinned by sha256 or by commit.
  calls      the 9 invocations on 02582 (3 Dec 14 trials, 3 D17-02, 3 S19-02): position, arm, route, result, worker
             and checker CPU, in-run replay, timeout, 10 s eligibility, the certificate digest and the record that
             first ties that digest to the call (commit and date);
  certs      the two certificates: format, cnf_sha256, the fields that differ, whether the holes agree as a set;
  checks     the existing verify_certificate_v4 and v11 on both certificates, serially, on copies in a temporary
             directory (with the deposited input next to each);
  join       per call against per source: complete witness and qualifying time on the same invocation, and the
             count a join on the source digest alone would give.
No producer or solver is run, and no host path is read.
Output: experiments/results/s24-02-02582/cross_run.json
Run from the repository root: python3 -m experiments.claude_s24_02_02582
Written by Opus (Claude Opus 5.5) for todo.md task S24-02.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = Path('experiments/results/s24-02-02582')
SRC = '63d05239a2f3731acc28f496603888b552650cabaf456e6c7c170dfefea52c53'
A = '1798322b9684c3f89c4233706f22b44be4a33e72de4323ffe3294045bc0e68de'   # Dec 14 trials
B = '2d34805d4dd59664f4139b7bc34d42942c4481b0dbcca75bf1304bc3bdf4d223'   # D20-01 inventory -> D21-01 deposit
DEC14 = 'cnf-opus-dec14-review'
TAR = f'{DEC14}/source-witnesses.tar.gz'
OBJ = 'd21-01-deposit/objects.tar.gz'
PINS = {'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'cnf-opus-dec24-noon-review/audit.json': 'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad'}
LOGS = {'D17-02': ('d17-02-budget/runs.jsonl', 'e98aae10d'), 'S19-02': ('s19-02-quiet/runs.jsonl', 'ce3bc2e98')}
INDEXES = {'D20-01': ('d20-01-inventory/inventory.json', '97c43c1b5'), 'D20-05': ('d20-05-replay-index/index.json', '563573fae'),
           'D21-01': ('d21-01-deposit/manifest.json', 'e27f97f6f')}
CHECK_W6 = ("for name in list(policies)[::1 if index % 2 == 0 else -1]:", "prefix = sid+'__'+name",
            "result = aa1.call(policies[name], src, out, prefix)",
            "check = (verify_certificate_v4 if body['format']=='oracle-cert-4' else verify_certificate).verify",
            "result['checked_artifact_sha256'] = sha256(cert.read_bytes()).hexdigest()",
            'with ThreadPoolExecutor(3) as pool:')
D20_01 = ("tag = f\"{r['id']}__{r['arm']}\"", "for p in sorted(certs.glob(tag + '.*')):",
          "status = 'leftover' if files else 'no artifact'")
D17_02 = ("for q in Path(certs).glob(f'{tag}.*'):", "out = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')")


def git(*a, text=True):
    return subprocess.run(['git', *a], capture_output=True, text=text, check=True).stdout


def first_commit(path):
    h = git('log', '--diff-filter=A', '--format=%h %cI', '--', str(R / path)).strip().splitlines()[-1]
    return dict(commit=h.split()[0], date=h.split()[1])


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def at_head(path, rev):
    b = (R / path).read_bytes()
    assert git('show', f'{rev}:{R}/{path}', text=False) == b, path
    return b


def main():
    # Dec 14 trials: the record and the code that hashed the checked file were committed together
    audit = json.loads(at_head(f'{DEC14}/w6-audit.json', '50f7b5ba1'))
    code = at_head(f'{DEC14}/check_w6.py', '50f7b5ba1').decode()
    assert all(s in code for s in CHECK_W6)
    at_head(TAR, '50f7b5ba1')
    i, = [i for i, r in enumerate(audit['selected_replay']) if r['id'] == '02582']
    rec = audit['selected_replay'][i]
    assert rec['sha256'] == SRC and rec['truth'] is False
    with tarfile.open(R / TAR) as t:
        members = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.name.startswith('02582')}
    cnf = members['02582.cnf']
    assert sha256(cnf).hexdigest() == SRC
    calls = []
    for arm in ('v7', 'v7j', 'v7k'):
        r = rec[arm]
        assert r['checked_artifact_sha256'] == A == sha256(members[f'02582__{arm}.cert.json']).hexdigest()
        calls.append(dict(
            run='K22-04 (Dec 14 review)', position=f'{DEC14}/w6-audit.json $.selected_replay[{i}].{arm}',
            arm=arm, route=r['route'], result=r['result'], worker_cpu=r['cpu'], checker_cpu=None, total_cpu=None,
            in_run_check='verify_certificate_v4 inside check_w6.py (asserted ok)', timeout=False,
            timing_eligible=False, timing_reason='ThreadPoolExecutor(3): three pairs ran at once; no checker CPU',
            cert=A, digest_link='execution record: checked_artifact_sha256 written by the call that checked the file',
            link_first_committed=dict(commit='50f7b5ba1', date=git('log', '-1', '--format=%cI', '50f7b5ba1').strip())))
    order = list(('v7', 'v7j', 'v7k'))[::1 if i % 2 == 0 else -1]

    # D17-02 and S19-02: rows without digests; the digest comes from D20-01's later inventory of host files by tag
    assert all(s in git('show', f"{LOGS['D17-02'][1]}:experiments/claude_d17_02_budget.py") for s in D17_02)
    assert all(s in git('show', f"{INDEXES['D20-01'][1]}:experiments/claude_d20_01_inventory.py") for s in D20_01)
    inv = json.loads(at_head(*INDEXES['D20-01']))
    d205 = json.loads(at_head(*INDEXES['D20-05']))
    d211 = json.loads(at_head(*INDEXES['D21-01']))
    obj, = [o for o in d211['objects'] if o['sha256'] == B]
    refs = {(x['run'], x['call']): x for r in pinned('i22-05-aggregate-index/index.json')['rows']
            if r['source'] == SRC for x in r['refs']}
    evening = {(r['run'], r['call']): r for r in json.loads((R / 'cnf-opus-dec23-evening-review/audit.json').read_text())['verified']
               if r['hashes'].get('cnf') == SRC}
    for run, (path, rev) in LOGS.items():
        lines = at_head(path, rev).decode().splitlines()
        for n, l in enumerate(lines, 1):
            r = json.loads(l)
            if r['id'] != '02582':
                continue
            tag = f"{r['id']}__{r['arm']}"
            iv, = [x for x in inv['rows'] if (x['run'], x['id'], x['arm']) == (run, r['id'], r['arm'])]
            cert = iv['files'].get('cert.json', {}).get('sha256')
            unit = [u for u in d205['units'] if u['files'].get('cert.json', {}).get('path') == f'd20-01/{run}/{tag}.cert.json']
            assert (cert is None) == (not unit) and (cert is None or cert == B and f'{run}/{tag}' in obj['units'])
            ref = refs.get((run, tag))
            assert (ref is None) == (cert is None) and (ref is None or ref['roles']['cert.json'] == B)
            calls.append(dict(
                run=run, position=f'{path} line {n} $', arm=r['arm'], route=r['route'], result=r['result'],
                worker_cpu=r['worker_cpu'], checker_cpu=r.get('checker_cpu'), total_cpu=r.get('total_cpu'),
                in_run_check=(f"{r['replay']} (X207 replay by name, verify_certificate_v11)" if 'replay' in r else None),
                timeout=r['result'] == 'timeout', timing_eligible=bool(r.get('fits_10s')),
                timing_reason=('fits_10s true' if r.get('fits_10s') else
                               'timeout' if r['result'] == 'timeout' else f"total {r.get('total_cpu')} s > 10 s"),
                cert=cert, inventory_status=iv['status'],
                digest_link=(None if cert is None else
                             f'later mapping: D20-01 hashed SCRATCH/.../certs/{tag}.cert.json by tag after the run'),
                link_first_committed=(None if cert is None else dict(first_commit(INDEXES['D20-01'][0]),
                                                                    file=INDEXES['D20-01'][0])),
                i22_05=None if ref is None else dict(status=ref['status'], timeout=ref['timeout'], verifier=ref['verifier'],
                                                    deposit=ref['deposits']['cert.json']),
                evening_replay=None if (run, tag) not in evening else evening[run, tag]['verifier']))
    assert len(calls) == 9
    run_dates = {run: git('log', '-1', '--format=%cI', rev).strip() for run, (_, rev) in LOGS.items()}
    assert all(run_dates[c['run']] < c['link_first_committed']['date'] for c in calls if c['run'] in LOGS and c['cert'])

    # the two certificates
    with tarfile.open(R / OBJ) as t:
        b_bytes = t.extractfile(B).read()
    a_bytes = members['02582__v7.cert.json']
    assert sha256(b_bytes).hexdigest() == B
    a, b = json.loads(a_bytes), json.loads(b_bytes)
    differ = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    assert differ == ['holes'] and a['cnf_sha256'] == b['cnf_sha256'] == SRC
    key = lambda h: json.dumps(h, sort_keys=True)
    certs = dict(
        A=dict(sha256=A, bytes=len(a_bytes), format=a['format'], cnf_sha256=a['cnf_sha256'], holes=len(a['holes'])),
        B=dict(sha256=B, bytes=len(b_bytes), format=b['format'], cnf_sha256=b['cnf_sha256'], holes=len(b['holes'])),
        fields_that_differ=differ,
        holes_equal_as_sets=sorted(map(key, a['holes'])) == sorted(map(key, b['holes'])),
        holes_that_differ=sum(x != y for x, y in zip(a['holes'], b['holes'])),
        hole_subfields_equal={k: sum(x.get(k) == y.get(k) for x, y in zip(a['holes'], b['holes']))
                              for k in sorted({k for h in a['holes'] + b['holes'] for k in h})},
        local_clause_counts=dict(A=sum(len(h['local']) for h in a['holes']), B=sum(len(h['local']) for h in b['holes'])),
        max_variable=dict(A=max(abs(l) for h in a['holes'] for c in h['local'] for l in c),
                          B=max(abs(l) for h in b['holes'] for c in h['local'] for l in c)),
        other_fields_equal={k: a[k] == b[k] for k in sorted(a) if k != 'holes'})

    # the existing checkers on copies, serially
    checks = []
    with tempfile.TemporaryDirectory() as td:
        for name, raw in (('A', a_bytes), ('B', b_bytes)):
            (Path(td) / f'{name}.cnf').write_bytes(cnf)
            (Path(td) / f'{name}.cert.json').write_bytes(raw)
            for v in ('verify_certificate_v4.py', 'verify_certificate_v11.py'):
                pr = subprocess.run([sys.executable, f'verifier/{v}', str(Path(td) / f'{name}.cert.json')],
                                    capture_output=True, text=True)
                lines = [json.loads(l) if l.startswith('{') else l for l in pr.stdout.splitlines()]
                verdict = [{k: x[k] for k in x if k != 'cpu'} if isinstance(x, dict) else x for x in lines]
                checks.append(dict(cert=name, checker=v, exit=pr.returncode, stdout_without_cpu=verdict))
    assert all(c['exit'] == 0 for c in checks)

    # joins
    noon = pinned('cnf-opus-dec24-noon-review/audit.json')
    p24 = [c for c in pinned('p24-08-unknowns/unknowns.json')['calls'] if c['source'] == SRC]
    complete = {(m['run'], m['call']) for m in noon['matches'] if m['source'] == SRC and m['complete']}
    timed = {(c['run'], c['call']) for c in p24}
    eligible = {(c['run'], f"02582__{c['arm']}") for c in calls if c['timing_eligible']}
    assert timed == eligible == {('S19-02', '02582__v7k23'), ('S19-02', '02582__v7k23t')}
    assert complete == {('K22-04 (Dec 14 review)', f'02582__{a}') for a in ('v7', 'v7j', 'v7k')}
    join = dict(
        complete_witness_calls=sorted(' '.join(k) for k in complete),
        qualifying_time_calls=sorted(' '.join(k) for k in timed),
        same_invocation=len(complete & timed),
        on_source_alone=dict(complete=bool(complete), timed=bool(timed), credited=bool(complete) and bool(timed)),
        noon_review=dict(with_complete_and_time_any_call=noon['with_complete_and_time_any_call'],
                         complete_and_timed_originals=noon['complete_and_timed']['originals']),
        effect='a join on the source digest alone credits 02582 with a complete witness and a qualifying time; per '
               'invocation the complete witness (A, Dec 14) and the timed calls (S19-02) never meet, and the timed '
               'calls carry B, a different certificate known only through a later inventory')
    assert noon['with_complete_and_time_any_call'] - noon['complete_and_timed']['originals'] == 1

    out = dict(source=SRC, id='02582', name=rec['name'], truth='UNSAT', calls=calls,
               dec14_call_order=order, run_commits=run_dates, certs=certs, checks=checks, join=join,
               links=dict(
                   A='execution-bound: check_w6.py hashed the file it had just checked and wrote the digest into '
                     'w6-audit.json; the bytes are in source-witnesses.tar.gz, committed with the record (50f7b5ba1)',
                   B='later mapping: the D17-02 and S19-02 rows hold no digest; D20-01 (97c43c1b5, Dec 20 13:56) '
                     'hashed the host files under each tag after both runs; D20-05 indexed them, D21-01 deposited '
                     'one object for five units, I22-05 copied the mapping',
                   B_includes_a_timeout='D17-02 v7k23 timed out and left a complete certificate (D20-01 '
                                        '"leftover"); its bytes equal those filed under the four certified tags'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'cross_run.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(calls=[(c['run'], c['arm'], c['result'], c['total_cpu'], c['timing_eligible'],
                                  (c['cert'] or '-')[:8]) for c in calls], certs={k: v for k, v in certs.items()
                                  if k not in ('A', 'B')}, checks=[(c['cert'], c['checker'], c['exit']) for c in checks],
                          join=join['on_source_alone']), indent=1))


if __name__ == '__main__':
    main()
