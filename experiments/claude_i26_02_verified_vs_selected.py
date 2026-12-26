"""I26-02: separate verified positions from selected-file matches.
Joins E25-05's 282 under-budget positions on checked originals to the December 23 evening verified records (by the
record index E25-05 names, checked against run, call, input digest and label) and compares each verified record's
complete role digests with the C25-07 selected set of its original. Two denominators follow:
  verified positions      a verified record exists for the position (its run and call, the right input and label);
  selected-file matches   the verified record's role digests equal the selected set's (cnf, witness, proof) exactly;
                          split into the selected receipt's own call and another call with identical bytes.
Both are reconciled by digest, verdict and clock (I26-01's printed clock + checker, compared with E25-05's values), and
counted as positions and as distinct inputs, with the repeated positions reported separately.
Controls on temporary copies run the existing verifiers (verify_model.py, verify_certificate_v11.py) on the stored files:
the selected witness on its input, a changed witness on the correct input (one variable flipped so that a clause is
falsified, and one flipped so that every clause stays satisfied), and a different proof under the same certificate.
Each changed set is also joined like a verified record: its role digests no longer equal the selected set.
Outputs: experiments/results/i26-02-verified-vs-selected/{positions.csv, originals.csv, reconcile.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_i26_02_verified_vs_selected
Written by Opus (Claude Opus 5.5) for todo.md task I26-02.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'i26-02-verified-vs-selected'
PINS = {'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'h26-05-serial-interpretation/originals.csv':
            '7752722914a1abce0d03af2d43c3f3f072d65d1d407671f188582bfd079bbec0',
        'cnf-opus-dec23-noon-review/replay.py': '5649af175363722b5bd5087b43551088cbfae55641850e4062d4a364377a9059'}
VERIFIERS = {'verify_model.py': 'cbd3f75df903ec5a5f289d695518aa8dd636a550fad59baf16bb7d886ec01d96',
             'verify_certificate_v11.py': 'ad4b7c15670109a7912c0b840f4e15a4872712d86848551ccc5b294c678ca52b'}
SAT_CONTROL, UNSAT_CONTROL, OTHER_PROOF = '02401', '00054', '00134'


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def table(p):
    return list(csv.DictReader(io.StringIO(pinned(p).decode())))


def split(xs, verdict):
    c = Counter(verdict[x] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def bodies(entry, payload):
    out = {}
    for role, r in entry['set']['roles'].items():
        b = payload(r['deposit'] + ('!' + r['member'] if r.get('member') else ''))
        assert sha256(b).hexdigest() == r['sha256'], (entry['id'], role)
        out[role] = b
    return out


def run_verifier(name, files, witness_role):
    """Run an existing verifier on a temporary copy; return (accepted, stdout first line)."""
    assert sha256(Path('verifier', name).read_bytes()).hexdigest() == VERIFIERS[name]
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / 'w.cnf').write_bytes(files['cnf'])
        (base / ('w.' + witness_role)).write_bytes(files[witness_role])
        w = json.loads(files[witness_role])
        if isinstance(w.get('proof'), str):
            (base / w['proof']).write_bytes(files['rup'])
        p = subprocess.run([sys.executable, '-I', str(Path('verifier', name).resolve()), 'w.' + witness_role],
                           cwd=tmp, capture_output=True, text=True, timeout=300)
    out = p.stdout.strip().splitlines()
    if witness_role == 'model.json':
        first = json.loads(out[0])
        accepted = p.returncode == 0 and first.get('verified') is True
        shown = f"verified={first.get('verified')} reason={first.get('reason')}"  # the printed cpu varies; omitted
    else:
        accepted = p.returncode == 0 and out == ['ACCEPT']
        shown = out[0] if out else ''
    return accepted, dict(returncode=p.returncode, stdout=shown[:160], stderr=p.stderr.strip()[-160:])


def clauses(cnf):
    cs = []
    for line in cnf.decode().splitlines():
        t = line.split()
        if not t or t[0] in ('c', 'p', '%'):
            continue
        lits = [int(x) for x in t]
        assert lits[-1] == 0
        cs.append(lits[:-1])
    return cs


def flips(files):
    """One true variable whose flip falsifies a clause, and one whose flip leaves every clause satisfied."""
    model = json.loads(files['model.json'])
    true = set(model['true'])
    cs = clauses(files['cnf'])
    sat = [[l for l in c if (l > 0) == (abs(l) in true)] for c in cs]
    assert all(sat)
    sole = {abs(s[0]) for s in sat if len(s) == 1}
    breaking = min(v for v in true if v in sole)
    keeping = [v for v in sorted(true) if v not in sole]
    return breaking, (keeping[0] if keeping else None)


def flipped(files, v):
    m = json.loads(files['model.json'])
    m['true'] = [x for x in m['true'] if x != v]
    if 'false' in m:
        m['false'] = sorted(m['false'] + [v])
    return {**files, 'model.json': json.dumps(m).encode()}


def controls(manifest, payload):
    res = []

    def case(name, entry, files, want, role, verifier):
        accepted, out = run_verifier(verifier, files, role)
        hashes = {k: sha256(v).hexdigest() for k, v in files.items()}
        selected = {k: r['sha256'] for k, r in entry['set']['roles'].items()}
        same = hashes == selected
        differ = sorted(k for k in selected if hashes.get(k) != selected[k])
        assert accepted == want[0] and same == want[1], (name, accepted, same, out)
        res.append(dict(case=name, original=entry['id'], verdict=entry['verdict'], verifier=verifier,
                        accepted=accepted, selected_files=same, roles_differing=differ, **out))

    sat = manifest[SAT_CONTROL]
    f = bodies(sat, payload)
    case('SAT selected files', sat, f, (True, True), 'model.json', 'verify_model.py')
    breaking, keeping = flips(f)
    case(f'changed witness on the correct input: variable {breaking} flipped (falsifies a clause)', sat,
         flipped(f, breaking), (False, False), 'model.json', 'verify_model.py')
    if keeping is not None:
        case(f'changed witness on the correct input: variable {keeping} flipped (every clause still satisfied)', sat,
             flipped(f, keeping), (True, False), 'model.json', 'verify_model.py')
    uns, other = manifest[UNSAT_CONTROL], manifest[OTHER_PROOF]
    g = bodies(uns, payload)
    assert set(g) == {'cnf', 'cert.json', 'rup'}
    case('UNSAT selected files (certificate + proof)', uns, g, (True, True), 'cert.json', 'verify_certificate_v11.py')
    swapped = {**g, 'rup': bodies(other, payload)['rup']}
    assert swapped['cert.json'] == g['cert.json'] and swapped['rup'] != g['rup']
    case(f'different proof under the same certificate: rup of {OTHER_PROOF}', uns, swapped, (False, False),
         'cert.json', 'verify_certificate_v11.py')
    return res


def main():
    e25 = table('e25-05-timing-companion/positions.csv')
    verified = json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']
    manifest = {e['source']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    selected = {r['source']: r for r in table('f25-08-companion/companion.csv')}
    logs = {r['position']: r for r in table('i26-01-log-sections/positions.csv')}
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    h5 = {r['source']: r for r in table('h26-05-serial-interpretation/originals.csv')}
    verdict = {h: a['verdict'] for h, a in archive.items()}
    assert len(e25) == 282 and len(verified) == 252 and len(manifest) == len(archive) == 312

    # E25-05's 282 are exactly I26-01's fit positions on checked originals.
    fit312 = {at for at, r in logs.items() if r['cls'] == 'fit' and r['in_312'] == 'True'}
    assert {p['position'] for p in e25} == fit312

    rows, used = [], set()
    for p in e25:
        at, h = p['position'], p['source']
        lg, sel = logs[at], manifest[h]
        assert lg['digest'] == h and archive[h]['id'] == p['id']
        # clock: I26-01 printed values equal E25-05's
        assert Decimal(lg['clock']) == Decimal(p['final_cpu']) and Decimal(lg['checker_cpu']) == Decimal(p['checker_cpu'])
        row = dict(position=at, id=p['id'], source=h, verdict=verdict[h], log=lg['log'], run=p['run'], call=p['tag'],
                   clock=lg['clock'], checker_cpu=lg['checker_cpu'], clock_plus_checker=lg['clock_plus_checker'],
                   e25_05_class=p['cls'], verified_record='', record_label='', record_verifier='',
                   roles_selected='+'.join(sorted(sel['set']['roles'])), roles_differing='', relation='')
        if not p['verified_record']:
            row['relation'] = 'no verified record'
            rows.append(row)
            continue
        idx = int(p['verified_record'].split('[')[-1].rstrip(']'))
        assert idx not in used
        used.add(idx)
        v = verified[idx]
        assert (v['run'], v['call']) == (p['run'], p['tag']) and v['hashes']['cnf'] == h and v['label'] == verdict[h]
        want = {k: r['sha256'] for k, r in sel['set']['roles'].items()}
        differ = sorted(k for k in set(want) | set(v['hashes']) if want.get(k) != v['hashes'].get(k))
        if differ:
            relation = 'verified, different files'
        elif (v['run'], v['call']) == (selected[h]['receipt_run'], selected[h]['receipt_call']):
            relation = 'verified, selected files, selected call'
        else:
            relation = 'verified, selected files, another call with identical bytes'
        row.update(verified_record=p['verified_record'], record_label=v['label'], record_verifier=v['verifier'],
                   roles_differing='+'.join(differ), relation=relation)
        rows.append(row)
    assert used == set(range(252))

    by = Counter(r['relation'] for r in rows)
    ver = [r for r in rows if r['relation'].startswith('verified')]
    same = [r for r in ver if 'selected files' in r['relation']]
    exact = [r for r in same if r['relation'].endswith('selected call')]
    diff = [r for r in ver if r['relation'] == 'verified, different files']
    assert (len(ver), len(same), len(exact), len(diff)) == (252, 246, 213, 6) and by['no verified record'] == 30

    originals = []
    for h in sorted({r['source'] for r in rows}, key=lambda h: archive[h]['id']):
        mine = [r for r in rows if r['source'] == h]
        v = [r for r in mine if r['relation'].startswith('verified')]
        s = [r for r in v if 'selected files' in r['relation']]
        sel = selected.get(h)
        originals.append(dict(
            id=archive[h]['id'], source=h, verdict=verdict[h], positions_fit=len(mine), verified=len(v),
            selected_files=len(s), selected_call=sum(r['relation'].endswith('selected call') for r in s),
            other_call_identical=sum(r['relation'].endswith('identical bytes') for r in s),
            different_files=len(v) - len(s), no_record=len(mine) - len(v),
            repeated_verified=max(len(v) - 1, 0), repeated_selected=max(len(s) - 1, 0),
            selected_position=sel['position'] if sel else '',
            selected_clock_plus_checker=logs[sel['position']]['clock_plus_checker'] if sel else '',
            different_roles=';'.join(sorted({r['roles_differing'] for r in v if r['roles_differing']})),
            pooled=('serial' if sel and sel['pooled'].startswith('serial') else 'pooled') if sel else '',
            h26_05_matched=h5[h]['matched'] if h in h5 else ''))
    timed = {o['source'] for o in originals if o['verified']}
    assert timed == {o['source'] for o in originals if o['selected_files']} == set(selected)
    for o in originals:
        if o['source'] in selected:
            sel = selected[o['source']]
            # the selected position is a selected-file match and its clock is the companion's
            assert any(r['position'] == sel['position'] and 'selected files' in r['relation'] for r in rows)
            assert Decimal(o['selected_clock_plus_checker']) == Decimal(sel['clock_value']) + Decimal(
                sel['checker_value'])
            assert int(o['h26_05_matched']) == o['selected_files']
    serial = [o for o in originals if o['pooled'] == 'serial']
    assert len(serial) == 16

    def cnt(xs):
        return dict(positions=split([r['source'] for r in xs], verdict),
                    inputs=split(sorted({r['source'] for r in xs}), verdict),
                    repeated_positions=len(xs) - len({r['source'] for r in xs}))

    totals = dict(
        fit_positions_on_checked=cnt(rows), verified=cnt(ver), selected_files=cnt(same), selected_call=cnt(exact),
        other_call_identical=cnt([r for r in same if r not in exact]), different_files=cnt(diff),
        no_verified_record=cnt([r for r in rows if r['relation'] == 'no verified record']),
        different_files_detail=[dict(position=r['position'], id=r['id'], verdict=r['verdict'], call=r['call'],
                                     roles_differing=r['roles_differing'], clock_plus_checker=r['clock_plus_checker'])
                                for r in diff],
        serial_originals_with_repeated=dict(verified=sum(o['repeated_verified'] > 0 for o in serial),
                                            selected_files=sum(o['repeated_selected'] > 0 for o in serial)),
        pooled_originals_with_repeated=dict(verified=sum(o['repeated_verified'] > 0 for o in originals
                                                         if o['pooled'] == 'pooled'),
                                            selected_files=sum(o['repeated_selected'] > 0 for o in originals
                                                               if o['pooled'] == 'pooled')),
        h26_05_matched_sum=sum(int(o['h26_05_matched']) for o in originals if o['h26_05_matched']),
        e25_05_classes_by_relation={k: dict(Counter(r['e25_05_class'] for r in rows if r['relation'] == k))
                                    for k in sorted(by)})
    assert totals['h26_05_matched_sum'] == 246
    assert all(o['source'] in selected for o in originals if o['different_files'])

    payload = runpy.run_path(str(R / 'cnf-opus-dec23-noon-review/replay.py'))['payload']
    assert sha256((R / 'cnf-opus-dec23-noon-review/replay.py').read_bytes()).hexdigest() == PINS[
        'cnf-opus-dec23-noon-review/replay.py']
    ctrl = controls({e['id']: e for e in manifest.values()}, payload)

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('positions.csv', sorted(rows, key=lambda r: r['position'])), ('originals.csv', originals)):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    (OUT / 'controls.json').write_text(json.dumps(dict(task='I26-02', verifiers=VERIFIERS, controls=ctrl), indent=1)
                                       + '\n')
    files = {n: sha256((OUT / n).read_bytes()).hexdigest() for n in ('positions.csv', 'originals.csv',
                                                                       'controls.json')}
    (OUT / 'reconcile.json').write_text(json.dumps(dict(task='I26-02', inputs=PINS, totals=totals, files=files),
                                                   indent=1, sort_keys=True) + '\n')
    print(json.dumps(totals, indent=1))
    for c in ctrl:
        print(c['case'], c['accepted'], c['selected_files'], c['roles_differing'], c['stdout'][:80])


if __name__ == '__main__':
    main()
