"""U24-04: 02582 as a control for the K20-20 correction.
Inputs (read only, pinned): K20-20's, D17-02's and S19-02's logs; the Dec 14 review's execution record (w6-audit.json)
and its code at 50f7b5ba1; K22-04's index of the Dec 14 trials and their deposited bytes (source-witnesses.tar.gz);
I22-05's index (the timed calls' references and deposits, D21-01's objects.tar.gz); R24-08's reconcile; S24-03 / S24-04
and U24-01 (the revised class); the existing checker records: the noon review's extra.json (verify_certificate_v4 on the
review certificates), the Dec 23 evening audit (verify_certificate_v11 on the timed calls' file sets), E21-11's result
in I22-05, and each row's own replay field.
  rows       every row on 02582 in the three logs, by line: arm, result, route, CPU, replay, qualifying;
  classes    what each kind of call contributes: the review calls a certificate digest written at execution, the two
             over-budget K20-20 rows an input digest in the final event, the timed calls a certificate first hashed
             later; the precedence that keeps 'witness digest';
  certs      the review and timed certificates re-read from their deposits and re-hashed: digests, sizes, fields,
             what differs; the producing route of each;
  checkers   the existing checker outputs on each certificate, read from the records;
  control    on disposable copies: the review and timed certificates exchanged between a review call's name and a timed
             call's name, the input preserved; the existing checker (verify_certificate_v11) run on both copies; the
             per-call digest join run on both.
The only process run is the existing checker on the two disposable copies. No producer or solver is run.
Output: experiments/results/u24-04-02582-control/control.json
Run from the repository root: python3 -m experiments.claude_u24_04_02582_control
Written by Opus (Claude Opus 5.5) for todo.md task U24-04.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'u24-04-02582-control'
SRC = '63d05239a2f3731acc28f496603888b552650cabaf456e6c7c170dfefea52c53'
PINS = {'k20-20-exit-records/runs.jsonl': 'faa7061c294faf2be44b0666a7696a66b6130a68eed3b07541f8088290f98687',
        's19-02-quiet/runs.jsonl': 'c4bfa1fbcc5cd4e70f3b282c82844ed69a2568b0c6d1b0dadc78a814a42a77a4',
        'd17-02-budget/runs.jsonl': '57bbeaed7305eabb8d6e7814de7266786ce2ef36dd76d63864f97438e501dd56',
        'cnf-opus-dec14-review/w6-audit.json': '168e49ea8ccf617dc4c3e6ddd97e98890ab02af745156d8b421672e88b6b463b',
        'k22-04-dec14-index/index.json': '15ccc3248d64fa99afde758957462cdf3380341171358eb196f84646fe309069',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
        's24-03-input-rows/input_rows.json': '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
        's24-04-remaining-scope/scope.json': '8fd5567e5b8e12da3c65f86dae551ae4803a012c452be510a814e478c13ffd33',
        'u24-01-02830-check/check.json': '004fb8a301548f74cc03ad7edb18b57d7782b473de4e46de3da35b73d4bcd95d',
        'cnf-opus-dec24-noon-review/extra.json': 'eaa4888b4ac3bcce80fce6e2d054d5bef4968d775ea22c96534253473a699574',
        'cnf-opus-dec24-noon-review/audit.json': 'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2'}
DEC14 = '50f7b5ba1'


def raw(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return b


def js(p):
    return json.loads(raw(p))


def member(tar, name):
    with tarfile.open(R / tar) as t:
        return t.extractfile(name).read()


def main():
    # every row on 02582 in the three logs
    rows = []
    for p, run in (('d17-02-budget/runs.jsonl', 'D17-02'), ('s19-02-quiet/runs.jsonl', 'S19-02'),
                   ('k20-20-exit-records/runs.jsonl', 'K20-20')):
        for i, line in enumerate(raw(p).splitlines(), 1):
            r = json.loads(line)
            if r['id'] != '02582':
                continue
            ev = (r.get('exit') or {}).get('last_event') or {}
            rows.append(dict(run=run, line=i, arm=r['arm'], result=r['result'], route=r.get('route'),
                             worker_cpu=r.get('worker_cpu'), checker_cpu=r.get('checker_cpu'), total_cpu=r.get('total_cpu'),
                             replay=r.get('replay'), qualifies=bool(r.get('fits_10s')),
                             returncode=(r.get('exit') or {}).get('returncode'), event_sha256=ev.get('sha256')))
    assert len(rows) == 9
    qual = [f"{r['run']} line {r['line']}" for r in rows if r['qualifies']]
    assert qual == ['S19-02 line 5', 'S19-02 line 6']
    k20 = [r for r in rows if r['run'] == 'K20-20' and r['event_sha256']]
    assert [(r['line'], r['event_sha256'] == SRC, r['qualifies']) for r in k20] == [(5, True, False), (6, True, False)]
    assert {r['route'] for r in rows if r['result'] == 'certified'} == {'family_shape'}

    # the review calls: a certificate digest written by the review's own code right after each call
    code = subprocess.run(['git', 'show', f'{DEC14}:experiments/results/cnf-opus-dec14-review/check_w6.py'],
                          capture_output=True, text=True, check=True).stdout
    for s in ("result = aa1.call(policies[name], src, out, prefix)",
              "result['checked_artifact_sha256'] = sha256(cert.read_bytes()).hexdigest()",
              "check = (verify_certificate_v4 if body['format']=='oracle-cert-4' else verify_certificate).verify"):
        assert s in code, s
    audit = {r['id']: r for r in js('cnf-opus-dec14-review/w6-audit.json')['selected_replay']}['02582']
    assert audit['sha256'] == SRC and audit['truth'] is False
    review = {a: dict(result=audit[a]['result'], route=audit[a]['route'], cpu=audit[a]['cpu'],
                      checked_artifact_sha256=audit[a]['checked_artifact_sha256']) for a in ('v7', 'v7j', 'v7k')}
    k4 = [t for t in js('k22-04-dec14-index/index.json')['trials'] if t['original_sha256'] == SRC]
    assert len(k4) == 3 and all(t['witness_sha256'] == review[t['arm']]['checked_artifact_sha256'] and
                                not t['checker_cpu_recorded'] for t in k4)
    rd = {v['checked_artifact_sha256'] for v in review.values()}
    assert len(rd) == 1
    rd = rd.pop()

    # the timed calls: certificate digests from I22-05, measured after the call (D21-01 deposit)
    idx = [r for r in js('i22-05-aggregate-index/index.json')['rows'] if r['source'] == SRC]
    assert len(idx) == 1
    refs = [dict(run=x['run'], call=x['call'], status=x['status'], verifier=x['verifier'], result=x['result'],
                 cert=x['roles']['cert.json'], deposit=x['deposits']['cert.json'][0]) for x in idx[0]['refs']]
    td = {x['cert'] for x in refs}
    assert len(refs) == 5 and len(td) == 1
    td = td.pop()
    assert td != rd

    # both certificates from their deposits
    review_bytes = member('cnf-opus-dec14-review/source-witnesses.tar.gz', '02582__v7.cert.json')
    tar, name = refs[0]['deposit'].split('!')
    timed_bytes = member(tar.split('experiments/results/')[1], name)
    cnf = member('cnf-opus-dec14-review/source-witnesses.tar.gz', '02582.cnf')
    assert sha256(review_bytes).hexdigest() == rd and sha256(timed_bytes).hexdigest() == td and sha256(cnf).hexdigest() == SRC
    a, b = json.loads(review_bytes), json.loads(timed_bytes)
    differ = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    assert differ == ['holes'] and a['cnf_sha256'] == b['cnf_sha256'] == SRC
    hole_diff = [i for i, (x, y) in enumerate(zip(a['holes'], b['holes'])) if x != y]
    lits_same = all(x['lits'] == y['lits'] for x, y in zip(a['holes'], b['holes']))
    local_as_sets = all(sorted(map(json.dumps, x['local'])) == sorted(map(json.dumps, y['local']))
                        for x, y in zip(a['holes'], b['holes']))
    certs = dict(review=dict(sha256=rd, bytes=len(review_bytes), format=a['format'], kind=a['kind'], route='construct (AA1 v7, X149 v7j / v7k)',
                             deposit='cnf-opus-dec14-review/source-witnesses.tar.gz!02582__v7.cert.json (same digest for v7j, v7k)'),
                 timed=dict(sha256=td, bytes=len(timed_bytes), format=b['format'], kind=b['kind'], route='family_shape',
                            deposit=refs[0]['deposit'].split('experiments/results/')[1]),
                 differing_fields=differ, holes=len(a['holes']), holes_differing=len(hole_diff),
                 hole_lits_identical=lits_same, local_clauses_equal_as_sets=local_as_sets,
                 pigeons_identical=a['pigeons'] == b['pigeons'])

    # existing checker outputs, read from the records
    extra = [x for x in js('cnf-opus-dec24-noon-review/extra.json') if x['hashes'].get('cnf') == SRC]
    assert sorted(x['call'] for x in extra) == ['02582__v7', '02582__v7j', '02582__v7k']
    assert all(x['hashes']['cert.json'] == rd and x['verifier'] == 'verify_certificate_v4.py' for x in extra)
    ev = [x for x in js('cnf-opus-dec23-evening-review/audit.json')['verified'] if x['hashes']['cnf'] == SRC]
    assert sorted((x['run'], x['call']) for x in ev) == [('S19-02', '02582__v7k23'), ('S19-02', '02582__v7k23t')]
    assert all(x['hashes']['cert.json'] == td and x['verifier'] == 'verify_certificate_v11.py' for x in ev)
    noon = js('cnf-opus-dec24-noon-review/audit.json')['control_02582']
    assert noon == dict(distinct_json_field='holes', later_deposit=[td], review=[rd], source=SRC)
    checkers = dict(
        review=['Dec 14 check_w6.py: verify_certificate_v4 in the review run, result certified (3 arms)',
                'noon review Dec 24 extra.json: verify_certificate_v4 on the deposited bytes (3 calls)'],
        timed=['row replay cert:ok (D17-02 line 6, S19-02 lines 5-7, K20-20 lines 5-6; verify_certificate_v11)',
               'I22-05: accepted (E21-11 fresh) on all 5 references',
               'Dec 23 evening audit: verify_certificate_v11 on the S19-02 v7k23 / v7k23t file sets'],
        noon_review_control=noon)

    # class precedence
    best = {}
    for p in ('s24-04-remaining-scope/scope.json', 's24-03-input-rows/input_rows.json'):
        for h, r in js(p)['originals'].items():
            best[h] = r['best']
    rec = js('r24-08-portable-reconcile/reconcile.json')
    inv = [x for x in rec['invocations'] if x['source'] == SRC]
    assert SRC not in best and rec['originals'][SRC]['identified'] == 'witness digest'
    assert sorted(x['call'] for x in inv if x['identified'] == 'witness digest') == ['02582__v7', '02582__v7j', '02582__v7k']
    assert all(x['run'] == 'K22-04 (Dec 14 review)' for x in inv if x['identified'] == 'witness digest')
    assert all(x['identified'] == 'neither' for x in inv if x['run'] in ('D17-02', 'S19-02'))
    u01 = js('u24-01-02830-check/check.json')
    assert u01['digest_rows_unchanged']['02582'] == 'witness digest (R24-08)'
    classes = dict(
        revised='witness digest (R24-08), unchanged',
        why=['the review calls (K22-04 trials) carry a certificate digest written by the review code right after each call: witness identified at execution',
             'the two K20-20 rows (lines 5, 6) carry the input digest in the final event; input identity ranks below witness identity',
             'the K20-20 certificates were not retained, so they cannot add a witness digest',
             'the timed calls (S19-02 lines 5, 6) produced a different certificate, first hashed in a later deposit'],
        timed_calls_witness='later deposit only (D21-01); not the review certificate',
        review_calls_timed=False, review_checker_cpu_recorded=False)

    # control: exchange the two certificates between a review name and a timed name, input preserved
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        recorded = {'02582__v7': rd, '02582__v7k23': td}
        swapped = {'02582__v7': timed_bytes, '02582__v7k23': review_bytes}
        ctl = {}
        for nm, body in swapped.items():
            (d / f'{nm}.cnf').write_bytes(cnf)
            (d / f'{nm}.cert.json').write_bytes(body)
            pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / f'{nm}.cert.json')],
                                capture_output=True, text=True)
            got = sha256(body).hexdigest()
            ctl[nm] = dict(cert_now=got, recorded_for_call=recorded[nm], input_preserved=json.loads(body)['cnf_sha256'] == SRC,
                           checker_exit=pr.returncode, checker_accepts=pr.returncode == 0,
                           digest_join=('matches' if got == recorded[nm] else 'mismatch'))
    assert all(v['checker_accepts'] and v['input_preserved'] and v['digest_join'] == 'mismatch' for v in ctl.values())

    out = dict(source=SRC, id='02582', verdict='UNSAT', rows=rows, qualifying=qual, review_calls=review, timed_refs=refs,
               certificates=certs, checkers=checkers, classes=classes,
               control=dict(swap=ctl, reading='the checker accepts both exchanged copies: each is a valid certificate for '
                                              'the same input; only the per-call digest join detects the exchange'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'control.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(qualifying=qual, certificates=certs, control=ctl), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
