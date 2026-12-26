"""H26-06: account for the 97 checked originals outside the timed union.
One row per digest: verdict, evidence reference (U24-08's strongest class and first strongest record; every one was
replayed in the Dec 24 noon review) and every missing timing condition that applies, from the earlier audits:
  no timing row        no row in any of the eight timing logs (H26-04 log_originals.csv): a missing observation;
  over 10 s            a certified row in a timing log whose fits_10s is false or whose printed clock + checker
                       exceeds 10 s (H26-04; the row and its printed values are re-read with F25-02's parser);
  did not finish       a timeout or deadline row in a timing log (H26-04);
  timeout-only files   the archive holds this input's files only after timeouts (U24-08 / S24-08);
  X251: other evidence an X251 miss whose completed evidence is not a timed call (P24-08 category).
Reasons may overlap; their union must be all 97 (46 SAT, 51 UNSAT). The ten-second comparison is stated per row as
missing (no timing row), over (with the value) or not made. The 22 X251 misses without a checked file (P24-08
'unavailable (no checked file)', 8 SAT / 14 UNSAT labels) are checked by digest against the 97 and the 312; their
comparison is unavailable. No producer, solver or checker is run and no time is measured.
Outputs: experiments/results/h26-06-outside-union/{outside.csv, x251_unavailable.csv, outside.json}
Run from the repository root: python3 -B -m experiments.claude_h26_06_outside_union
Written by Opus (Claude Opus 5.5) for todo.md task H26-06.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path

from experiments import claude_f25_02_timing_fields as f2

R = Path('experiments/results')
OUT = R / 'h26-06-outside-union'
PINS = {'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
        'h26-04-union-by-log/log_originals.csv': '56141114765e7dda9161ad93a5fd7a2b19b61abdcda2119e5e55eb822190c89b',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b'}
MODULE = ('experiments/claude_f25_02_timing_fields.py', '4db29e894f65de55174d53e09a1d63fedbfe6f147ddb5f0f89c2971fd649a1f3')
LOGS = {'d17-01-ag1-repeats/runs.jsonl': '42d2751c4419876010ba40c6bfbf8142dc4025fea95602863caed3e7966f09d2',
        'd17-02-budget/runs.jsonl': '57bbeaed7305eabb8d6e7814de7266786ce2ef36dd76d63864f97438e501dd56',
        'k20-20-exit-records/runs.jsonl': 'faa7061c294faf2be44b0666a7696a66b6130a68eed3b07541f8088290f98687',
        'k20-21-r1908-fresh/run.json': '5a4ac9ade41794d742c28f87772a42c0c551384fbf742e0e5f0ee2aa67d5cf00',
        'k20-22-replay-cpu/run.json': '1f15d813ab2eaa727188e4b7a28c6360fe31659811fd903afad96730d4d7d886',
        'r19-02-low-load/runs.jsonl': 'c6d908f0743ae612a2f4445cfdf13b6452f545690b4c5f7efdc5d5a33c0c00e6',
        's19-02-quiet/runs.jsonl': 'c4bfa1fbcc5cd4e70f3b282c82844ed69a2568b0c6d1b0dadc78a814a42a77a4',
        't19-15-23/run.json': '6a97a3495d28ae87c3abb1f34d5bd0e2815d42a4133520d79f76044041896518'}
CLOCK = {'d17-02-budget/runs.jsonl': 'worker_cpu', 's19-02-quiet/runs.jsonl': 'worker_cpu',
         'k20-20-exit-records/runs.jsonl': 'worker_cpu'}
REASONS = ['no timing row', 'over 10 s', 'did not finish', 'timeout-only files', 'X251: other evidence']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def table(b):
    return list(csv.DictReader(io.StringIO(b.decode())))


def split(xs):
    c = Counter(x['verdict'] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def main():
    assert sha256(Path(MODULE[0]).read_bytes()).hexdigest() == MODULE[1]
    archive = table(pinned('u24-08-archive-table/archive_table.csv'))
    log_originals = table(pinned('h26-04-union-by-log/log_originals.csv'))
    unknowns = json.loads(pinned('p24-08-unknowns/unknowns.json'))
    outside = [a for a in archive if a['timed'] == 'False']
    assert split(outside) == dict(total=97, SAT=46, UNSAT=51)
    misses = {m['source']: m for m in unknowns['misses']}
    assert len(misses) == 41

    # the not-qualifying rows of the outside originals, re-read with their printed values
    mine = {a['source'] for a in outside}
    rows = {}
    for log, h in LOGS.items():
        data = (R / log).read_bytes()
        assert sha256(data).hexdigest() == h, log
        for where, r in f2.parse(log, data).items():
            rid = r.get('id') or r['name'].split('_')[0]
            src = next((a['source'] for a in outside if a['id'] == rid), None)
            if src is None:
                continue
            if r['result'] in ('timeout', 'deadline'):
                kind = 'did not finish'
                value = r['result']
            else:
                assert r['result'] == 'certified', where
                clock = Decimal(str(r[CLOCK.get(log, 'cpu')]))
                total = clock + Decimal(str(r['checker_cpu']))
                assert r.get('fits_10s') is False or ('fits_10s' not in r and total > 10), where
                kind = 'over 10 s'
                value = f"{CLOCK.get(log, 'cpu')} {r[CLOCK.get(log, 'cpu')]} + checker {r['checker_cpu']} = {total}"
            rows.setdefault(src, []).append(dict(kind=kind, where=where, value=value, arm=str(r.get('arm', ''))))
    by_lo = {}
    for lo in log_originals:
        if lo['source'] in mine:
            by_lo.setdefault(lo['source'], []).append(lo)
            assert lo['status'] in ('over 10 s', 'failed'), lo
    # the re-read rows agree with H26-04's counts
    for src, los in by_lo.items():
        assert sum(int(l['over_10_s']) for l in los) == sum(r['kind'] == 'over 10 s' for r in rows[src])
        assert sum(int(l['failed']) for l in los) == sum(r['kind'] == 'did not finish' for r in rows[src])
    assert set(by_lo) == set(rows)

    out_rows = []
    for a in sorted(outside, key=lambda a: a['id']):
        d = a['source']
        rs = rows.get(d, [])
        m = misses.get(d)
        reasons = {
            'no timing row': not rs,
            'over 10 s': any(r['kind'] == 'over 10 s' for r in rs),
            'did not finish': any(r['kind'] == 'did not finish' for r in rs),
            'timeout-only files': a['timeout_only'] == 'True',
            'X251: other evidence': bool(m) and m['category'] == 'other completed evidence'}
        if a['timeout_only'] == 'True':
            assert m and m['category'] == 'files only after timeouts'
        assert any(reasons.values()), a['id']
        over = [r for r in rs if r['kind'] == 'over 10 s']
        comparison = ('missing: no row in the eight timing logs' if not rs else
                      'over: ' + '; '.join(f"{r['where']} {r['value']}" for r in over))
        out_rows.append(dict(id=a['id'], source=d, verdict=a['verdict'],
                             reasons=';'.join(k for k in REASONS if reasons[k]),
                             **{k.replace(' ', '_').replace(':', '').replace('-', '_'): reasons[k] for k in REASONS},
                             ten_second_comparison=comparison,
                             timing_rows_over_10s=len(over),
                             timing_rows_not_finished=sum(r['kind'] == 'did not finish' for r in rs),
                             x251_category=m['category'] if m else '',
                             evidence_class=a['strongest_class'], evidence_record=a['first_strongest_record'],
                             evidence_records=a['strongest_records'],
                             input_digest_location_u24_03=a['input_digest_location_u24_03'], replay=a['replay']))
    assert split(out_rows) == dict(total=97, SAT=46, UNSAT=51)
    counts = {k: split([r for r in out_rows if k in r['reasons'].split(';')]) for k in REASONS}
    combos = Counter(r['reasons'] for r in out_rows)
    union = [r for r in out_rows if r['reasons']]
    assert split(union) == split(out_rows)

    # the 22 X251 misses without a checked file
    unavailable = [m for m in unknowns['misses'] if m['category'] == 'unavailable (no checked file)']
    assert len(unavailable) == 22
    labels = Counter(m['truth'] for m in unavailable)
    all312 = {a['source'] for a in archive}
    x251 = [dict(id=m['id'], source=m['source'], label=m['truth'], in_312=m['source'] in all312,
                 in_97=m['source'] in mine, ten_second_comparison='unavailable: no checked file')
            for m in sorted(unavailable, key=lambda m: m['id'])]
    assert not any(x['in_312'] or x['in_97'] for x in x251)
    other = Counter(m['category'] for m in unknowns['misses'] if m['category'] != 'unavailable (no checked file)')
    in312 = {m['source'] for m in unknowns['misses'] if m['category'] != 'unavailable (no checked file)'}
    assert in312 <= all312

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('outside.csv', out_rows), ('x251_unavailable.csv', x251)):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    out = dict(task='H26-06', inputs=dict(PINS, **LOGS), module=dict(zip(('path', 'sha256'), MODULE)),
               outside=split(out_rows), reasons=counts, reason_combinations=dict(sorted(combos.items())),
               union_of_reasons=split(union),
               ten_second_comparison=dict(Counter(r['ten_second_comparison'].split(':')[0] for r in out_rows)),
               evidence_classes={k: split([r for r in out_rows if r['evidence_class'] == k])
                                 for k in sorted({r['evidence_class'] for r in out_rows})},
               x251=dict(misses=41, unavailable=dict(total=22, labels=dict(labels)),
                         unavailable_overlap_with_312=0, unavailable_overlap_with_97=0,
                         in_312_by_category=dict(other)),
               files={n: sha256((OUT / n).read_bytes()).hexdigest() for n in ('outside.csv', 'x251_unavailable.csv')})
    (OUT / 'outside.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k not in ('inputs', 'files')}, indent=1))


if __name__ == '__main__':
    main()
