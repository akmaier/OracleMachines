"""D25-07: the 41 X251 misses and the ten AS9 inputs against the portable manifest.
Every case is keyed by an existing identifier and full digest and reconciled to exactly one C25-07 manifest entry, or
to an explicit list of missing fields:
  X251   the 41 rows of D21-10 (id, name, truth, full input digest). Each is matched to the manifest by full digest
         (the id must then agree), compared with its S24-08 / U24-08 category and, for the 24 cases outside completed
         evidence, with Q24-07's record of what exists (unchecked z3 verdicts, timeout leftovers, AJ11 work files).
  AS9    the twelve R24-01 entries (AS9 manifest name and full digest), of which ten have certified T19-15 calls. Each
         is looked up in the manifest by digest and in the 45 I22-05 deposits by content.
For the two timeout answers (02498, 02902) the manifest certificate is compared with C25-06 and Q24-07.
Controls on temporary copies: a manifest copy with the verdicts of a SAT and an UNSAT X251 entry swapped (swapped
label), and a D21-10 copy with one row's digest removed (absent digest), must each be flagged, never silently matched.
No producer, solver or checker is run.
Output: experiments/results/d25-07-unverified-cases/unverified_cases.json
Run from the repository root: python3 -m experiments.claude_d25_07_unverified_cases
Written by Opus (Claude Opus 5.5) for todo.md task D25-07.
"""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import tempfile

R = Path('experiments/results')
OUT = R / 'd25-07-unverified-cases'
PINS = {'d21-10-x251-misses/run.json': 'b26babf5f5df9835f0b8318d94f9ed2a520063c238b0002328a27f0258a9c7d2',
        'q24-07-x251-unverified/unverified.json': '23e7eebc7c36773ea7747909216573803d8fbd504540c3a9aa7182998ea85460',
        'r24-01-as9-portable/portable.json': '6c4b585fc67d69789aa07cc04130ff05b002b53f5007bba5b1f09b55d0d80913',
        's24-08-reconcile/reconcile.json': 'bec3c29821797b7fd8614a59c469f0cc5a1f3addc8386ef3db1ed0ef701a8315',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'c25-06-timeout-trace/trace.json': '7ceceab77194f4f1537491ce401478983ef20fdd003a1c640dc3f31142f0a850',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111'}
MANIFEST_FIELDS = ('manifest entry', 'deposited input bytes', 'checked witness', 'receipt')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def reconcile_x251(rows, manifest, category, unverified, content):
    """one record per D21-10 row; flags instead of silent matches"""
    by_digest = {e['source']: e for e in manifest}
    by_id = {e['id']: e for e in manifest}
    out, flags = [], []
    for r in rows:
        rid, h, truth = r['id'], r.get('hash'), r['truth']
        rec = dict(id=rid, name=r['name'], truth=truth, d21_10_group=r['group'], digest=h,
                   category=category.get(rid))
        if not h:
            rec.update(match='input digest absent', missing=['input digest'] + list(MANIFEST_FIELDS))
            if rid in by_id:
                flags.append((rid, 'manifest has this id, but no digest to match it by'))
            out.append(rec)
            continue
        e = by_digest.get(h)
        if e is None:
            if rid in by_id:
                flags.append((rid, 'id in manifest under another digest'))
            q = unverified.get(rid)
            rec.update(match='no manifest entry', missing=[f for f in MANIFEST_FIELDS
                                                         if not (f == 'deposited input bytes' and content.get(h))],
                       deposited_input_bytes=sorted(content.get(h, [])),
                       what_exists=[a['kind'] for a in q['answers']] if q else None)
            if q and q['source'] != h:
                flags.append((rid, 'Q24-07 digest differs'))
        else:
            s = e['set']
            witness = 'model.json' if e['verdict'] == 'SAT' else 'cert.json'
            rec.update(match='manifest entry', manifest_id=e['id'], manifest_verdict=e['verdict'],
                       timed=e['timed'], timeout_only=e['timeout_only'], verifier=s['verifier'],
                       receipt=f"{s['receipt']['file']} {s['receipt']['path']}",
                       roles={k: x['sha256'] for k, x in s['roles'].items()}, witness=witness)
            if e['id'] != rid:
                flags.append((rid, f"digest belongs to manifest id {e['id']}"))
            if e['verdict'] != truth:
                flags.append((rid, f"label: D21-10 {truth}, manifest {e['verdict']}"))
        out.append(rec)
    return out, flags


def main():
    pinned('cnf-opus-dec25-morning-review/audit.py')
    s = io.StringIO()
    with redirect_stdout(s):
        morning = runpy.run_path(str(R / 'cnf-opus-dec25-morning-review/audit.py'))
    assert s.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    content = {d: set(f) for d, f in morning['copies'].items()}

    d21 = json.loads(pinned('d21-10-x251-misses/run.json'))
    rows = d21['rows']
    q = {i['id']: i for i in json.loads(pinned('q24-07-x251-unverified/unverified.json'))['inputs']}
    s24 = json.loads(pinned('s24-08-reconcile/reconcile.json'))['x251_misses']['by_category']
    u24 = {r['id']: r for r in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    manifest = json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']
    trace = json.loads(pinned('c25-06-timeout-trace/trace.json'))['summary']['originals']
    as9 = json.loads(pinned('r24-01-as9-portable/portable.json'))['repository']['entries']
    assert d21['misses'] == len(rows) == 41 and len({r['id'] for r in rows}) == 41

    category = {rid: r['x251_miss'] for rid, r in u24.items() if r['x251_miss']}
    category.update({rid: i['category'] for rid, i in q.items()})
    assert set(category) == {r['id'] for r in rows}

    x251, flags = reconcile_x251(rows, manifest, category, q, content)
    assert not flags, flags
    for r in x251:
        in_manifest = r['match'] == 'manifest entry'
        assert in_manifest == (r['category'] != 'unavailable (no checked file)'), r['id']
        if in_manifest:
            assert r['timed'] == (r['category'] == 'qualifying timing (in the 215)')
            assert r['timeout_only'] == (r['category'] == 'files only after timeouts')
        else:
            assert not r['deposited_input_bytes'] and r['missing'] == list(MANIFEST_FIELDS)
    table = Counter((r['category'], r['truth'], r['match']) for r in x251)
    for cat, c in s24.items():
        assert c['total'] == sum(n for (k, _, _), n in table.items() if k == cat)
        assert c['SAT'] == sum(n for (k, t, _), n in table.items() if k == cat and t == 'SAT')

    # the two timeout answers
    timeouts = {}
    for r in x251:
        if r['category'] == 'files only after timeouts':
            t = trace[r['id']]
            qa = {a['roles']['cert.json'] for a in q[r['id']]['answers']}
            assert r['roles']['cert.json'] == t['certificate'] and {x[:16] for x in [t['certificate']]} == qa
            timeouts[r['id']] = dict(certificate=t['certificate'], c25_06_distinct_certificates=t['distinct_certificates'],
                                     q24_07_answers=len(q[r['id']]['answers']), timed=r['timed'],
                                     timeout_only=r['timeout_only'])
    assert sorted(timeouts) == ['02498', '02902']

    # AS9
    by_digest = {e['source']: e for e in manifest}
    as9_rows = []
    for e in as9:
        h = e['full_digest']
        certified = (e.get('t19_15') or {}).get('certified', 0)
        rec = dict(name=e['name'], full_digest=h, canonical_digest=e['canonical_digest'],
                   truth='SAT' if e['truth'] else 'UNSAT', t19_15=e['t19_15'], certified_calls=certified,
                   name_is_digest_prefix=h.startswith(e['name']),
                   manifest_entry=by_digest.get(h, {}).get('id'),
                   deposited_input_bytes=sorted(content.get(h, [])) + sorted(content.get(e['canonical_digest'], [])))
        rec['missing'] = [f for f in MANIFEST_FIELDS if not (f == 'manifest entry' and rec['manifest_entry'])
                          and not (f == 'deposited input bytes' and rec['deposited_input_bytes'])]
        as9_rows.append(rec)
    certified = [r for r in as9_rows if r['certified_calls']]
    assert len(as9_rows) == 12 and len(certified) == 10 and sum(r['certified_calls'] for r in certified) == 60
    assert all(r['manifest_entry'] is None and not r['deposited_input_bytes'] and r['name_is_digest_prefix']
               for r in as9_rows)

    # controls on temporary copies
    controls = {}
    with tempfile.TemporaryDirectory() as tmp:
        sat = next(r for r in x251 if r['match'] == 'manifest entry' and r['truth'] == 'SAT')
        uns = next(r for r in x251 if r['match'] == 'manifest entry' and r['truth'] == 'UNSAT')
        copy = json.loads(pinned('c25-07-portable-manifest/manifest.json'))
        for e in copy['manifest']:
            if e['id'] in (sat['id'], uns['id']):
                e['verdict'] = 'UNSAT' if e['verdict'] == 'SAT' else 'SAT'
        (Path(tmp) / 'manifest.json').write_text(json.dumps(copy))
        swapped = json.loads((Path(tmp) / 'manifest.json').read_text())['manifest']
        _, f1 = reconcile_x251(rows, swapped, category, q, content)
        assert sorted(f1) == sorted([(sat['id'], f"label: D21-10 SAT, manifest UNSAT"),
                                     (uns['id'], f"label: D21-10 UNSAT, manifest SAT")]), f1
        controls['swapped label'] = dict(ids=[sat['id'], uns['id']], flags=[list(x) for x in f1])

        rows2 = json.loads(pinned('d21-10-x251-misses/run.json'))['rows']
        victim = next(r for r in rows2 if r['id'] == uns['id'])
        del victim['hash']
        (Path(tmp) / 'run.json').write_text(json.dumps(rows2))
        rows2 = json.loads((Path(tmp) / 'run.json').read_text())
        out2, f2 = reconcile_x251(rows2, manifest, category, q, content)
        r2 = next(r for r in out2 if r['id'] == uns['id'])
        assert r2['match'] == 'input digest absent' and f2 == [(uns['id'], 'manifest has this id, but no digest to match it by')]
        assert sum(r['match'] == 'manifest entry' for r in out2) == sum(r['match'] == 'manifest entry' for r in x251) - 1
        controls['absent digest'] = dict(id=uns['id'], result=r2['match'], missing=r2['missing'], flags=[list(x) for x in f2])

    result = dict(
        task='D25-07', inputs={p: PINS[p] for p in sorted(PINS)},
        x251=dict(cases=len(x251), by_category=[dict(category=k[0], truth=k[1], match=k[2], cases=n)
                                                 for k, n in sorted(table.items())],
                  unchecked_22=[dict(id=r['id'], truth=r['truth'], digest=r['digest'], missing=r['missing'],
                                     what_exists=r['what_exists']) for r in x251 if r['match'] != 'manifest entry'],
                  timeout_answers=timeouts, records=x251),
        as9=dict(entries=len(as9_rows), certified_inputs=len(certified), certified_calls=60, records=as9_rows),
        controls=controls)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'unverified_cases.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(table=result['x251']['by_category'], timeouts=timeouts, controls=controls,
                          as9=[(r['name'], r['truth'], r['certified_calls'], r['missing']) for r in as9_rows]), indent=1))


if __name__ == '__main__':
    main()
