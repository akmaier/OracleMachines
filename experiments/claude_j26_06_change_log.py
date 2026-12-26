"""J26-06: verify the I26-07 change log (changes.csv, 17 entries) against the frozen H26 and the I26 records, in both
directions, with five separate kinds of finding:
  omitted        a frozen value that differs from the corrected or rebuilt value, with no entry
  repeated       two entries for the same (table, key, field)
  wrong old      an entry whose 'frozen' value is not the value in the frozen file
  stale digest   a sha256 in tables.json 'inputs' or 'files' that is not the file's digest
  substantive    an entry whose 'corrected' value is not the corrected / rebuilt value, an entry for a field that did
                 not change, or a tables.json 'changes' count that disagrees with changes.csv
Frozen per-input table (H26-08 coverage.csv): every field of every row is compared with I26-07 coverage.csv; each
difference must have exactly one entry with both values, and every entry must be such a difference. H26-05
originals.csv 'matched' is compared with I26-07 positions.csv positions_selected_files per original.
Frozen summaries: H26-04 union.json (rows, matched, unmatched, log_originals, outside_union) is rebuilt from the raw
positions of the eight logs (I26-01 census) and I26-02's per-position relation. The rebuild is first restricted to the
399 rows H26-04 read (without K20-22 r1901 and T19-15) and must reproduce the frozen values exactly; the rebuild over
all 480 rows then gives the corrected values. H26-08 coverage.json totals are recounted from the I26-07 coverage rows
(checked by J26-02 and J26-05). H26-05 interpretation.json: the label entry is checked against I26-02's counts.
Controls on temporary copies of the I26-07 directory: an omitted entry, a repeated entry, a wrong old value, a stale
digest (inputs and files), a wrong corrected value and an invented change, each reported under its own kind only.
Outputs: experiments/results/j26-06-change-log/{verification.json, differences.csv, controls.json}
Run from the repository root: python3 -B -m experiments.claude_j26_06_change_log
Written by Opus (Claude Opus 5.5) for todo.md task J26-06.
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
OUT = R / 'j26-06-change-log'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'i26-02-verified-vs-selected/positions.csv':
        'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'h26-04-union-by-log/union.json': '3a1de635cd2a59353ef53c9f91f8f71d74d959ce04e18b323d2afa93588293a0',
        'h26-08-coverage-table/coverage.csv': '0bcf2167d514fd1cfdc60a2ba3ff6c245d6f0b05d4d4f2ebbeb056d82bedc05b',
        'h26-08-coverage-table/coverage.json': '04d3047c0abcfa05656b9e29b9e679cb6fcdbb824a91a51244d5af7d31f158a6',
        'h26-05-serial-interpretation/originals.csv':
        '7752722914a1abce0d03af2d43c3f3f072d65d1d407671f188582bfd079bbec0',
        'h26-05-serial-interpretation/interpretation.json':
        '4b30f79f0c8261190d131baf982a62d5f950e010a6d1609bfd36d2c0d6fa7b82'}
TABLE_PINS = {'changes.csv': 'f39dcc1cc9255e4d5a12dd0c71b8c2d0101643109d858713677fa35875299cd9',
              'tables.json': 'fe2a8ce20f2e55cf1d0232638d276821ad95555064e313d8aada92f372f30b7f'}
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8'}
UNREAD = ('r1901.rows', 'T19-15')
KINDS = ('omitted', 'repeated', 'wrong old', 'stale digest', 'substantive')
COV = 'h26-08-coverage-table/coverage.csv'
STATUS = ('matched', 'unmatched', 'over 10 s', 'failed')  # best first


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def rows_of(b):
    return list(csv.DictReader(io.StringIO(b.decode() if isinstance(b, bytes) else b)))


def vs(items, verdict):
    c = Counter(verdict[h] for h in items)
    return dict(SAT=c['SAT'], UNSAT=c['UNSAT'], total=len(items))


def union_view(pos, raw_fits, rel, archive, keep):
    """H26-04's union.json parts recounted over the positions `keep` (checked originals only)."""
    verdict = {h: a['verdict'] for h, a in archive.items()}
    cls = {}
    for at in keep:
        p = pos[at]
        if p['digest'] not in archive and p['cls'] == 'fit':
            cls[at] = 'fit outside the 312'
        elif p['cls'] == 'fit':
            cls[at] = 'matched' if rel[at]['relation'].startswith('verified') else 'unmatched'
        elif p['cls'] == 'over':
            cls[at] = 'over 10 s'
        else:
            cls[at] = 'failed'
    reason = {}
    for at, c in cls.items():
        if c == 'fit outside the 312':
            continue
        if c == 'matched':
            reason[at] = f"matched: {rel[at]['e25_05_class']}"
        elif c == 'unmatched':
            reason[at] = f"unmatched: {rel[at]['e25_05_class']}"
        elif c == 'over 10 s':
            reason[at] = ('over 10 s: fits_10s false' if raw_fits.get(at) is False
                          else 'over 10 s: clock + checker > 10 s')
        else:
            reason[at] = f"failed: {pos[at]['cls']}"
    on = [at for at in keep if pos[at]['digest'] in archive]
    lo = {}
    for at in on:
        lo.setdefault((pos[at]['log'], pos[at]['digest']), []).append(cls[at])
    status = {k: min(v, key=STATUS.index) for k, v in lo.items()}
    timed = {h for (_, h), s in status.items() if s == 'matched'}
    outside = [h for h in archive if h not in timed]
    observed = {}
    for (log, h), s in status.items():
        if h in timed:
            continue
        c = Counter(cls[at] for at in on if pos[at]['digest'] == h and pos[at]['log'] == log)
        d = {'status': s}
        if c['failed']:
            d['failed'] = c['failed']
        if c['over 10 s']:
            d['over_10_s'] = c['over 10 s']
        observed.setdefault(archive[h]['id'], {})[log] = d
    unm = [at for at in on if cls[at] == 'unmatched']
    mat = [at for at in on if cls[at] == 'matched']
    return {
        'rows.total': len(keep),
        **{f'rows.by_class.{k}': n for k, n in Counter(cls[at] for at in keep
                                                       if cls[at] != 'fit outside the 312').items()},
        **{f'rows.by_reason.{k}': n for k, n in Counter(reason.values()).items()},
        'rows.by_class (fit outside the 312)': sum(c == 'fit outside the 312' for c in cls.values()) or 'not counted',
        'matched.positions': len(mat),
        **{f'matched.by_class.{k}': n for k, n in Counter(rel[at]['e25_05_class'] for at in mat).items()},
        'unmatched.positions': len(unm),
        **{f'unmatched.by_log.{k}': n for k, n in Counter(pos[at]['log'] for at in unm).items()},
        'unmatched.originals': sorted({archive[pos[at]['digest']]['id'] for at in unm}),
        **{f'log_originals.by_status.{k}': n for k, n in Counter(status.values()).items()},
        'log_originals.pairs': len(status),
        'outside_union.SAT': vs(outside, verdict)['SAT'], 'outside_union.UNSAT': vs(outside, verdict)['UNSAT'],
        **{f'outside_union.not_observed_in_any_log.{k}': v
           for k, v in vs([h for h in outside if not any(hh == h for _, hh in status)], verdict).items()},
        **{f'outside_union.observed_detail.{i}': d for i, d in observed.items()},
    }


def frozen_union(u):
    out = {'rows.total': u['rows']['total']}
    for part in ('by_class', 'by_reason'):
        out.update({f'rows.{part}.{k}': n for k, n in u['rows'][part].items()})
    out['rows.by_class (fit outside the 312)'] = 'not counted'
    out['matched.positions'] = u['matched']['positions']
    out.update({f'matched.by_class.{k}': n for k, n in u['matched']['by_class'].items()})
    out['unmatched.positions'] = u['unmatched']['positions']
    out.update({f'unmatched.by_log.{k}': n for k, n in u['unmatched']['by_log'].items()})
    out['unmatched.originals'] = sorted(u['unmatched']['originals'])
    out.update({f'log_originals.by_status.{k}': n for k, n in u['log_originals']['by_status'].items()})
    out['log_originals.pairs'] = u['log_originals']['pairs']
    o = u['outside_union']
    out.update({'outside_union.SAT': o['SAT'], 'outside_union.UNSAT': o['UNSAT']})
    out.update({f'outside_union.not_observed_in_any_log.{k}': v for k, v in o['not_observed_in_any_log'].items()})
    out.update({f'outside_union.observed_detail.{i}': d for i, d in o['observed_detail'].items()})
    return out


def coverage_totals(cov):
    verdict = {r['source']: r['verdict'] for r in cov}
    t = {}
    for f in ('check', 'comparison', 'timing'):
        for k in sorted({r[f] for r in cov}):
            t[f"totals.{f}['{k}']"] = vs([r['source'] for r in cov if r[f] == k], verdict)
    t['totals.checked'] = vs(list(verdict), verdict)
    t['totals.replayed'] = vs([r['source'] for r in cov if r['answer_replayed']], verdict)
    t['totals.timed'] = vs([r['source'] for r in cov if r['timing_call']], verdict)
    t['totals.comparison_same_fields'] = vs([r['source'] for r in cov if r['comparison_same_fields'] == 'True'],
                                            verdict)
    t['totals.comparison_qualifying'] = vs([r['source'] for r in cov if r['comparison_qualifies'] == 'True'], verdict)
    reasons = sorted({x for r in cov for x in r['timing_missing'].split(';') if x})
    for k in reasons:
        t[f"totals.outside_by_missing_condition['{k}']"] = vs(
            [r['source'] for r in cov if k in r['timing_missing'].split(';')], verdict)
    return t


def frozen_totals(c):
    t = {}
    for f in ('check', 'comparison', 'timing', 'outside_by_missing_condition'):
        for k, v in c['totals'][f].items():
            t[f"totals.{f}['{k}']"] = v
    for f in ('checked', 'replayed', 'timed', 'comparison_same_fields', 'comparison_qualifying'):
        t[f'totals.{f}'] = c['totals'][f]
    return t


def show(v):
    return v if isinstance(v, str) else json.dumps(v, sort_keys=True)


def reference():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    from experiments import claude_i26_01_log_sections as i1
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    manifest = json.loads(pinned('as9-futoshiki-large/manifest.json'))
    census_rows = json.loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    pos, errors = i1.census(logs, census_rows, {a['id']: h for h, a in archive.items()}, manifest)
    assert not errors, errors[0]
    from experiments import claude_i26_04_explicit_pairs as i4
    raw = {k: v[0] for k, v in i4.raw_rows(logs).items()}
    raw_fits = {k: r.get('fits_10s', r.get('fits')) for k, r in raw.items()}
    rel = {q['position']: q for q in rows_of(pinned('i26-02-verified-vs-selected/positions.csv'))}

    frozen_u = frozen_union(json.loads(pinned('h26-04-union-by-log/union.json')))
    read399 = [at for at in pos if pos[at]['section'] not in UNREAD]
    assert len(read399) == 399
    view399 = union_view(pos, raw_fits, rel, archive, read399)
    assert view399 == frozen_u, sorted(set(view399.items()) ^ set(frozen_u.items()), key=str)[:6]
    view480 = union_view(pos, raw_fits, rel, archive, list(pos))

    frozen_cov = rows_of(pinned(COV))
    frozen_t = frozen_totals(json.loads(pinned('h26-08-coverage-table/coverage.json')))
    h5 = rows_of(pinned('h26-05-serial-interpretation/originals.csv'))
    interp = json.loads(pinned('h26-05-serial-interpretation/interpretation.json'))
    relc = Counter(q['relation'] for q in rel.values())
    return dict(archive=archive, frozen_u=frozen_u, view480=view480, frozen_cov=frozen_cov, frozen_t=frozen_t,
                h5=h5, interp=interp, verified=sum(n for k, n in relc.items() if k.startswith('verified')),
                selected_files=sum(n for k, n in relc.items() if k.startswith('verified, selected files')))


def check(d, ref):
    """Return {kind: [findings]} for the copy of the I26-07 tables in d, and the list of actual differences."""
    found = {k: [] for k in KINDS}
    log = rows_of((d / 'changes.csv').read_text())
    tables = json.loads((d / 'tables.json').read_text())
    cov = rows_of((d / 'coverage.csv').read_text())
    pos_t = {r['source']: r for r in rows_of((d / 'positions.csv').read_text())}

    # every actual difference: (table, key, field) -> (frozen, corrected)
    actual = {}
    new = {r['source']: r for r in cov}
    for f in ref['frozen_cov']:
        n = new.get(f['source'])
        if n is None:
            continue
        for c, v in f.items():
            if c in n and n[c] != v:
                actual[(COV, f['id'], c)] = (v, n[c])
    for k, v in ref['frozen_u'].items():
        w = ref['view480'].get(k)
        if w != v:
            actual[('h26-04-union-by-log/union.json', '(summary)', k)] = (show(v), show(w if w is not None else
                                                                                       'absent'))
    for k, w in ref['view480'].items():
        if k not in ref['frozen_u']:
            actual[('h26-04-union-by-log/union.json', '(summary)', k)] = ('absent', show(w))
    now_t = coverage_totals(cov)
    for k in sorted(set(ref['frozen_t']) | set(now_t)):
        v, w = ref['frozen_t'].get(k, 'absent'), now_t.get(k, 'absent')
        if v != w:
            actual[('h26-08-coverage-table/coverage.json', '(summary)', k)] = (show(v), show(w))
    h5_bad = [r['id'] for r in ref['h5'] if pos_t.get(r['source'], {}).get('positions_selected_files') != r['matched']]
    label = ('252 matched positions' in ref['interp']['kinds'],
             sum(int(r['matched']) for r in ref['h5']) == ref['selected_files'])
    # the two label entries are renamings; their facts are checked here
    actual[('h26-05-serial-interpretation/originals.csv', '(column)', 'matched')] = (
        'matched (summary label: 252 matched positions)',
        f"positions_selected_files ({ref['selected_files']} in all); positions_verified ({ref['verified']}) given "
        f"separately")
    actual[('h26-05-serial-interpretation/interpretation.json', '(summary)', "kinds['252 matched positions'] (label)")] = (
        '252 matched positions', f"{ref['selected_files']} selected-file positions ({ref['verified']} verified "
                                 f"positions)")
    if h5_bad or not all(label):
        found['substantive'].append(f'H26-05 matched column disagrees with positions_selected_files for {h5_bad[:5]}'
                                    f' or the label is absent')

    seen = Counter((r['table'], r['key'], r['field']) for r in log)
    for k, n in seen.items():
        if n > 1:
            found['repeated'].append(f'{k[0]} {k[1]} {k[2]}: {n} entries')
    for r in log:
        k = (r['table'], r['key'], r['field'])
        if k not in actual:
            found['substantive'].append(f'{k[0]} {k[1]} {k[2]}: logged, but the field did not change')
            continue
        old, cur = actual[k]
        if r['frozen'] != old:
            found['wrong old'].append(f"{k[0]} {k[1]} {k[2]}: logged frozen {r['frozen']!r}; frozen file {old!r}")
        if r['corrected'] != cur:
            found['substantive'].append(f"{k[0]} {k[1]} {k[2]}: logged corrected {r['corrected']!r}; records {cur!r}")
    for k, (old, cur) in sorted(actual.items(), key=str):
        if k not in seen:
            found['omitted'].append(f'{k[0]} {k[1]} {k[2]}: {old} -> {cur}, no entry')

    for name, h in tables['inputs'].items():
        if sha256((R / name).read_bytes()).hexdigest() != h:
            found['stale digest'].append(f'tables.json inputs {name}: {h[:16]}; file {sha256((R / name).read_bytes()).hexdigest()[:16]}')
    for name, h in tables['files'].items():
        got = sha256((d / name).read_bytes()).hexdigest()
        if got != h:
            found['stale digest'].append(f'tables.json files {name}: {h[:16]}; file {got[:16]}')
    ch = tables['changes']
    by_field = Counter(f"{r['table']} {r['field']}" for r in log)
    if ch['total'] != len(log):
        found['substantive'].append(f"tables.json changes.total {ch['total']}; changes.csv has {len(log)} entries")
    if sum(ch['by_source'].values()) != len(log) or Counter(r['source'] for r in log) != Counter(ch['by_source']):
        found['substantive'].append('tables.json changes.by_source disagrees with changes.csv')
    if sum(ch['by_field'].values()) != len(log):
        found['substantive'].append('tables.json changes.by_field does not add up to changes.csv')
    return found, actual, by_field


def edit_log(d, fn):
    """Rewrite changes.csv in a copy with fn, keeping tables.json's change counts and file digest consistent."""
    log = rows_of((d / 'changes.csv').read_text())
    log = fn(log)
    with (d / 'changes.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, ['table', 'key', 'field', 'frozen', 'corrected', 'source'], lineterminator='\n')
        w.writeheader()
        w.writerows(log)
    t = json.loads((d / 'tables.json').read_text())
    by_field = Counter()
    for r in log:
        by_field[f"{r['table']} {r['field']}"] += 1
    t['changes'] = dict(total=len(log), by_source=dict(Counter(r['source'] for r in log)), by_field=dict(by_field))
    t['files']['changes.csv'] = sha256((d / 'changes.csv').read_bytes()).hexdigest()
    (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')


def main():
    real = {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())}
    for f, h in TABLE_PINS.items():
        assert real[f] == h, f
    ref = reference()
    found, actual, _ = check(TABLES, ref)
    log = rows_of((TABLES / 'changes.csv').read_text())
    logged = {(r['table'], r['key'], r['field']) for r in log}
    assert len(log) == 17 and logged <= set(actual)
    assert sum(1 for k in logged if k[0] == COV) == 10
    omitted = sorted(k for k in actual if k not in logged)
    assert all(k[0] == 'h26-04-union-by-log/union.json' for k in omitted) and len(omitted) == 6, omitted
    assert not any(found[k] for k in KINDS if k != 'omitted')

    cases = []
    tmp = Path(tempfile.mkdtemp(prefix='j26-06-'))
    try:
        def ctrl(name, edit, expect):
            d = tmp / f'case{len(cases)}'
            shutil.copytree(TABLES, d)
            edit(d)
            got, _, _ = check(d, ref)
            extra = {k: [x for x in got[k] if x not in found[k]] for k in KINDS}
            kinds = sorted(k for k in KINDS if extra[k])
            assert kinds == sorted(expect), (name, kinds, extra)
            cases.append(dict(case=name, new_findings={k: v for k, v in extra.items() if v}))

        def entry(table, key, field):
            return lambda r: (r['table'], r['key'], r['field']) == (table, key, field)

        is02401 = entry(COV, '02401', 'comparison_observation')
        isd97 = entry(COV, 'd9748eb30378b8eb', 'timing_missing')
        istotal = entry('h26-04-union-by-log/union.json', '(summary)', 'rows.total')

        def tj(fn):
            def edit(d):
                t = json.loads((d / 'tables.json').read_text())
                fn(t)
                (d / 'tables.json').write_text(json.dumps(t, indent=1, sort_keys=True) + '\n')
            return edit

        ctrl('positive: unchanged copy', lambda d: None, [])
        ctrl('omitted: the 02401 placeholder entry removed (counts and digest refreshed)',
             lambda d: edit_log(d, lambda log: [r for r in log if not is02401(r)]), ['omitted'])
        ctrl('omitted: the rows.total entry removed', lambda d: edit_log(d, lambda log: [r for r in log
                                                                                     if not istotal(r)]),
             ['omitted'])
        ctrl('repeated: the d9748eb3 timing_missing entry written twice',
             lambda d: edit_log(d, lambda log: log + [r for r in log if isd97(r)]), ['repeated'])
        ctrl("wrong old: d9748eb3 timing_missing frozen 'no timing row' logged as 'missing'",
             lambda d: edit_log(d, lambda log: [dict(r, frozen='missing') if isd97(r) else r for r in log]),
             ['wrong old'])
        ctrl('wrong old: rows.total frozen 399 logged as 480',
             lambda d: edit_log(d, lambda log: [dict(r, frozen='480') if istotal(r) else r for r in log]),
             ['wrong old'])
        ctrl('stale digest: tables.json inputs digest of the frozen H26-08 coverage.csv changed',
             tj(lambda t: t['inputs'].update({COV: '0' * 64})), ['stale digest'])
        ctrl('stale digest: positions.csv rows reordered (content kept) without refreshing its digest',
             lambda d: (d / 'positions.csv').write_text(
                 ''.join([(d / 'positions.csv').read_text().splitlines(True)[0]] +
                         (d / 'positions.csv').read_text().splitlines(True)[1:][::-1])), ['stale digest'])
        ctrl('substantive: rows.total corrected logged as 481',
             lambda d: edit_log(d, lambda log: [dict(r, corrected='481') if istotal(r) else r for r in log]),
             ['substantive'])
        ctrl('substantive: an invented change (02401 timing_call logged as changed)',
             lambda d: edit_log(d, lambda log: log + [dict(table=COV, key='02401', field='timing_call',
                                                           frozen='r19-02-low-load/runs.jsonl line 1 $',
                                                           corrected='r19-02-low-load/runs.jsonl line 3 $',
                                                           source='invented')]), ['substantive'])
        ctrl('substantive: tables.json changes.total 16 with 17 entries', tj(lambda t: t['changes'].update(total=16)),
             ['substantive'])
    finally:
        shutil.rmtree(tmp)
    assert {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())} == real

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'differences.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, ['table', 'key', 'field', 'frozen', 'corrected_or_rebuilt', 'logged'],
                           lineterminator='\n')
        w.writeheader()
        for k, (old, cur) in sorted(actual.items(), key=str):
            w.writerow(dict(table=k[0], key=k[1], field=k[2], frozen=old, corrected_or_rebuilt=cur,
                            logged='yes' if k in logged else 'no'))
    (OUT / 'verification.json').write_text(json.dumps(dict(
        task='J26-06', modules=MODULES, inputs=PINS, tables=TABLE_PINS,
        reproduction='the union.json recount over the 399 rows H26-04 read reproduces every compared frozen value',
        entries=len(log), differences=len(actual), logged=len(logged), per_input_entries=10, other_entries=7,
        findings={k: found[k] for k in KINDS}), indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='J26-06', tables_digests=real, tables_unchanged=True,
                                                       baseline_findings={k: len(found[k]) for k in KINDS},
                                                       cases=cases), indent=1, sort_keys=True) + '\n')
    for k in KINDS:
        print(k, len(found[k]))
        for x in found[k]:
            print('   ', x[:160])
    for c in cases:
        print(' ', c['case'], '|', {k: v[0][:80] for k, v in c['new_findings'].items()})


if __name__ == '__main__':
    main()
