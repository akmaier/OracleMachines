"""E25-03: the four G22-11 replacements, replayed.
D25-01 found that adding G22-11 (g22-11-aj5-replication/bundles.tar.gz) to the export makes four more originals
survive every single omission: random3__164_15, random3__200_22 and random3__200_24 (UNSAT, Dec 16 noon proofs) and
random3__200_0 (SAT, Dec 24 noon extra). For each, this script
  locations  records every holder of each selected role in the 43-deposit option (E25-01 members.tsv): deposit,
             member, stored bytes, stored and content sha256;
  exclusion  removes the primary files (all option holders other than G22-11) from a copy of that holder table only;
             no file is deleted. Each role must then resolve to a G22-11 member, and to nothing once G22-11 is removed
             as well;
  replay     extracts the roles from G22-11 into a temporary directory and runs the original checker as the receipt
             ran it: check_saved.check(row) for the proofs (its own controls `sat_control_rejected` and
             `bare_empty_rejected` are part of the result), verify_model.py for the SAT model;
  damaged    a copy of the G22-11 role with its content changed no longer matches the manifest digest and, given to
             the checker anyway, is not accepted. The proof is cut to the first half of its lemmas followed by the
             empty clause: check_saved refuses it at its proof digest assertion, and with a copy of the receipt row
             whose proof digest and line count match the cut proof, at its RUP check. The model loses its first true
             variable: verify_model.py names the falsified clause.
The checks run through E25-02's checker wrapper, imported unchanged.
No producer or solver is run. Nothing outside this task's output directory is written.
Output: experiments/results/e25-03-g22-11-pairs/pairs.json
Run from the repository root: python3 -m experiments.claude_e25_03_g22_11_pairs
Written by Opus (Claude Opus 5.5) for todo.md task E25-03.
"""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

import experiments.claude_e25_02_extra_losses as E2

R = Path('experiments/results')
OUT = R / 'e25-03-g22-11-pairs'
G22_11 = str(R / 'g22-11-aj5-replication/bundles.tar.gz')
PINS = {'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483',
        'e25-01-backup-index/deposits.tsv': 'd3aab72afce415fc1dcda1f47379a6d9f601abf342d4e3aa10635fce8c9fdf82',
        'd25-01-backup-coverage/coverage.json': '19bdcc5e663388e788b9ca38433b0242e1aed45385308df92a6c7eab07aa8de1',
        'cnf-opus-dec16-noon/proof-audit.jsonl': '77f95361f69e1fdc68c1e1a41f26cb3a5998fe68149f85232781b5fd7c285379',
        'cnf-opus-dec16-noon/proof-checks.json': 'cfab529b5865229e5e0388120e864bced1ff0653b9bede5e335aaed59d2ce249',
        'cnf-opus-dec24-noon-review/extra.json': 'eaa4888b4ac3bcce80fce6e2d054d5bef4968d775ea22c96534253473a699574',
        'e25-02-extra-losses/extra_losses.json': '01a23740aea05890e858bf95a72f04f6849d606ea3b04b82554eeb8f7615c089'}
IDS = ['random3__164_15', 'random3__200_0', 'random3__200_22', 'random3__200_24']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def member(path, name):
    with tarfile.open(path, 'r|*') as t:
        for item in t:
            if item.name == name:
                return t.extractfile(item).read()
    raise KeyError(name)


def assertion(roles, row, ident, verifier):
    """check_saved.check(row) on the roles, as E2.run; also the failing source line of check_saved.py, if any"""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / 'proofs').mkdir()
        (base / f'proofs/{ident}.cnf').write_bytes(roles['cnf'])
        (base / f'proofs/{ident}.rup.gz').write_bytes(gzip.compress(roles['rup'], mtime=0))
        (base / 'check_saved.py').write_bytes((E2.ROOT / verifier).read_bytes())
        code = ('import json,runpy,sys; sys.path.insert(0, sys.argv[1]); '
                'print(json.dumps(runpy.run_path("check_saved.py")["check"](json.loads(sys.argv[2]))))')
        p = subprocess.run([sys.executable, '-I', '-c', code, str(E2.ROOT), json.dumps(row)], cwd=tmp,
                           capture_output=True, text=True, timeout=600)
    err = p.stderr.splitlines()
    at = [i for i, x in enumerate(err) if 'check_saved.py' in x]
    failed = err[at[-1] + 1].strip() if at and at[-1] + 1 < len(err) else None
    ok = p.returncode == 0 and json.loads(p.stdout).get('positive') is True
    return dict(result='accepted' if ok else 'not accepted', rc=p.returncode, failed_check=failed,
                error=err[-1][:120] if err else None)


def main():
    manifest = {e['id']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    members = E2.read_tsv(pinned('e25-01-backup-index/members.tsv'))
    option = {d['path'] for d in E2.read_tsv(pinned('e25-01-backup-index/deposits.tsv'))}
    cov = json.loads(pinned('d25-01-backup-coverage/coverage.json'))
    gained = cov['excluded_files']['g22-11-aj5-replication/bundles.tar.gz']['with_export']['selected']['gained_ids']
    assert sorted(gained) == IDS
    proof_rows = {json.loads(s)['id']: (i + 1, json.loads(s)) for i, s in
                  enumerate(pinned('cnf-opus-dec16-noon/proof-audit.jsonl').decode().splitlines())}
    proof_checks = {r['id']: r for r in json.loads(pinned('cnf-opus-dec16-noon/proof-checks.json'))}
    extra = json.loads(pinned('cnf-opus-dec24-noon-review/extra.json'))
    pinned('e25-02-extra-losses/extra_losses.json')
    holders = defaultdict(list)
    for m in members:
        holders[m['content_sha256']].append(m)

    results = {}
    for ident in IDS:
        e = manifest[ident]
        s = e['set']
        roles = {r: x['sha256'] for r, x in s['roles'].items()}
        locations = {r: [dict(deposit=m['deposit'], member=m['member'], stored_bytes=int(m['stored_bytes']),
                              stored_sha256=m['stored_sha256'], content_sha256=m['content_sha256'],
                              stored_gzip=m['stored_sha256'] != m['content_sha256'])
                         for m in holders[d]] for r, d in roles.items()}
        assert all(any(x['deposit'] == G22_11 for x in v) for v in locations.values())
        primary = sorted({x['deposit'] for v in locations.values() for x in v} - {G22_11})
        assert primary and all(p in option for p in primary)
        # exclusion in a copy of the holder table only
        table = {d: [m for m in holders[d] if m['deposit'] not in primary] for d in roles.values()}
        assert all(len(v) == 1 and v[0]['deposit'] == G22_11 for v in table.values())
        without = {d: [m for m in v if m['deposit'] != G22_11] for d, v in table.items()}
        assert not any(without.values())

        data = {}
        for r, d in roles.items():
            m = table[d][0]
            b = member(Path(G22_11), m['member'])
            assert len(b) == int(m['stored_bytes']) and sha256(b).hexdigest() == m['stored_sha256']
            data[r] = E2.body(b)
            assert sha256(data[r]).hexdigest() == d
        if s['part'] == 'proofs':
            line, row = proof_rows[ident]
            assert f'line {line}' == s['receipt']['path'] and row['sha256'] == roles['cnf']
            assert row['proof_sha256'] == roles['rup']
            replay = E2.run('proofs', data, row, ident, s['verifier'])
            assert replay['result'] == 'accepted'
            out = json.loads(replay['output'][0])
            assert out['positive'] is True and out['sat_control_rejected'] is True and out['bare_empty_rejected'] is True
            recorded = proof_checks[ident]
            # damaged: the first half of the lemmas, then the empty clause
            lines = data['rup'].rstrip(b'\n').split(b'\n')
            assert lines[-1].split() == [b'0']
            cut = lines[:(len(lines) - 1) // 2] + lines[-1:]
            bad = dict(data, rup=b'\n'.join(cut) + b'\n')
            damaged = assertion(bad, row, ident, s['verifier'])
            assert damaged['failed_check'] == 'assert hashlib.sha256(proof).hexdigest()==row[\'proof_sha256\']'
            # the same bytes with a row copy whose proof digest and length match: the RUP check itself must reject
            row2 = dict(row, proof_sha256=sha256(bad['rup']).hexdigest(), lines=len(cut))
            semantic = assertion(bad, row2, ident, s['verifier'])
            assert semantic['failed_check'] == 'assert check_rup(formula,lines)[0]', semantic
            damaged = dict(damaged, with_matching_row_copy=semantic)
            change = f'proof cut to its first {len(cut) - 1} of {len(lines) - 1} lemmas, then the empty clause'
            controls_link = dict(receipt=f"{s['receipt']['file']} {s['receipt']['path']}",
                                 check_record=s['receipt']['check_record'],
                                 recorded={k: recorded[k] for k in sorted(recorded) if k not in ('id',)})
        else:
            idx = int(s['receipt']['path'].strip('$[]'))
            rec = extra[idx]
            assert rec['hashes'] == roles and rec['label'] == 'SAT'
            replay = E2.run('model', data, verifier=s['verifier'])
            assert replay['result'] == 'accepted'
            model = json.loads(data['model.json'])
            assert model['cnf_sha256'] == roles['cnf'] and model['true']
            bad = dict(data, **{'model.json': json.dumps(dict(model, true=model['true'][1:])).encode()})
            damaged = E2.run('model', bad, verifier=s['verifier'])
            change = f"model without its first true variable ({model['true'][0]})"
            controls_link = dict(receipt=f"{s['receipt']['file']} {s['receipt']['path']}",
                                 recorded={k: rec[k] for k in sorted(rec) if k != 'hashes'})
        bad_digest = {r: sha256(b).hexdigest() for r, b in bad.items() if b != data[r]}
        assert bad_digest and all(bad_digest[r] != roles[r] for r in bad_digest)
        assert damaged['result'] == 'not accepted', (ident, damaged)
        if s['part'] == 'proofs':
            assert damaged['with_matching_row_copy']['result'] == 'not accepted'
        results[ident] = dict(
            verdict=e['verdict'], verifier=s['verifier'], roles=roles, locations=locations,
            primary_files_excluded=primary,
            resolved_from=dict((r, dict(deposit=table[d][0]['deposit'], member=table[d][0]['member']))
                               for r, d in roles.items()),
            without_g22_11='no holder for ' + ', '.join(sorted(roles)),
            replay=replay, existing_record=controls_link,
            damaged_copy=dict(change=change, digest_check='differs from the manifest role digest',
                              changed_role_sha256=bad_digest, **damaged))

    result = dict(task='E25-03', inputs=PINS, originals=results,
                  summary=dict(accepted=sorted(results), damaged_not_accepted=sorted(results),
                               proofs_with_checker_controls=sorted(i for i in results if results[i]['verdict'] == 'UNSAT'),
                               sat_models=sorted(i for i in results if results[i]['verdict'] == 'SAT')))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'pairs.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
