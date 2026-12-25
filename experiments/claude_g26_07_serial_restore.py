"""G26-07: restore the serial evidence from the location list, on temporary copies.
The 16 selected serial sets (G26-04 calls.tsv) are rebuilt using only the bytes G26-04's bytes.tsv lists: each role is
read from a listed holder file and member, its stored sha256 and content sha256 checked against the list, and the set
is written to a temporary directory and given to the checker its receipt names (the pinned verify_model.py,
verify_certificate_v11.py), the way the receipts ran it (F25-06's runner, imported unchanged). Where a role has two
independent holders, the set is restored a second time from the other holder. Every restored row keeps the original
historical timing labels of its chosen call from the F25-08 companion (clock class, clock / checker / total as printed);
nothing is timed: checker output has its time fields removed, and no run time is recorded.
Controls on temporary copies, each classed as a missing-file error (the checker stops with FileNotFoundError) or a
semantic failure (the checker reads every file and rejects): missing input (SAT and UNSAT), missing external proof,
wrong model (another call's model; the right model with one variable flipped), wrong external proof and wrong input.
Nothing in the archive is changed: the holder files are hashed before and after.
Outputs: experiments/results/g26-07-serial-restore/{restore.tsv, restore.json}
Run from the repository root: python3 -B -m experiments.claude_g26_07_serial_restore
Written by Opus (Claude Opus 5.5) for todo.md task G26-07.
"""
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

from experiments import claude_f25_06_backup_check as f6

R = Path('experiments/results')
OUT = R / 'g26-07-serial-restore'
PINS = {'g26-04-serial-bytes/bytes.tsv': '0d19e7af1fdd216528da3e97fed5ff8d2d85562c63ac221315760083f736facd',
        'g26-04-serial-bytes/calls.tsv': 'ffdf372ead3740f9fd07feb1502e9aa6857373cd7e25513b7ed1ddd6f2b7f321',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4'}
MODULE = ('experiments/claude_f25_06_backup_check.py', '85cd013e39cffe3717f077120e50a9a735ae6f9162414dfb853d71168c88f879')
LABELS = ['pooled', 'clock_field', 'clock_value', 'checker_value', 'total_field', 'total_value', 'match', 'match_run',
          'match_tag']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def rows(p, delimiter):
    return list(csv.DictReader(io.StringIO(pinned(p).decode()), delimiter=delimiter))


class Listed:
    """Bytes of a listed (holder, member), checked against the list; each holder file opened once."""
    def __init__(self, listing):
        self.listing = listing
        self.cache = {}

    def __call__(self, digest, holder):
        x = self.listing[digest, holder]
        if holder not in self.cache:
            p = R / holder
            if p.name.endswith('.tar.gz'):
                with tarfile.open(p, 'r|*') as t:
                    self.cache[holder] = {i.name: t.extractfile(i).read() for i in t if i.isfile()}
            else:
                self.cache[holder] = {'-': p.read_bytes()}
        b = self.cache[holder][x['member']]
        assert len(b) == int(x['stored_bytes']) and sha256(b).hexdigest() == x['stored_sha256']
        body = gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b
        assert sha256(body).hexdigest() == digest and len(body) == int(x['decoded_bytes'])
        return body


def check(call, roles):
    verifier = 'verifier/' + call['receipt_verifier']
    assert verifier in f6.CHECKERS
    if call['witness_role'] == 'model.json':
        return f6.E2.run('model', roles, verifier=verifier)
    return f6.run_cert(roles, verifier)


def kind(res):
    return {'accepted': 'accepted', 'unavailable': 'missing-file error', 'not accepted': 'semantic failure'}[res]


def main():
    assert sha256(Path(MODULE[0]).read_bytes()).hexdigest() == MODULE[1]
    for p, h in f6.CHECKERS.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    listing, holders = {}, {}
    for r in rows('g26-04-serial-bytes/bytes.tsv', '\t'):
        listing[r['digest'], r['holder']] = r
        holders.setdefault(r['digest'], []).append(r['holder'])
    calls = rows('g26-04-serial-bytes/calls.tsv', '\t')
    companion = {r['id']: r for r in rows('f25-08-companion/companion.csv', ',') if r['pooled'].startswith('serial')}
    assert len(calls) == len(companion) == 16
    files = sorted({h for hs in holders.values() for h in hs})
    before = {f: sha256((R / f).read_bytes()).hexdigest() for f in files}
    get = Listed(listing)

    def roles_of(c, pick=0):
        need = {'cnf': c['input'], c['witness_role']: c['witness']}
        if c['external_proof']:
            need['rup'] = c['external_proof']
        used = {k: sorted(holders[d])[min(pick, len(holders[d]) - 1)] for k, d in need.items()}
        return {k: get(d, used[k]) for k, d in need.items()}, used

    restored = []
    for c in calls:
        comp = companion[c['id']]
        assert comp['position'] == c['position'] and comp['receipt_call'] == c['receipt_call']
        two = any(len(holders[d]) > 1 for d in (c['input'], c['witness'], c['external_proof']) if d)
        for pick in ((0, 1) if two else (0,)):
            roles, used = roles_of(c, pick)
            res = check(c, roles)
            assert res['result'] == 'accepted' and res['rc'] == 0, (c['id'], pick, res)
            restored.append(dict(id=c['id'], verdict=c['verdict'], restore='first holder' if pick == 0 else
                                 'second holder', verifier=c['receipt_verifier'], result=res['result'],
                                 output=' | '.join(res['output']),
                                 read_from=';'.join(f'{k}={used[k]}' for k in sorted(used)),
                                 **{'historical_' + k: comp[k] for k in LABELS}))

    by = {c['id']: c for c in calls}

    def roles(i):
        return roles_of(by[i])[0]
    controls = []

    def control(name, call, rs, expect):
        res = check(call, rs)
        assert kind(res['result']) == expect, (name, res)
        controls.append(dict(case=name, id=call['id'], verifier=call['receipt_verifier'], roles=sorted(rs),
                             result=res['result'], classed=kind(res['result']), rc=res['rc'], output=res['output']))

    r = roles('02401')
    control('missing input (SAT 02401: no w.cnf)', by['02401'], {k: v for k, v in r.items() if k != 'cnf'},
            'missing-file error')
    r = roles('02774')
    control('missing input (UNSAT 02774: no w.cnf)', by['02774'], {k: v for k, v in r.items() if k != 'cnf'},
            'missing-file error')
    r = roles('992c071e4b8fe218')
    control('missing external proof (992c071e: no rup under the certificate\'s proof name)', by['992c071e4b8fe218'],
            {k: v for k, v in r.items() if k != 'rup'}, 'missing-file error')
    r = dict(roles('02401'))
    r['model.json'] = roles('03446')['model.json']
    control('wrong model (02401 with 03446\'s model: cnf_sha256 of another input)', by['02401'], r,
            'semantic failure')
    r = dict(roles('02401'))
    model = json.loads(r['model.json'])
    flipped = None
    for v in sorted(model['true'])[:50]:
        m2 = dict(model, true=[x for x in model['true'] if x != v])
        res = check(by['02401'], dict(r, **{'model.json': json.dumps(m2).encode()}))
        if res['result'] == 'not accepted':
            flipped = v
            break
    assert flipped is not None
    m2 = dict(model, true=[x for x in model['true'] if x != flipped])
    control(f'wrong model (02401 with variable {flipped} flipped to false)', by['02401'],
            dict(r, **{'model.json': json.dumps(m2).encode()}), 'semantic failure')
    r = dict(roles('992c071e4b8fe218'))
    r['rup'] = roles('a2e7b37318bada8d')['rup']
    control('wrong external proof (992c071e with a2e7b373\'s rup under its proof name)', by['992c071e4b8fe218'], r,
            'semantic failure')
    r = dict(roles('02774'))
    r['cnf'] = roles('02776')['cnf']
    control('wrong input (02774\'s certificate with 02776\'s cnf)', by['02774'], r, 'semantic failure')

    after = {f: sha256((R / f).read_bytes()).hexdigest() for f in files}
    assert before == after
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'restore.tsv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(restored[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(restored)
    out = dict(task='G26-07', inputs=PINS, module=dict(zip(('path', 'sha256'), MODULE)), checkers=f6.CHECKERS,
               holder_files_unchanged=after,
               summary=dict(calls=len(calls), restores=len(restored),
                            accepted=sum(r['result'] == 'accepted' for r in restored),
                            second_holder=[r['id'] for r in restored if r['restore'] == 'second holder'],
                            controls={c['case']: c['classed'] for c in controls}),
               restored=restored, controls=controls,
               timing='historical labels only (F25-08 companion); no time measured or kept')
    (OUT / 'restore.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(out['summary'], indent=1))
    for c in controls:
        print(c['classed'], '|', c['case'], '|', c['output'])


if __name__ == '__main__':
    main()
