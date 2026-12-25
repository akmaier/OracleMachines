"""D25-04: the 200 answers the 41-deposit export loses with the K20-22 y2018 bundle.
In disposable metadata (a temporary copy of the C25-07 manifest in which every role held by the bundle is marked
absent when no other export deposit holds the same bytes) this script reports, for each affected original,
  missing roles  the input role (cnf) and the witness roles (model.json, cert.json, rup) that no remaining export
                 deposit holds, reported separately;
  export rescue  whether any other checked set of the original is complete in the remaining export;
  archive copies the deposits of the full 45-file archive that hold each missing role, and whether the selected set,
                 or any checked set, is complete there without the bundle;
  timing         the original's historical timing record (U24-08 timed flag; C25-05 qualifying positions by clock
                 class), reported beside answer availability and never changed by it.
Checks, with the unchanged checkers as the receipts invoked them, on roles read from surviving archive copies only:
a SAT and an UNSAT original (one with v11, one with v13 where affected) and 02156 through its alternative model.
Missing-role controls: 02780, whose certificate survives nowhere, checked without it; a restored SAT set without its
model.
No deposit is deleted or written; the omission exists only in the temporary metadata.
Output: experiments/results/d25-04-y2018-loss/y2018_loss.json
Run from the repository root: python3 -m experiments.claude_d25_04_y2018_loss
Written by Opus (Claude Opus 5.5) for todo.md task D25-04.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'd25-04-y2018-loss'
MORNING = R / 'cnf-opus-dec25-morning-review'
PINS = {'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'c25-05-timing-inputs/timing_inputs.json': '2a49578c591a7be192d13ea6f1ec26cb8b58deb1aa79d4f8bd77ac12996d563d',
        'd25-01-backup-coverage/coverage.json': '19bdcc5e663388e788b9ca38433b0242e1aed45385308df92a6c7eab07aa8de1'}
Y2018 = 'e21-01-timer-deposit/k20-22-y2018.tar.gz'
INPUT, WITNESS = ('cnf',), ('model.json', 'cert.json', 'rup')
SKIP = {'00003', '00054'}          # already restored in D25-02


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def body(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def read_member(deposit, member):
    p = R / deposit
    if member is None:
        return p.read_bytes()
    with tarfile.open(p) as t:
        return t.extractfile(member).read()


def check(verdict, verifier, roles):
    witness = 'model.json' if verdict == 'SAT' else 'cert.json'
    with tempfile.TemporaryDirectory() as tmp:
        for k, b in roles.items():
            name = json.loads(roles['cert.json'])['proof'] if k == 'rup' else 'w.' + k
            (Path(tmp) / name).write_bytes(b)
        p = subprocess.run([sys.executable, '-I', str(Path.cwd() / 'verifier' / verifier), 'w.' + witness],
                           cwd=tmp, capture_output=True, text=True, timeout=600)
    out = (p.stdout + p.stderr).strip()
    ok = p.returncode == 0 and (out == 'ACCEPT' or '"failed": 0}' in out.replace('"failed":0}', '"failed": 0}'))
    last = re.sub(r'"cpu": [0-9.]+', '"cpu": "(not kept)"', out.splitlines()[-1] if out else '')[:160]
    return dict(result='accepted' if ok else 'not accepted', rc=p.returncode, output=last)


def main():
    pinned('cnf-opus-dec25-morning-review/audit.py')
    s = io.StringIO()
    with redirect_stdout(s):
        morning = runpy.run_path(str(MORNING / 'audit.py'))
    assert s.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    raw_manifest = pinned('c25-07-portable-manifest/manifest.json')
    manifest = json.loads(raw_manifest)['manifest']
    cov = json.loads(pinned('d25-01-backup-coverage/coverage.json'))
    positions = json.loads(pinned('c25-05-timing-inputs/timing_inputs.json'))['positions']
    export = sorted({str(Path(x['deposit']).relative_to(R)) for e in manifest for x in e['set']['roles'].values()})
    archive = sorted({str(Path(p).relative_to(R)) for p in morning['paths']})
    assert len(export) == 41 and len(archive) == 45 and Y2018 in export
    copies = {d: set(f) for d, f in morning['copies'].items()}
    members = morning['members']

    # disposable metadata: a temporary manifest copy with the bundle's sole-held roles marked absent
    rest = set(export) - {Y2018}
    with tempfile.TemporaryDirectory() as tmp:
        dis = json.loads(raw_manifest)
        for e in dis['manifest']:
            for k, x in e['set']['roles'].items():
                if not copies[x['sha256']] & rest:
                    x['absent_after_omitting'] = Y2018
        (Path(tmp) / 'manifest-without-y2018.json').write_text(json.dumps(dis))
        dis = json.loads((Path(tmp) / 'manifest-without-y2018.json').read_text())['manifest']

    clock = defaultdict(Counter)
    for p in positions:
        clock[p['source']][p['cls'] + (' (unsupported join)' if p['unsupported_join'] else '')] += 1

    def complete(key, files):
        return all(copies[d] & files for _, d in key)

    affected = []
    for e in dis:
        absent = sorted(k for k, x in e['set']['roles'].items() if x.get('absent_after_omitting'))
        if not absent:
            continue
        h = e['source']
        sets = morning['answers'][h]
        sel = tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))
        assert all(e['set']['roles'][k]['deposit'].endswith(Y2018) for k in absent)
        export_rescue = any(complete(k, rest) for k in sets)
        archive_rest = set(archive) - {Y2018}
        affected.append(dict(
            id=e['id'], source=h, verdict=e['verdict'], verifier=e['set']['verifier'],
            missing_input=[k for k in absent if k in INPUT], missing_witness=[k for k in absent if k in WITNESS],
            export_rescue=export_rescue,
            archive_copies={k: sorted(copies[e['set']['roles'][k]['sha256']] - {Y2018}) for k in absent},
            archive_selected=complete(sel, archive_rest), archive_any=any(complete(k, archive_rest) for k in sets),
            timed=e['timed'], timeout_only=e['timeout_only'], clock=dict(sorted(clock[h].items()))))
    ids = sorted(a['id'] for a in affected)
    lost = cov['reconcile_200_37']['export_worst']
    assert len(affected) == lost['selected']['n'] == 200 and not any(a['export_rescue'] for a in affected)
    assert Counter(a['verdict'] for a in affected) == Counter(SAT=lost['selected']['SAT'], UNSAT=lost['selected']['UNSAT'])
    assert sorted(a['id'] for a in affected if not a['archive_selected']) == cov['reconcile_200_37']['y2018_losses_not_restored_ids']

    def shape(a):
        return ('input' if a['missing_input'] else '') + ('+' if a['missing_input'] and a['missing_witness'] else '') + \
               ('witness' if a['missing_witness'] else '')
    roles_table = Counter((a['verdict'], shape(a), '+'.join(a['missing_witness']) or '-') for a in affected)
    timing_table = Counter((a['verdict'], 'timed' if a['timed'] else 'untimed',
                            'selected set in archive' if a['archive_selected'] else
                            'other checked set in archive' if a['archive_any'] else 'no checked set in archive')
                           for a in affected)
    clock_table = Counter(c for a in affected for c in a['clock'])
    by_holder = Counter(tuple(sorted({f for v in a['archive_copies'].values() for f in v})) for a in affected)

    # checks from surviving archive copies only
    by = {e['id']: e for e in manifest}

    def restore(key, avoid=Y2018):
        roles, src = {}, {}
        for k, d in key:
            path, mem = sorted((p, m) for p, m in members[d] if str(Path(p).relative_to(R)) != avoid)[0]
            dep = str(Path(path).relative_to(R))
            b = body(read_member(dep, mem))
            assert sha256(b).hexdigest() == d
            roles[k], src[k] = b, f'{dep}!{mem}'
        return roles, src

    picks = {}
    pool = [a for a in sorted(affected, key=lambda a: a['id']) if a['archive_selected'] and a['id'] not in SKIP]
    picks['SAT'] = next(a for a in pool if a['verdict'] == 'SAT')
    for v in ('verify_certificate_v11.py', 'verify_certificate_v13.py'):
        hit = next((a for a in pool if a['verdict'] == 'UNSAT' and a['verifier'].endswith(v)), None)
        if hit:
            picks['UNSAT ' + v.split('_')[-1][:-3]] = hit
    checks = {}
    for label, a in picks.items():
        e = by[a['id']]
        key = tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))
        roles, src = restore(key)
        res = check(a['verdict'], Path(e['set']['verifier']).name, roles)
        assert res['result'] == 'accepted', (label, res)
        checks[label] = dict(id=a['id'], set='selected', verifier=e['set']['verifier'], read_from=src, **res)
    alt = next(a for a in affected if a['id'] == '02156')
    e = by['02156']
    sel = tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))
    other = [k for k in morning['answers'][e['source']] if k != sel and complete(k, set(archive) - {Y2018})]
    assert len(other) == 1 and not alt['archive_selected'] and alt['archive_any']
    roles, src = restore(other[0])
    res = check('SAT', 'verify_model.py', roles)
    assert res['result'] == 'accepted', res
    checks['SAT 02156 (alternative model)'] = dict(id='02156', set='alternative', verifier='verifier/verify_model.py',
                                                    read_from=src, **res)

    # missing-role controls
    e = by['02780']
    key = tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))
    present = {k: body(read_member(str(Path(p).relative_to(R)), m))
               for k, d in key for p, m in sorted(members[d])[:1] if k != 'cert.json'}
    assert not copies[dict(key)['cert.json']] - {Y2018}
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'w.cnf').write_bytes(present['cnf'])
        p = subprocess.run([sys.executable, '-I', str(Path.cwd() / e['set']['verifier']), 'w.cert.json'],
                           cwd=tmp, capture_output=True, text=True, timeout=600)
    out = (p.stdout + p.stderr).strip().splitlines()[-1][:160]
    assert p.returncode != 0 and ('FileNotFoundError' in out or 'No such file' in out), out
    controls = {'02780 without its certificate (no surviving copy)': dict(result='unavailable', rc=p.returncode, output=out,
                                                                          cnf_from=sorted(copies[dict(key)['cnf']]))}
    sat = picks['SAT']
    e = by[sat['id']]
    key = tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))
    roles, _ = restore(key)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'w.cnf').write_bytes(roles['cnf'])
        p = subprocess.run([sys.executable, '-I', str(Path.cwd() / 'verifier/verify_model.py'), 'w.model.json'],
                           cwd=tmp, capture_output=True, text=True, timeout=600)
    full = p.stdout + p.stderr
    out = re.sub(r'"cpu": [0-9.]+', '"cpu": "(not kept)"', full.strip().splitlines()[-1])[:160]
    assert '"failed": 1' in out and 'FileNotFoundError' in full, full[-500:]
    controls[f'{sat["id"]} restored without its model'] = dict(result='unavailable', rc=p.returncode, output=out)

    def table(c, keys):
        return [dict(zip(keys, k), originals=n) for k, n in sorted(c.items())]
    result = dict(
        task='D25-04', inputs={p: PINS[p] for p in sorted(PINS)}, omitted=Y2018, export_deposits=41,
        affected=dict(n=len(affected), by_verdict=dict(Counter(a['verdict'] for a in affected)), ids=ids),
        missing_roles=table(roles_table, ('verdict', 'missing', 'witness_roles')),
        archive_holders_of_missing_roles=[dict(deposits=list(k), originals=n) for k, n in sorted(by_holder.items())],
        timing_and_availability=table(timing_table, ('verdict', 'historical_timing', 'answer_availability')),
        clock_positions_of_affected=dict(sorted(clock_table.items())),
        checks=checks, controls=controls, originals=affected)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'y2018_loss.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('originals', 'affected')}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
