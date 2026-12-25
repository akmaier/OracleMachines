"""B25-05: the two answers held only from timed-out calls, 02498 and 02902, checked independently.
Inputs (read only, pinned): U24-08's archive rows; I22-05's references; AJ11's run (the producing record, every arm's
status); F21-06's file check and G22-02's manifest and leftovers bundle (how the files were kept); B25-03's inventory
(every other copy of the same bytes among the 45 deposit files).
  roles      every role named for each original, with its digest, its locations, and whether the certificate names an
             external proof (an oracle-cert-4 capacity_hall certificate names none, so cnf and cert.json are required);
  statuses   every AJ11 arm of both originals: result, CPU, wait, AG1's earlier status, and whether a file was left;
  checks     with the existing verifier/verify_certificate_v11.py only, serially, each in a temporary directory:
               complete copy        cnf + cert.json            -> must print ACCEPT;
               cnf omitted          cert.json only             -> the verifier cannot open the input: unavailable;
               cert.json omitted    cnf only                   -> the verifier cannot open the certificate: unavailable;
               invalid control      one pigeon removed from a copy of the certificate -> REJECT: an invalid proof;
             each outcome is classified from the verifier's own output: ACCEPT, REJECT (invalid), or a missing-file
             error naming the omitted role (unavailable);
  credit     both stay timeout-only: no qualifying timing, no decision credit.
No producer or solver is run. No deposit is written.
Output: experiments/results/b25-05-timeout-only/timeout_only.json
Run from the repository root: python3 -m experiments.claude_b25_05_timeout_only
Written by Opus (Claude Opus 5.5) for todo.md task B25-05.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'b25-05-timeout-only'
VERIFIER = Path('verifier/verify_certificate_v11.py').resolve()
IDS = ('02498', '02902')
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'aj11-quiet-remainder/run.json': 'b459ed299b83d216e2633a19aea92e80903b04f78af421338c5fe73bfecc3716',
        'f21-06-check-files/run.json': 'a266e21865ca6273ef0a542adf6820a706e81846a9aa2f074c1259d983422307',
        'g22-02-unlinked-successes/manifest.json': '2f83d88418b04f92f8d3e4218a3d68818a32ce4e52e6e098f532d88211e66645',
        'g22-02-unlinked-successes/leftovers.tar.gz': '7357c9808e2c4fe6d2242775552d5a08d56bcfc40b2c25f207c44acc66f3dcd2',
        'b25-03-replay-inventory/inventory.json': '76eed5607d96f215fc3fbd45eb4460e54acae76fea8ebc142d3eb483fdf0e0b4'}


def raw(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def js(p):
    return json.loads(raw(p))


def check(files):
    """run the unchanged v11 on whatever roles are present; classify from its own output"""
    with tempfile.TemporaryDirectory() as tmp:
        for name, body in files.items():
            (Path(tmp) / name).write_bytes(body)
        p = subprocess.run([sys.executable, '-I', str(VERIFIER), 'w.cert.json'], cwd=tmp, capture_output=True,
                           text=True, timeout=600)
    out, err = p.stdout.strip(), p.stderr.strip()
    if p.returncode == 0 and out == 'ACCEPT' and not err:
        return dict(outcome='accepted', rc=0, stdout=out)
    if p.returncode != 0 and out.startswith('REJECT') and not err:
        return dict(outcome='invalid', rc=p.returncode, stdout=out)
    last = err.splitlines()[-1] if err else ''
    if p.returncode != 0 and not out and last.startswith('FileNotFoundError'):
        return dict(outcome='unavailable', rc=p.returncode, error=last)
    raise AssertionError((p.returncode, out, err[-300:]))


def main():
    archive = {r['id']: r for r in js('u24-08-archive-table/archive_table.json')['rows']}
    index = {r['source']: r for r in js('i22-05-aggregate-index/index.json')['rows']}
    aj11 = {r['id']: r for r in js('aj11-quiet-remainder/run.json')['rows']}
    f21 = {r['tag']: r for r in js('f21-06-check-files/run.json')['rows']}
    g22 = {c['call']: c for c in js('g22-02-unlinked-successes/manifest.json')['calls']}
    raw('g22-02-unlinked-successes/leftovers.tar.gz')
    with tarfile.open(R / 'g22-02-unlinked-successes/leftovers.tar.gz') as t:
        bundle = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
    inventory = {r['id']: r for r in js('b25-03-replay-inventory/inventory.json')['rows']}

    rows = []
    for i in IDS:
        a = archive[i]
        src = a['source']
        assert a['verdict'] == 'UNSAT' and a['timeout_only'] and not a['timed']
        refs = index[src]['refs']
        assert refs and all(x['timeout'] and x['run'] == 'AJ11' for x in refs)
        roles = {k: v for x in refs for k, v in x['roles'].items()}
        assert all(x['roles'] == roles for x in refs) and set(roles) == {'cnf', 'cert.json'}
        cnf, cert = bundle[roles['cnf']], bundle[roles['cert.json']]
        assert sha256(cnf).hexdigest() == src and sha256(cert).hexdigest() == roles['cert.json']
        c = json.loads(cert)
        assert c['format'] == 'oracle-cert-4' and c['kind'] == 'capacity_hall' and c['cnf_sha256'] == src
        assert 'proof' not in c                       # no external proof role
        locations = {k: sorted({loc.replace(' (gzip)', '').removeprefix('experiments/results/')
                                for x in refs for loc in x['deposits'][k]}) for k in roles}
        reads = [x for x in inventory[i]['reads'] if x['part'] == 'dec23']
        other = {x['role']: x['other_paths_same_bytes'] for x in reads}
        assert {x['sha256'] for x in reads} == set(roles.values())
        # every AJ11 arm
        row = aj11[i]
        assert row['truth'] is False
        arms = {}
        for arm in ('v7k23', 'v7k23t', 'v7k25'):
            tag = f'{i}__{arm}'
            r = row[arm]
            assert r['result'] == 'timeout' and r['answer'] is None and row['ag1'][arm] == 'timeout'
            fr = f21[tag]
            left = g22.get(tag)
            files = {k: v['sha256'] for k, v in fr['files'].items()}
            if left:
                assert {k: v['sha256'] for k, v in left['files'].items()} == files == roles
                assert left['cls'] == 'timeout leftover (no credit)' and left['recorded'] == 'timeout'
            else:
                assert not files
            arms[arm] = dict(result=r['result'], cpu=r['cpu'], waited=r['waited'], ag1=row['ag1'][arm],
                             files_left=bool(files), f21_06_class=fr['class'],
                             i22_05_ref=any(x['call'] == tag for x in refs))
        # checks with the existing verifier
        complete = check({'w.cnf': cnf, 'w.cert.json': cert})
        no_cnf = check({'w.cert.json': cert})
        no_cert = check({'w.cnf': cnf})
        assert complete['outcome'] == 'accepted'
        assert no_cnf['outcome'] == 'unavailable' and "'w.cnf'" in no_cnf['error']
        assert no_cert['outcome'] == 'unavailable' and "'w.cert.json'" in no_cert['error']
        bad = dict(c, pigeons=c['pigeons'][:-1])
        invalid = check({'w.cnf': cnf, 'w.cert.json': json.dumps(bad).encode()})
        assert invalid['outcome'] == 'invalid'
        rows.append(dict(
            id=i, source=src, verdict='UNSAT', name=row['name'],
            roles=dict(cnf=dict(sha256=src, bytes=len(cnf), locations=locations['cnf'], identical_bytes_elsewhere=other['cnf']),
                       cert=dict(sha256=roles['cert.json'], bytes=len(cert), format=c['format'], kind=c['kind'],
                                 pigeons=len(c['pigeons']), holes=len(c['holes']),
                                 locations=locations['cert.json'], identical_bytes_elsewhere=other['cert.json'])),
            external_proof=None, required_roles=['cnf', 'cert.json'],
            aj11_record=f"aj11-quiet-remainder/run.json $.rows[{list(aj11).index(i)}]", arms=arms,
            i22_05_refs=[x['call'] for x in refs],
            checks=dict(complete=complete, cnf_omitted=no_cnf, cert_omitted=no_cert, invalid_certificate_copy=invalid),
            credit=dict(timed=a['timed'], timeout_only=a['timeout_only'], decision='none: every arm timed out')))

    summary = dict(
        originals=len(rows), verifier='verifier/verify_certificate_v11.py (unchanged)',
        outcomes={r['id']: {k: v['outcome'] for k, v in r['checks'].items()} for r in rows},
        arms_with_files={r['id']: sorted(a for a, v in r['arms'].items() if v['files_left']) for r in rows},
        arms_timed_out=sum(len(r['arms']) for r in rows), external_proofs=0,
        rule='accepted = ACCEPT; invalid = REJECT from the verifier; unavailable = the verifier cannot open a required role')
    out = dict(summary=summary, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'timeout_only.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
