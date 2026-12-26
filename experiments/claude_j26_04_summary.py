"""J26-04: check both populations in the I26-07 summary (tables.json): census, subtotals and outside_312.
tables.json is parsed strictly: a repeated name in any object, NaN or Infinity, or a non-integer count (a boolean
included, since False == 0 in Python) is a failure. Every field of census, subtotals and outside_312 is then compared
with a value rebuilt from the records, in a fixed order, and the first failing field is named:
  census       the 480 positions of the eight history-pinned logs (I26-01 census): total and over / timeout /
               deadline; the fit rows split by population, 282 on checked originals (U24-08 archive) and 60 on
               the AS9 inputs outside it
  subtotals    checked (312) by verdict; timed (a recorded F25-08 call) and the three exclusion categories from the
               raw rows; the overlapping reasons, 'no timing row' / 'over 10 s' / 'did not finish' from the raw rows,
               'timeout-only files' from the U24-08 timeout_only flag and 'X251: other evidence' from the P24-08
               category; positions_fit from the raw rows and the verified / selected-file / selected-call counts
               from I26-02's per-position relation; explicit pairs on the 312 and qualifying pairs from the raw rows
               (I26-04 check); comparison_qualifies from the coverage rows' flag
  outside_312  AS9 inputs with rows, the 22 unresolved inputs and their P24-08 labels
The set of names in each of the three objects must equal the rebuilt set (no missing or extra field).
Controls on temporary copies: 342 assigned to the checked group, a compensating swap (342 / 0, total kept), a SAT /
UNSAT swap in one subtotal, repeated JSON names in both orders, false zero counts (a 0 and a false), a string count,
a missing and an extra field.
Outputs: experiments/results/j26-04-summary/{summary.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_j26_04_summary
Written by Opus (Claude Opus 5.5) for todo.md task J26-04.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import tempfile

R = Path('experiments/results')
TABLES = R / 'i26-07-corrected-tables'
OUT = R / 'j26-04-summary'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'i26-02-verified-vs-selected/positions.csv':
        'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407'}
TABLE_PINS = {'tables.json': 'fe2a8ce20f2e55cf1d0232638d276821ad95555064e313d8aada92f372f30b7f',
              'coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8',
           'experiments/claude_i26_04_explicit_pairs.py':
           'd8a3c81f80b965281817c48aa435c8b2241b3ae1d60832908650ac8dfbc9d4da'}
SECTIONS = ('census', 'subtotals', 'outside_312')
DROP = object()


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


class Strict(Exception):
    pass


def strict_loads(text):
    """json.loads that rejects repeated names (with their path) and non-finite numbers."""
    dups = []

    def pairs(items):
        c = Counter(k for k, _ in items)
        dups.extend(f'{k!r} x{n}' for k, n in c.items() if n > 1)
        return dict(items)

    def const(x):
        raise Strict(f'non-finite number {x}')

    data = json.loads(text, object_pairs_hook=pairs, parse_constant=const)
    if dups:
        raise Strict('repeated JSON name(s) ' + ', '.join(dups))
    return data


def vsplit(items, verdict):
    c = Counter(verdict[h] for h in items)
    return dict(SAT=c['SAT'], UNSAT=c['UNSAT'], total=len(items))


def reference():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    from experiments import claude_i26_01_log_sections as i1
    from experiments import claude_i26_04_explicit_pairs as i4
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    manifest = json.loads(pinned('as9-futoshiki-large/manifest.json'))
    as9 = {m['sha256'] for m in manifest}
    census_rows = json.loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    pos, errors = i1.census(logs, census_rows, {a['id']: h for h, a in archive.items()}, manifest)
    assert not errors, errors[0]
    pairs, _, problems = i4.check(i4.raw_rows(logs), pos)
    assert not problems, problems[0]
    assert all(p['digest'] in archive or p['digest'] in as9 for p in pos.values())
    verdict = {h: a['verdict'] for h, a in archive.items()}
    cls = Counter(p['cls'] for p in pos.values())
    fit = Counter('checked' if p['digest'] in archive else 'outside' for p in pos.values() if p['cls'] == 'fit')
    census = dict(total=len(pos), over=cls['over'], timeout=cls['timeout'], deadline=cls['deadline'],
                  fit_on_checked=fit['checked'], fit_outside_312=fit['outside'])

    timed = {r['source'] for r in csv.DictReader(io.StringIO(pinned('f25-08-companion/companion.csv').decode()))}
    rows = {h: Counter(p['cls'] for p in pos.values() if p['digest'] == h) for h in archive}
    excl = [h for h in archive if h not in timed]
    assert all(rows[h]['fit'] for h in timed) and not any(rows[h]['fit'] for h in excl)
    missing = [h for h in excl if not sum(rows[h].values())]
    unfinished_only = [h for h in excl if sum(rows[h].values()) and not rows[h]['over']]
    over = [h for h in excl if rows[h]['over']]
    unknowns = json.loads(pinned('p24-08-unknowns/unknowns.json'))['misses']
    x251 = {m['source'] for m in unknowns if m['category'] == 'other completed evidence'}
    unresolved = {m['source']: m['truth'] for m in unknowns if m['category'] == 'unavailable (no checked file)'}
    rel = Counter(q['relation'] for q in csv.DictReader(io.StringIO(
        pinned('i26-02-verified-vs-selected/positions.csv').decode())))
    assert sum(rel.values()) == fit['checked']
    cov = list(csv.DictReader(io.StringIO((TABLES / 'coverage.csv').read_text())))  # pinned in main()
    on = [k for k, _, _ in pairs if k[2] in archive]
    subtotals = {
        'checked': vsplit(archive, verdict), 'timed': vsplit(timed, verdict),
        'missing': vsplit(missing, verdict), 'unfinished only': vsplit(unfinished_only, verdict),
        'completed over budget': vsplit(over, verdict),
        'reason: no timing row': vsplit(missing, verdict),
        'reason: over 10 s': vsplit(over, verdict),
        'reason: did not finish': vsplit([h for h in excl if rows[h]['timeout'] + rows[h]['deadline']], verdict),
        'reason: timeout-only files': vsplit([h for h in excl if archive[h].get('timeout_only') in (True, 'True')],
                                             verdict),
        'reason: X251: other evidence': vsplit([h for h in excl if h in x251], verdict),
        'positions_fit': fit['checked'],
        'positions_verified': sum(n for r, n in rel.items() if r.startswith('verified')),
        'positions_selected_files': sum(n for r, n in rel.items() if r.startswith('verified, selected files')),
        'positions_selected_call': rel['verified, selected files, selected call'],
        'explicit_pairs_on_312': len(on),
        'explicit_pairs_qualifying': sum(all(r['exit'] for r in rs) for k, rs, _ in pairs if k[2] in archive),
        'comparison_qualifies': sum(r['comparison_qualifies'] == 'True' for r in cov)}
    outside = dict(as9_inputs=len({p['digest'] for p in pos.values() if p['digest'] in as9}),
                   unresolved=len(unresolved), unresolved_labels=dict(Counter(unresolved.values())))
    return dict(census=census, subtotals=subtotals, outside_312=outside)


def walk(exp, got, path):
    """Yield (path, problem) in a fixed order: names first, then values, recursing in sorted name order."""
    if isinstance(exp, dict):
        if not isinstance(got, dict):
            yield path, f'expected an object, found {json.dumps(got)}'
            return
        for k in sorted(set(exp) - set(got)):
            yield f'{path}.{k}', 'missing'
        for k in sorted(set(got) - set(exp)):
            yield f'{path}.{k}', f'not in the records (value {json.dumps(got[k])})'
        for k in sorted(set(exp) & set(got)):
            yield from walk(exp[k], got[k], f'{path}.{k}')
    elif type(got) is not int:
        yield path, f'{json.dumps(got)} is not an integer count (records {exp})'
    elif got != exp:
        yield path, f'{got}; records {exp}'


def check(d, ref):
    try:
        t = strict_loads((d / 'tables.json').read_text())
    except (Strict, ValueError) as e:
        return [('tables.json', str(e))]
    out = []
    for s in SECTIONS:
        out += walk(ref[s], t.get(s), s) if s in t else [(s, 'missing')]
    return out


def main():
    real = {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())}
    for f, h in TABLE_PINS.items():
        assert real[f] == h, f
    ref = reference()
    problems = check(TABLES, ref)
    assert not problems, problems
    assert ref['census'] == dict(total=480, over=17, timeout=92, deadline=29, fit_on_checked=282, fit_outside_312=60)

    cases = []
    tmp = Path(tempfile.mkdtemp(prefix='j26-04-'))
    try:
        def ctrl(name, edit, first):
            d = tmp / f'case{len(cases)}'
            shutil.copytree(TABLES, d)
            text = (d / 'tables.json').read_text()
            (d / 'tables.json').write_text(edit(text))
            probs = check(d, ref)
            assert bool(probs) == bool(first), (name, probs)
            if first:
                assert first in f'{probs[0][0]}: {probs[0][1]}', (name, first, probs)
            cases.append(dict(case=name, rejected=bool(probs), first_failing_field=probs[0][0] if probs else None,
                              problems=[f'{p}: {m}' for p, m in probs]))

        def setv(*path_val):
            def edit(text):
                t = json.loads(text)
                for path, v in path_val:
                    *head, last = path
                    o = t
                    for k in head:
                        o = o[k]
                    if v is DROP:
                        del o[last]
                    else:
                        o[last] = v
                return json.dumps(t, indent=1, sort_keys=True) + '\n'
            return edit

        def raw(old, new):
            def edit(text):
                assert text.count(old) == 1, old
                return text.replace(old, new)
            return edit

        ctrl('positive: unchanged copy', lambda t: t, None)
        ctrl('positive: the same JSON reserialised compactly with names reordered',
             lambda t: json.dumps(json.loads(t), separators=(',', ':')), None)
        ctrl('342 assigned to the checked group (fit_on_checked 342)', setv((('census', 'fit_on_checked'), 342)),
             'census.fit_on_checked: 342; records 282')
        ctrl('compensating swap: fit_on_checked 342, fit_outside_312 0 (sum and total kept at 480)',
             setv((('census', 'fit_on_checked'), 342), (('census', 'fit_outside_312'), 0)),
             'census.fit_on_checked: 342; records 282')
        ctrl('compensating swap within a subtotal: timed SAT / UNSAT exchanged (total 215 kept)',
             setv((('subtotals', 'timed', 'SAT'), 92), (('subtotals', 'timed', 'UNSAT'), 123)),
             'subtotals.timed.SAT: 92; records 123')
        ctrl('compensating swap across fields: positions_verified 246, positions_selected_files 252',
             setv((('subtotals', 'positions_verified'), 246), (('subtotals', 'positions_selected_files'), 252)),
             'subtotals.positions_selected_files: 252; records 246')
        ctrl('repeated JSON name, false value first: "fit_on_checked": 342 before the true 282',
             raw('"fit_on_checked": 282,', '"fit_on_checked": 342,\n  "fit_on_checked": 282,'),
             "tables.json: repeated JSON name(s) 'fit_on_checked' x2")
        ctrl('repeated JSON name, false value last: the true 282 then "fit_on_checked": 342',
             raw('"fit_on_checked": 282,', '"fit_on_checked": 282,\n  "fit_on_checked": 342,'),
             "tables.json: repeated JSON name(s) 'fit_on_checked' x2")
        ctrl('false zero count: census.deadline 0', setv((('census', 'deadline'), 0)), 'census.deadline: 0; records 29')
        ctrl('false zero count: unfinished only set to 0 / 0 / 0',
             setv((('subtotals', 'unfinished only'), dict(SAT=0, UNSAT=0, total=0))),
             'subtotals.unfinished only.UNSAT: 0; records 1')
        ctrl('false zero written as a boolean: explicit_pairs_qualifying false',
             setv((('subtotals', 'explicit_pairs_qualifying'), False)),
             'subtotals.explicit_pairs_qualifying: false is not an integer count')
        ctrl('count written as a string: census.total "480"', setv((('census', 'total'), '480')),
             'census.total: "480" is not an integer count')
        ctrl('missing field: outside_312.unresolved removed', setv((('outside_312', 'unresolved'), DROP)),
             'outside_312.unresolved: missing')
        ctrl('extra field: census.fit 342 added', setv((('census', 'fit'), 342)),
             'census.fit: not in the records')
        ctrl('non-finite number: census.over NaN', raw('"over": 17', '"over": NaN'), 'tables.json: non-finite')
    finally:
        shutil.rmtree(tmp)
    assert {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())} == real

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'summary.json').write_text(json.dumps(dict(
        task='J26-04', modules=MODULES, inputs=PINS, tables_json_sha256=real['tables.json'], rebuilt=ref,
        result='every field of census, subtotals and outside_312 equals the rebuilt value'),
        indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='J26-04', tables_digests=real, tables_unchanged=True,
                                                       cases=cases), indent=1, sort_keys=True) + '\n')
    print(ref['census'])
    for c in cases:
        print(' ', 'REJECT' if c['rejected'] else 'pass  ', c['case'], '|', (c['problems'] or [''])[0][:90])


if __name__ == '__main__':
    main()
