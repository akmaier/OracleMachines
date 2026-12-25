"""C25-07: a portable manifest of checked evidence for the 312 archived originals.
Combines A25-01's companion lookup (archive_table_links.csv, one row per original) with the replay receipts of the Dec 24
noon replay (Dec 23 noon replay.json, Dec 24 noon extra.json, Dec 16 noon proof-audit.jsonl / proof-checks.json) in a
separate manifest. For each original it names one existing accepted complete set:
  receipt    the record that accepted it: file and JSON path (or line), run and call, verifier;
  verifier   the tracked checker file and the invocation the replay used;
  roles      every role the checker needs (cnf, model.json or cert.json, and an external rup when the certificate names
             one), each with its sha256, the deposited location the replay read (file and member, whether stored gzip,
             the stored sha256) and every other location holding the same bytes among I22-05's 45 files; members that
             I22-05 does not list are marked with C25-01's lookup.
Choice of the set: the Dec 23 noon replay record (258 originals), else the Dec 16 noon bare proof (12), else the first
accepted extra.json record (42). The count of other accepted sets is kept.
Checks: the companion row agrees on source, verdict and timing; the receipt's hashes equal the set; each role's stored
bytes are re-read from its deposit and hash (after gunzip where stored gzip) to the role digest; the set has every role
its checker reads. No witness payload is copied, no historical table is changed, nothing is run.
Output: experiments/results/c25-07-portable-manifest/manifest.json and manifest.csv
Run from the repository root: python3 -m experiments.claude_c25_07_portable_manifest
Written by Opus (Claude Opus 5.5) for todo.md task C25-07.
"""
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

import experiments.claude_b25_03_replay_inventory as B03

R = Path('experiments/results')
OUT = R / 'c25-07-portable-manifest'
COMPANION = 'a25-01-auditable-table/archive_table_links.csv'
PINS = {COMPANION: 'ffab545cd776c8b4092647b18e73c60c876c79c0b040909d0dd7ecf592eb0396',
        'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'cnf-opus-dec24-noon-review/extra.json': 'eaa4888b4ac3bcce80fce6e2d054d5bef4968d775ea22c96534253473a699574',
        'cnf-opus-dec16-noon/proof-audit.jsonl': '77f95361f69e1fdc68c1e1a41f26cb3a5998fe68149f85232781b5fd7c285379',
        'cnf-opus-dec16-noon/proof-checks.json': 'cfab529b5865229e5e0388120e864bced1ff0653b9bede5e335aaed59d2ce249',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'c25-01-unlisted-lookup/lookup.json': 'e796462dad51b59f47a20c28f190e494abc8854d0d7f4264728b11bce5903302'}
VERIFIERS = {'verify_model.py': 'verifier/verify_model.py',
             'verify_certificate_v11.py': 'verifier/verify_certificate_v11.py',
             'verify_certificate_v13.py': 'verifier/verify_certificate_v13.py',
             'verify_certificate_v4.py': 'verifier/verify_certificate_v4.py',
             'check_saved.check (check_rup)': 'experiments/results/cnf-opus-dec16-noon/check_saved.py'}
INVOKE = {'replay': 'python3 -I <verifier> w.<witness role> in a directory holding w.cnf, w.<witness role> and, when the '
                    'certificate names a proof, that .rup file (Dec 23 noon replay.py verify())',
          'v4': 'python3 -I verifier/verify_certificate_v4.py w.cert.json beside w.cnf (Dec 24 noon check_reviews.py)',
          'proof': 'check_saved.check(row) with proofs/<id>.cnf and proofs/<id>.rup.gz beside check_saved.py (Dec 16 noon)'}


def raw(p):
    b = (R / p).read_bytes()
    h = sha256(b).hexdigest()
    assert h == PINS[p], p
    return b


def stored(files):
    """(file, member) -> (stored sha256, gzip, sha256 of the bytes the checker reads); digest -> locations"""
    loc, where = {}, defaultdict(list)
    for f in files:
        p = R / f
        if p.name.endswith(('.tar.gz', '.tgz', '.tar')):
            with tarfile.open(p) as t:
                items = [(m.name, t.extractfile(m).read()) for m in t if m.isfile()]
        else:
            items = [(None, p.read_bytes())]
        for m, b in items:
            gz = b.startswith(b'\x1f\x8b')
            d = sha256(gzip.decompress(b) if gz else b).hexdigest()
            loc[(f, m)] = (sha256(b).hexdigest(), gz, d)
            where[d].append(f if m is None else f'{f}!{m}')
    return loc, where


def main():
    companion = {r['source']: (n, r) for n, r in enumerate(csv.DictReader(io.StringIO(raw(COMPANION).decode())), start=2)}
    archive = {r['source']: r for r in json.loads(raw('u24-08-archive-table/archive_table.json'))['rows']}
    dec23_receipts = json.loads(raw('cnf-opus-dec23-noon-review/replay.json'))['records']
    extra_receipts = json.loads(raw('cnf-opus-dec24-noon-review/extra.json'))
    audit_lines = raw('cnf-opus-dec16-noon/proof-audit.jsonl').decode().splitlines()
    proof_checks = {c['sha256']: c for c in json.loads(raw('cnf-opus-dec16-noon/proof-checks.json'))}
    unlisted = {(r['container'].removeprefix(str(R) + '/'), r['member']) for r in json.loads(raw('c25-01-unlisted-lookup/lookup.json'))['lookup']}
    assert companion.keys() == archive.keys() and len(archive) == 312

    index = json.loads(raw('i22-05-aggregate-index/index.json'))['rows']
    files = sorted({B03.rel(loc.removesuffix(' (gzip)').split('!')[0]) for r in index for x in r['refs']
                    for locs in x.get('deposits', {}).values() for loc in locs})
    assert len(files) == 45
    loc, where = stored(files)

    dec23, extra, proofs = B03.follow()     # the replay's accepted checks with the location each role was read at
    by_source = defaultdict(list)
    for r in dec23 + proofs + extra:        # order of preference
        by_source[r['source']].append(r)
    assert by_source.keys() == archive.keys()

    def receipt(r):
        hashes = {k: v['sha256'] for k, v in r['roles'].items()}
        if r['part'] == 'dec23':
            x = dec23_receipts[r['source']]
            assert x['hashes'] == hashes and x['verifier'] == r['verifier']
            return dict(file=f'{R}/cnf-opus-dec23-noon-review/replay.json', path=f"$.records['{r['source']}']",
                        run=x['run'], call=x['call'], recorded_timeout=x['timeout'], invocation=INVOKE['replay'])
        if r['part'] == 'extra':
            i = next(i for i, x in enumerate(extra_receipts) if x['hashes'] == hashes and x['verifier'] == r['verifier'])
            x = extra_receipts[i]
            return dict(file=f'{R}/cnf-opus-dec24-noon-review/extra.json', path=f'$[{i}]', run=x['run'], call=x['call'],
                        invocation=INVOKE['v4' if r['verifier'] == 'verify_certificate_v4.py' else 'replay'])
        n = next(n for n, s in enumerate(audit_lines, 1) if json.loads(s)['sha256'] == r['source'])
        row = json.loads(audit_lines[n - 1])
        assert row['proof_sha256'] == hashes['rup'] and proof_checks[r['source']]['positive']
        return dict(file=f'{R}/cnf-opus-dec16-noon/proof-audit.jsonl', path=f'line {n}', run='AC1 (Dec 16 noon proofs)',
                    call=row['id'], check_record=f"{R}/cnf-opus-dec16-noon/proof-checks.json $[id={row['id']}]",
                    invocation=INVOKE['proof'])

    manifest, flat = [], []
    for h in sorted(archive, key=lambda h: archive[h]['id']):
        a, (line, c) = archive[h], companion[h]
        assert c['id'] == a['id'] and c['verdict'] == a['verdict'] and c['timed'] == str(a['timed'])
        r = by_source[h][0]
        assert r['label'] == a['verdict'] and r['roles']['cnf']['sha256'] == h
        need = {'cnf', 'model.json'} if a['verdict'] == 'SAT' else {'cnf', 'cert.json'} | ({'rup'} if 'rup' in r['roles'] else set())
        if r['part'] == 'proofs':
            need = {'cnf', 'rup'}
        assert set(r['roles']) == need, (a['id'], set(r['roles']))
        roles = {}
        for role, x in sorted(r['roles'].items()):
            s, gz, d = loc[(x['file'], x['member'])]
            assert d == x['sha256']
            here = x['file'] if x['member'] is None else f"{x['file']}!{x['member']}"
            roles[role] = dict(sha256=d, deposit=f"{R}/{x['file']}", member=x['member'], stored_gzip=gz, stored_sha256=s,
                               listed_in_i22_05=(x['file'], x['member']) not in unlisted,
                               other_locations=sorted(set(where[d]) - {here}))
        if a['verdict'] == 'UNSAT' and r['part'] != 'proofs':
            b = _member(r['roles']['cert.json'])
            cert = json.loads(gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b)
            proof = cert.get('proof') if isinstance(cert.get('proof'), str) else None
            assert (proof is not None) == ('rup' in roles)
            if proof:
                roles['rup']['file_name_for_checker'] = proof
        rec = receipt(r)
        entry = dict(id=a['id'], source=h, verdict=a['verdict'], timed=a['timed'], timeout_only=a['timeout_only'],
                     companion=dict(file=f'{R}/{COMPANION}', line=line),
                     set=dict(part=r['part'], verifier=VERIFIERS[r['verifier']], receipt=rec, roles=roles),
                     other_accepted_sets=len({tuple(sorted((k, v['sha256']) for k, v in o['roles'].items())) for o in by_source[h][1:]}
                                             - {tuple(sorted((k, v['sha256']) for k, v in r['roles'].items()))}))
        manifest.append(entry)
        for role, x in roles.items():
            flat.append([a['id'], h, a['verdict'], a['timed'], r['part'], VERIFIERS[r['verifier']], rec['file'], rec['path'],
                         role, x['sha256'], x['deposit'], x['member'] or '', x['stored_gzip'], x['listed_in_i22_05'],
                         len(x['other_locations'])])

    assert all(Path(v).exists() for v in {e['set']['verifier'] for e in manifest})
    summary = dict(
        originals=len(manifest), SAT=sum(e['verdict'] == 'SAT' for e in manifest), UNSAT=sum(e['verdict'] == 'UNSAT' for e in manifest),
        timed=sum(e['timed'] for e in manifest), timeout_only=sorted(e['id'] for e in manifest if e['timeout_only']),
        sets_by_part=dict(Counter(e['set']['part'] for e in manifest)),
        sets_by_verifier=dict(Counter(e['set']['verifier'] for e in manifest)),
        roles=len(flat), roles_by_name=dict(Counter(f[8] for f in flat)),
        deposits_used=sorted({f[10] for f in flat}), deposits_used_n=len({f[10] for f in flat}),
        roles_at_unlisted_members=sum(not f[13] for f in flat),
        roles_with_another_location=sum(f[14] > 0 for f in flat),
        originals_with_other_accepted_sets=sum(e['other_accepted_sets'] > 0 for e in manifest),
        payloads_copied=0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'manifest.json').write_text(json.dumps(dict(summary=summary, manifest=manifest), indent=1, sort_keys=True) + '\n')
    with open(OUT / 'manifest.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['id', 'source', 'verdict', 'timed', 'part', 'verifier', 'receipt_file', 'receipt_path', 'role', 'sha256',
                    'deposit', 'member', 'stored_gzip', 'listed_in_i22_05', 'other_locations'])
        w.writerows(flat)
    print(json.dumps(summary, indent=1, sort_keys=True))


def _member(x):
    p = R / x['file']
    if x['member'] is None:
        return p.read_bytes()
    with tarfile.open(p) as t:
        return t.extractfile(x['member']).read()


if __name__ == '__main__':
    main()
