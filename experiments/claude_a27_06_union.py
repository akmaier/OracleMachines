"""A27-06: the historical coverage union by recorded evidence class, from existing checked receipts and selected
positions only (no solving, timing or history reads). Every input digest is counted once, in one population:
  checked originals (312)   U24-08 archive rows (answers replayed); timed 215 (J26-02 selected position) + 97 without
  unresolved X251 labels (22)   I26-07 unresolved.csv; no checked file, labels only
  AS9 inputs (12)               I26-07 outside_312.csv; manifest labels only
Recorded evidence classes, each a partition (disjoint, SAT / UNSAT):
  input evidence over all records      U24-08 strongest_class (312)
  input evidence of the qualifying calls  U24-08 qualifying_class (215); U24-05 per_input as the identity check
  receipt of the selected call         I26-07 coverage.csv check, against the I26-02 relation of the selected position
  checker reading                      J26-02 pooled / serial (215)
  why no qualifying time               L26-03 inputs.csv combination (97)
Overlaps before selection, per original:
  completed / unfinished classes of all its positions in the eight logs (I26-01: fit, over, timeout, deadline)
  receipt relations of all its in-budget positions (I26-02)
  qualifying class x all-records class (215)
Counts only: no rate for arbitrary inputs is derived.
Outputs: experiments/results/a27-06-union/{union.csv, counts.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_a27_06_union
Written by Opus (Claude Opus 5.5) for todo.md task A27-06.
"""
from collections import Counter
import copy
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'a27-06-union'
PINS = {
    'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
    'u24-05-two-summaries/summaries.json': 'fac3e90be0749ce52ae0b1610b75a349627db88d047b5a018885f0675227e38b',
    'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
    'i26-02-verified-vs-selected/positions.csv': 'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
    'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
    'i26-07-corrected-tables/coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69',
    'i26-07-corrected-tables/unresolved.csv': '3e80921e88c7907f68277233875153ff29cd0da308fecbf49d3610afb84ef974',
    'i26-07-corrected-tables/outside_312.csv': '3eda2806bac0672cc0f2e88016a2d134a4e6af4715c08fc1b697d45237afe7f0',
    'l26-03-exclusions/inputs.csv': '58f7b79335bc1e0c58143aac3fc5aa5c789a27451c506aacfbe550727d70891d',
}
NAMES = {p: ('i26-01 ' if p.startswith('i26-01') else 'i26-02 ' if p.startswith('i26-02') else '') + p.split('/')[1]
         for p in PINS}
RECEIPT = {'receipt from the same call': 'verified, selected files, selected call',
           'receipt by content (another call, equal bytes)':
           'verified, selected files, another call with identical bytes'}


def load():
    d = {}
    for p, h in PINS.items():
        b = (R / p).read_bytes()
        assert sha256(b).hexdigest() == h, p
        d[NAMES[p]] = json.loads(b) if p.endswith('.json') else list(csv.DictReader(io.StringIO(b.decode())))
    return d


def split(rows, key='verdict'):
    c = Counter(r[key] for r in rows)
    return dict(total=len(rows), SAT=c['SAT'], UNSAT=c['UNSAT'])


def partition(rows, field):
    out = {}
    for v in sorted({r[field] for r in rows}):
        out[v] = split([r for r in rows if r[field] == v])
    assert sum(x['total'] for x in out.values()) == len(rows)
    return out


def build(d):
    """One record per digest, the checks that tie the sources together, and the findings."""
    find = []
    arch = d['archive_table.csv']
    digests = Counter(r['source'] for r in arch)
    find += [f'checked original {h[:16]} appears {n} times' for h, n in digests.items() if n > 1]
    unres = {r['source']: r for r in d['unresolved.csv']}
    as9 = {r['digest']: r for r in d['outside_312.csv']}
    for name, other in (('unresolved', unres), ('AS9', as9)):
        find += [f'{name} digest {h[:16]} is also a checked original' for h in set(other) & set(digests)]
    find += [f'digest {h[:16]} is both unresolved and AS9' for h in set(unres) & set(as9)]
    sel = {r['source']: r['timing_call'] for r in d['originals.csv'] if r['timing_call']}
    mode = {r['source']: r['timing'].rsplit(', ', 1)[1] for r in d['originals.csv'] if r['timing_call']}
    cov = {r['source']: r for r in d['coverage.csv']}
    rel = {r['position']: r for r in d['i26-02 positions.csv']}
    pos = d['i26-01 positions.csv']
    excl = {r['digest']: r['combination'] for r in d['inputs.csv']}
    per_input = {r['source']: r for r in d['summaries.json']['per_input']}
    by_digest_pos = {}
    for p in pos:
        by_digest_pos.setdefault(p['digest'], []).append(p)
    recs = []
    for a in arch:
        h = a['source']
        timed = a['timed'] == 'True'
        if timed != (h in sel):
            find.append(f"{a['id']}: U24-08 timed {a['timed']} but J26-02 selected call "
                        f"{'present' if h in sel else 'absent'}")
        if timed != (h not in excl):
            find.append(f"{a['id']}: timed {a['timed']} but L26-03 exclusion "
                        f"{'absent' if h not in excl else 'present'}")
        if timed and a['timing'] != mode.get(h):
            find.append(f"{a['id']}: U24-08 timing {a['timing']} but J26-02 {mode.get(h)}")
        q = per_input.get(h)
        if timed and (q is None or (q['qualifying'], q['all_records'], q['verdict']) !=
                      (a['qualifying_class'], a['strongest_class'], a['verdict'])):
            find.append(f"{a['id']}: U24-08 classes differ from U24-05 per_input")
        if not timed and q is not None:
            find.append(f"{a['id']}: untimed but in U24-05 per_input")
        c = cov.get(h)
        receipt = c['check'] if c else ''
        if timed:
            r = rel.get(sel[h], {})
            if RECEIPT.get(receipt) != r.get('relation') or r.get('source') != h:
                find.append(f"{a['id']}: selected-call receipt {receipt!r} but I26-02 relation {r.get('relation')!r}")
        ps = by_digest_pos.get(h, [])
        recs.append(dict(
            population='checked original', digest=h, id=a['id'], verdict=a['verdict'], label='',
            timed=timed, selected_position=sel.get(h, ''), checker_reading=mode.get(h, ''),
            all_records_class=a['strongest_class'], qualifying_class=a['qualifying_class'],
            selected_receipt=receipt if timed else '', no_time_reason=excl.get(h, ''),
            position_classes='+'.join(sorted({p['cls'] for p in ps})) or 'no position',
            receipt_relations='+'.join(sorted({rel[p['position']]['relation'] for p in ps
                                               if p['position'] in rel})) or 'no in-budget position'))
    if set(per_input) - {a['source'] for a in arch if a['timed'] == 'True'}:
        find.append('U24-05 per_input names inputs that are not timed checked originals')
    for h, r in unres.items():
        recs.append(dict(population='unresolved X251 label', digest=h, id=r['id'], verdict='', label=r['label'],
                         timed=False, selected_position='', checker_reading='', all_records_class='',
                         qualifying_class='', selected_receipt='', no_time_reason='',
                         position_classes='+'.join(sorted({p['cls'] for p in by_digest_pos.get(h, [])}))
                         or 'no position', receipt_relations=''))
    for h, r in as9.items():
        recs.append(dict(population='AS9 input', digest=h, id=r['name'], verdict='',
                         label=r['label'].split(' (')[0], timed=False, selected_position='', checker_reading='',
                         all_records_class='', qualifying_class='', selected_receipt='', no_time_reason='',
                         position_classes='+'.join(sorted({p['cls'] for p in by_digest_pos.get(h, [])}))
                         or 'no position', receipt_relations=''))
    return recs, find


def counts(recs):
    chk = [r for r in recs if r['population'] == 'checked original']
    timed = [r for r in chk if r['timed']]
    untimed = [r for r in chk if not r['timed']]
    lab = lambda rs: dict(total=len(rs), **Counter(r['label'] for r in rs))  # noqa: E731
    out = dict(
        populations={'checked originals': split(chk), 'timed (selected position)': split(timed),
                     'without a qualifying time': split(untimed),
                     'unresolved X251 labels (labels, no checked answer)':
                         lab([r for r in recs if r['population'] == 'unresolved X251 label']),
                     'AS9 inputs (manifest labels)': lab([r for r in recs if r['population'] == 'AS9 input']),
                     'distinct digests': len({r['digest'] for r in recs}), 'records': len(recs)},
        disjoint={'input evidence over all records (312)': partition(chk, 'all_records_class'),
                  'input evidence over all records, timed (215)': partition(timed, 'all_records_class'),
                  'input evidence over all records, without a qualifying time (97)':
                      partition(untimed, 'all_records_class'),
                  'input evidence of the qualifying calls (215)': partition(timed, 'qualifying_class'),
                  'receipt of the selected call (215)': partition(timed, 'selected_receipt'),
                  'checker reading (215)': partition(timed, 'checker_reading'),
                  'why no qualifying time (97)': partition(untimed, 'no_time_reason')},
        overlaps_before_selection={
            'position classes of each checked original (312)': partition(chk, 'position_classes'),
            'receipt relations of the in-budget positions of each checked original (312)':
                partition(chk, 'receipt_relations'),
            'qualifying class x all-records class (215)': {
                f"{q} | {a}": split([r for r in timed if (r['qualifying_class'], r['all_records_class']) == (q, a)])
                for q, a in sorted({(r['qualifying_class'], r['all_records_class']) for r in timed})},
            'position classes of the unresolved and AS9 inputs': {
                f'{p} | {k}': n for (p, k), n in sorted(Counter(
                    (r['population'], r['position_classes']) for r in recs
                    if r['population'] != 'checked original').items())}})
    return out


def main():
    d = load()
    recs, find = build(d)
    assert not find, find[:5]
    c = counts(recs)
    pop = c['populations']
    assert (pop['checked originals'], pop['timed (selected position)'], pop['without a qualifying time']) == (
        dict(total=312, SAT=169, UNSAT=143), dict(total=215, SAT=123, UNSAT=92), dict(total=97, SAT=46, UNSAT=51))
    assert pop['distinct digests'] == pop['records'] == 312 + 22 + 12

    # controls on in-memory copies of the pinned sources
    ctl = {}

    def case(name, edit):
        e = copy.deepcopy(d)
        edit(e)
        _, f = build(e)
        ctl[name] = dict(rejected=bool(f), findings=f[:3])
    arch = d['archive_table.csv']
    t = [r for r in arch if r['timed'] == 'True']
    s_sat = next(r for r in t if r['verdict'] == 'SAT' and r['strongest_class'] == 'input digest: producing row')
    s_uns = next(r for r in t if r['verdict'] == 'UNSAT' and r['strongest_class'] == 'neither: table only')
    case('unchanged', lambda e: None)
    case('a checked original listed twice', lambda e: e['archive_table.csv'].append(dict(e['archive_table.csv'][0])))
    case('an unresolved label added as a checked original', lambda e: e['archive_table.csv'].append(
        dict(e['archive_table.csv'][-1], source=e['unresolved.csv'][0]['source'], id=e['unresolved.csv'][0]['id'])))
    case('an AS9 input added as a checked original', lambda e: e['archive_table.csv'].append(
        dict(e['archive_table.csv'][-1], source=e['outside_312.csv'][0]['digest'])))

    def swap(e):
        a, b = [next(r for r in e['archive_table.csv'] if r['id'] == x['id']) for x in (s_sat, s_uns)]
        a['strongest_class'], b['strongest_class'] = b['strongest_class'], a['strongest_class']
    case(f"all-records classes of {s_sat['id']} (SAT) and {s_uns['id']} (UNSAT) exchanged (class totals kept)", swap)

    def untime(e):
        r = next(r for r in e['archive_table.csv'] if r['timed'] == 'True')
        r.update(timed='False', timing='', qualifying_class='')
    case('a timed original marked untimed', untime)

    def receipt(e):
        h = next(r['source'] for r in e['coverage.csv'] if r['check'] == 'receipt from the same call')
        next(r for r in e['coverage.csv'] if r['source'] == h)['check'] = \
            'receipt by content (another call, equal bytes)'
    case('a selected-call receipt relabelled (same call -> by content)', receipt)

    def serial(e):
        r = next(r for r in e['originals.csv'] if r['timing'].endswith(', pooled'))
        r['timing'] = r['timing'].rsplit(', ', 1)[0] + ', serial'
    case('a pooled reading relabelled serial in J26-02', serial)
    assert not ctl['unchanged']['rejected'] and all(v['rejected'] for k, v in ctl.items() if k != 'unchanged')

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'union.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(recs)
    (OUT / 'counts.json').write_text(json.dumps(dict(task='A27-06', pins=PINS, **c), indent=1, sort_keys=True)
                                     + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='A27-06', controls=ctl), indent=1, sort_keys=True)
                                       + '\n')
    print(json.dumps(c, indent=1)[:6000])
    for k, v in ctl.items():
        print(k, v['rejected'], v['findings'][:1])


if __name__ == '__main__':
    main()
