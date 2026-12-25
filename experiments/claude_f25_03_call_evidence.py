"""F25-03: the witness file versus the complete evidence of each timed call.
For each of the 215 chosen calls (E25-05) the selected set names the roles a check needs: the input (cnf), a model
(SAT) or a certificate (UNSAT), and an external proof when the certificate names one. For every role this module
records whether the call's original log fixes its bytes and how:
  logged          a full digest of the role in the row (F25-01's columns: top-level or nested input, witness);
  via witness     the input digest written inside a logged witness file (`cnf_sha256` of a model or certificate whose
                  sha256 the log holds; the file's bytes are read from its deposit and rehashed);
  name prefix     K20-21's 16-hex `name`, a prefix of the input digest, not a digest;
  later only      the digest exists only in the Dec 23 evening review's retained record of that run and tag.
An external proof is named by the certificate's `proof` field (a file name, no digest) and is never fixed by the log.
Exit recording comes from the row (only K20-20 has exit records, none chosen). The same classification is applied to
all 282 positions and compared with the Dec 24 evening and midnight checks.
Claims are judged by one rule: a call's evidence is complete in its log only if every required role is fixed by the log.
A certificate-only claim is therefore rejected whenever the certificate names an external proof. Controls run on
disposable copies: the claim for the two chosen K20-21 certificate calls; a certificate digest added to a K20-22 log row
for a certificate without and with an external proof; and a certificate copy with its proof field removed.
F25-01's module is imported unchanged; no earlier file is rewritten. No producer, solver or checker is run.
Outputs: experiments/results/f25-03-call-evidence/{call_evidence.csv, call_evidence.json}
Run from the repository root: python3 -m experiments.claude_f25_03_call_evidence
Written by Opus (Claude Opus 5.5) for todo.md task F25-03.
"""
from collections import Counter
import copy
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import tarfile
import tempfile

from experiments import claude_f25_01_digest_columns as f1

R = Path('experiments/results')
OUT = R / 'f25-03-call-evidence'
PINS = {'f25-01-digest-columns/digest_columns.csv': '16b9fd0244442c2d73058acaa06f419838253bc359e434c1226c536ac645a07c',
        'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'e25-05-timing-companion/timing_companion.csv':
            '00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'cnf-opus-dec24-evening-review/audit.json': '045d4bae28d3e43def650dbf4c84e5aa87239021839ce98cef9bc2c9d42b7ac7',
        'cnf-opus-dec24-midnight-review/audit.json': '0142465a4e35f5daf122d50ab695796c398523a768f43c707e1ab29e1f86d846',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483'}
MODULE_F25_01 = '92bb2d427ffcbc249bfb01317408bedd28baf68d7b43ece6a5736fc50fa09599'


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def table(p, key):
    rows = list(csv.DictReader(io.StringIO(pinned(p).decode())))
    out = {r[key]: r for r in rows}
    assert len(out) == len(rows)
    return out


TARS = {}


def member_bytes(role):
    """Bytes of one role from its manifest deposit, rehashed."""
    dep = Path(role['deposit'])
    if dep.name.endswith('.tar.gz') or dep.name.endswith('.tar'):
        if dep not in TARS:
            with tarfile.open(dep) as t:
                TARS[dep] = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
        b = TARS[dep][role['member']]
    else:
        b = dep.read_bytes()
    assert sha256(b).hexdigest() == role['stored_sha256']
    if role['stored_gzip']:
        b = gzip.decompress(b)
    assert sha256(b).hexdigest() == role['sha256']
    return b


def external(w):
    """A certificate names an external proof by file name; oracle-cert-13 carries its proof inline."""
    return isinstance(w.get('proof'), str) and w['proof'].endswith('.rup')


def evidence(col, roles, wfile, retained, exit_recorded):
    """Per-role status for one call. `roles`: role -> digest required; `wfile`: parsed witness file or None."""
    wrole = 'model.json' if 'model.json' in roles else 'cert.json'
    logged_w = col['witness_sha256']
    st = {}
    if col['top_input_sha256'] or col['nested_input_sha256']:
        st['cnf'] = 'logged'
    elif logged_w and wfile and wfile.get('cnf_sha256') == roles['cnf']:
        st['cnf'] = 'via witness'
    elif col['name_prefix']:
        st['cnf'] = 'name prefix'
    else:
        st['cnf'] = 'later only' if retained else 'not identified'
    st[wrole] = 'logged' if logged_w else 'later only' if retained else 'not identified'
    if 'rup' in roles:
        st['rup'] = 'later only' if retained else 'not identified'
    complete = all(v in ('logged', 'via witness') for v in st.values())
    if complete:
        cls = 'complete in log'
    elif logged_w:
        cls = 'witness in log, external proof later' if 'rup' in roles else 'witness in log, input not fixed'
    elif st['cnf'] == 'logged':
        cls = 'input in log only'
    else:
        cls = 'no role in log'
    return dict(input=st['cnf'], witness_role=wrole, witness=st[wrole], proof=st.get('rup', 'none required'),
                exit_recorded='yes' if exit_recorded else 'no', evidence=cls)


def judge(claim, row):
    """Accept or reject a completeness claim about one call from its row of call_evidence."""
    if claim == 'certificate identifies the complete evidence':
        if row['witness_role'] != 'cert.json' or row['witness'] != 'logged':
            return 'rejected', 'no certificate digest in the log'
        if row['proof'] != 'none required':
            return 'rejected', f"the certificate names external proof {row['proof_name']}; the log has no proof digest"
        if row['input'] not in ('logged', 'via witness'):
            return 'rejected', 'input not fixed by the log'
        return 'accepted', 'certificate and its input fixed by the log; no external proof'
    raise ValueError(claim)


def main():
    assert sha256(Path(f1.__file__).read_bytes()).hexdigest() == MODULE_F25_01
    cols = table('f25-01-digest-columns/digest_columns.csv', 'position')
    positions = table('e25-05-timing-companion/positions.csv', 'position')
    chosen = table('e25-05-timing-companion/timing_companion.csv', 'match_position')
    manifest = {m['source']: m for m in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    verified = json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']
    retained = {(v['run'], v['call'], v['hashes']['cnf']): v['hashes'] for v in verified}
    dec24e = json.loads(pinned('cnf-opus-dec24-evening-review/audit.json'))
    dec24m = json.loads(pinned('cnf-opus-dec24-midnight-review/audit.json'))
    assert len(cols) == len(positions) == 282 and len(chosen) == 215

    # witness files of the selected sets: read, rehash, parse
    wfiles = {}
    for src, m in manifest.items():
        for role in ('model.json', 'cert.json'):
            if role in m['set']['roles']:
                r = m['set']['roles'][role]
                wfiles[r['sha256']] = json.loads(member_bytes(r))
    no_witness = []
    for m in manifest.values():
        roles = {a: b['sha256'] for a, b in m['set']['roles'].items()}
        if 'model.json' not in roles and 'cert.json' not in roles:
            no_witness.append(dict(id=m['id'], roles=sorted(roles), timed=m['timed']))
            continue
        w = wfiles[roles.get('model.json') or roles['cert.json']]
        assert w['cnf_sha256'] == roles['cnf']
        if 'cert.json' in roles:
            assert ('rup' in roles) == external(w), m['id']
            assert 'rup' not in roles or roles['rup'] not in json.dumps(w)
    proof_named = Counter('external proof file' if external(w) else 'inline proof' if 'proof' in w else 'no proof field'
                          for w in wfiles.values() if w['format'].startswith('oracle-cert'))

    def build(cols, retained_map):
        rows = []
        for loc, p in positions.items():
            c = cols[loc]
            m = manifest[p['source']]
            sel = {a: b['sha256'] for a, b in m['set']['roles'].items()}
            ret = retained_map.get((p['run'], p['tag'], p['source']))
            roles = dict(ret) if ret else sel
            wrole = 'model.json' if 'model.json' in roles else 'cert.json'
            wd = c['witness_sha256'] or roles[wrole]
            wfile = wfiles.get(wd)
            if c['witness_sha256'] and wfile is None:
                raise AssertionError(f'{loc}: logged witness bytes not read')
            e = evidence(c, roles, wfile if c['witness_sha256'] else None, ret, p['exit'] != 'not recorded')
            proof_name = wfile['proof'] if wrole == 'cert.json' and wfile and external(wfile) else ''
            rows.append(dict(position=loc, id=p['id'], verdict=m['verdict'], run=p['run'], tag=p['tag'], cls=p['cls'],
                             chosen='yes' if loc in chosen else 'no', **e, proof_name=proof_name,
                             cnf_sha256=roles['cnf'], witness_sha256=roles[wrole], proof_sha256=roles.get('rup', ''),
                             logged_digests=';'.join(f for f in ('top_input', 'nested_input', 'witness')
                                                     if c[f + '_sha256']),
                             later_digests=';'.join(sorted(ret)) if ret else '',
                             witness_names_input='yes' if (wfile or {}).get('cnf_sha256') == roles['cnf'] else
                             ('not read' if wfile is None else 'no')))
        return rows

    # the 4 different-set K20-21 certificates are not in the manifest; read them from E25-01's member index
    members = list(csv.DictReader(io.StringIO(pinned('e25-01-backup-index/members.tsv').decode()), delimiter='\t'))
    for loc, c in cols.items():
        d = c['witness_sha256']
        if d and d not in wfiles:
            hit = next(m for m in members if m['content_sha256'] == d)
            role = dict(deposit=hit['deposit'], member=hit['member'], stored_sha256=hit['stored_sha256'],
                        stored_gzip=hit['stored_sha256'] != hit['content_sha256'], sha256=d)
            wfiles[d] = json.loads(member_bytes(role))
    rows = build(cols, retained)
    by = {r['position']: r for r in rows}
    ch = [by[k] for k in chosen]

    # expected structure
    ev = Counter(r['evidence'] for r in ch)
    assert ev == {'no role in log': 208, 'input in log only': 3, 'complete in log': 2,
                  'witness in log, external proof later': 2}
    assert all(r['exit_recorded'] == 'no' for r in ch)
    assert all(r['witness_names_input'] == 'yes' for r in rows if r['witness'] == 'logged')
    all_ev = Counter(r['evidence'] for r in rows)
    assert sum(r['exit_recorded'] == 'yes' for r in rows) == 5
    by_v = Counter((r['verdict'], r['evidence']) for r in ch)
    assert by_v[('SAT', 'complete in log')] == 2 and by_v[('UNSAT', 'witness in log, external proof later')] == 2
    # Dec 24 checks
    assert Counter(r['verdict'] for r in rows if r['witness'] == 'logged') == dec24m['logged_digest_calls']
    assert Counter(r['verdict'] for r in {r['id']: r for r in rows if r['witness'] == 'logged'}.values()) == \
        dec24m['logged_digest_inputs']
    assert Counter(r['verdict'] for r in {r['id']: r for r in rows if r['witness'] == 'logged' and r['chosen'] == 'yes'}
                   .values()) == dec24m['logged_digest_inputs']
    assert Counter(r['run'] for r in rows if r['input'] == 'logged') == dec24e['input_rows']['qualifying_digest_rows']
    inputs_logged = {(r['id'], r['verdict']) for r in rows if r['input'] == 'logged'}
    q = dec24e['input_rows']['counts']['timed_215']['qualifying_events_only']['producing row']
    assert Counter(v for _, v in inputs_logged) == {k: q[k] for k in ('SAT',) if q[k]} and q['UNSAT'] == 0
    assert sum(r['later_digests'] == '' for r in rows) == dec24m['unindexed'] == 30
    assert Counter(r['verdict'] for r in ch) == dec24m['timed']
    serial = {(r['id'], r['verdict']) for r in ch if r['run'] != 'K20-22'}
    assert Counter(v for _, v in serial) == dec24m['serial_in_selection']

    # claims and controls
    claim = 'certificate identifies the complete evidence'
    cert_calls = [r for r in ch if r['witness_role'] == 'cert.json' and r['witness'] == 'logged']
    verdicts = [dict(position=r['position'], id=r['id'], claim=claim, result=judge(claim, r)[0],
                     reason=judge(claim, r)[1]) for r in cert_calls]
    assert len(verdicts) == 2 and all(v['result'] == 'rejected' and 'external proof' in v['reason'] for v in verdicts)

    def with_logged_cert(loc):
        """A disposable copy of K20-22's log with the selected certificate digest added to one row."""
        log = positions[loc]['log']
        tmp = Path(tempfile.mkdtemp(prefix='f25-03-'))
        try:
            dst = tmp / log
            dst.parent.mkdir(parents=True)
            shutil.copyfile(R / log, dst)
            obj = json.loads(dst.read_bytes())
            i = int(loc.rsplit('[', 1)[1][:-1])
            obj['y2018']['rows'][i]['witness_sha256'] = by[loc]['witness_sha256']
            dst.write_text(json.dumps(obj))
            raw = f1.parse(log, dst.read_bytes())
        finally:
            shutil.rmtree(tmp)
        c, errs = f1.derive(raw[loc], positions[loc], f1.Archive())
        assert not errs, errs
        r = build({**cols, loc: {k: str(v) for k, v in c.items()}}, retained)
        r = next(x for x in r if x['position'] == loc)
        return dict(position=loc, id=r['id'], proof=r['proof'], evidence=r['evidence'],
                    claim=judge(claim, r)[0], reason=judge(claim, r)[1])

    no_rup = next(r['position'] for r in ch if r['run'] == 'K20-22' and r['verdict'] == 'UNSAT'
                  and r['proof'] == 'none required')
    with_rup = next(r['position'] for r in ch if r['run'] == 'K20-22' and r['verdict'] == 'UNSAT'
                    and r['proof'] != 'none required')
    pos_ctl = with_logged_cert(no_rup)
    neg_ctl = with_logged_cert(with_rup)
    assert pos_ctl['claim'] == 'accepted' and pos_ctl['evidence'] == 'complete in log'
    assert neg_ctl['claim'] == 'rejected' and neg_ctl['evidence'] == 'witness in log, external proof later'

    # a certificate copy with its proof field removed no longer has the logged digest
    r0 = cert_calls[0]
    w = copy.deepcopy(wfiles[r0['witness_sha256']])
    del w['proof']
    tmp = Path(tempfile.mkdtemp(prefix='f25-03-'))
    try:
        (tmp / 'w.cert.json').write_text(json.dumps(w))
        edited = sha256((tmp / 'w.cert.json').read_bytes()).hexdigest()
    finally:
        shutil.rmtree(tmp)
    stripped = dict(position=r0['position'], id=r0['id'], logged=r0['witness_sha256'], edited_copy=edited,
                    result='rejected' if edited != cols[r0['position']]['witness_sha256'] else 'accepted',
                    reason='the edited certificate is not the file whose digest the log holds')
    assert stripped['result'] == 'rejected'

    OUT.mkdir(parents=True, exist_ok=True)
    keys = list(rows[0])
    with (OUT / 'call_evidence.csv').open('w', newline='') as f:
        wr = csv.DictWriter(f, keys, lineterminator='\n')
        wr.writeheader()
        wr.writerows(sorted(rows, key=lambda r: (r['chosen'] != 'yes', r['position'])))
    roles_needed = Counter(('cnf+' + r['witness_role'] + ('+rup' if r['proof'] != 'none required' else ''))
                           for r in ch)
    result = dict(
        task='F25-03', inputs=PINS, f25_01_module=MODULE_F25_01,
        witness_files_read=len(wfiles), manifest_sets_without_witness_role=no_witness, certificates_naming_a_proof=dict(proof_named),
        chosen=dict(calls=len(ch), roles_needed=dict(roles_needed),
                    evidence={f'{v} {k}': n for (v, k), n in sorted(by_v.items())},
                    input=dict(Counter(r['input'] for r in ch)), witness=dict(Counter(r['witness'] for r in ch)),
                    proof=dict(Counter(r['proof'] for r in ch)), exit_recorded=dict(Counter(r['exit_recorded']
                                                                                         for r in ch))),
        all_282=dict(evidence=dict(all_ev), input=dict(Counter(r['input'] for r in rows)),
                     witness=dict(Counter(r['witness'] for r in rows)), proof=dict(Counter(r['proof'] for r in rows)),
                     exit_recorded=dict(Counter(r['exit_recorded'] for r in rows)),
                     by_class={f'{c} {e}': n for (c, e), n in sorted(Counter((r['cls'], r['evidence'])
                                                                              for r in rows).items())}),
        complete_in_log=[dict(position=r['position'], id=r['id'], chosen=r['chosen'], witness=r['witness_sha256'])
                         for r in rows if r['evidence'] == 'complete in log'],
        dec24=dict(logged_digest_calls=dec24m['logged_digest_calls'], logged_digest_inputs=dec24m['logged_digest_inputs'],
                   qualifying_digest_rows=dec24e['input_rows']['qualifying_digest_rows'],
                   timed_215_producing_row=q, unindexed=dec24m['unindexed'],
                   serial_in_selection=dec24m['serial_in_selection'], result='equal'),
        claims=verdicts,
        controls=[dict(control='certificate digest added to a K20-22 row, no external proof', **pos_ctl),
                  dict(control='certificate digest added to a K20-22 row, external proof', **neg_ctl),
                  dict(control='certificate copy with its proof field removed', **stripped)])
    (OUT / 'call_evidence.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(chosen=result['chosen'], all_282=result['all_282']['evidence']), indent=1))


if __name__ == '__main__':
    main()
