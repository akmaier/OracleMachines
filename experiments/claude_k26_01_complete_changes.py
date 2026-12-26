"""K26-01: the complete 23-entry change log as a companion to the I26-07 tables.
The six entries J26-06 found missing are derived here from the archived rows of the eight logs (I26-01 census) and
the frozen H26-04 union.json, and each explanation is built from the positions that cause it. The 17 I26-07 entries
are kept byte for byte and in order; the six are inserted after the last H26-04 entry. The four I26-07 data CSVs are
not copied: the companion manifest pins them by the same digests.
The summary is rebuilt on a temporary copy of I26-07 (changes.csv replaced, tables.json 'changes' and the
changes.csv digest recomputed, nothing else touched). On that copy:
  - J26-06 check: all 23 actual differences have exactly one entry with both values, every entry is an actual
    difference, no stale digest and no count disagreement (both directions, all five kinds empty);
  - the J26-07 reader (subprocess) exits 0 with no 'note: known' line and no failure;
  - the J26-07 reader on the unchanged I26-07 directory still exits 0 with exactly six notes.
Controls on further copies of the companion (J26-06 check in process): each of the six new entries removed, repeated,
with a wrong frozen value and with a wrong corrected value is reported under its own kind only.
Outputs: experiments/results/k26-01-complete-changes/{changes.csv, tables.json, verification.json}
Run from the repository root: python3 -B -m experiments.claude_k26_01_complete_changes
Written by Opus (Claude Opus 5.5) for todo.md task K26-01.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
SRC = R / 'i26-07-corrected-tables'
OUT = R / 'k26-01-complete-changes'
UNION = 'h26-04-union-by-log/union.json'
MODULES = {'experiments/claude_j26_06_change_log.py': '6aa6744dccb9560f239dcb84298393eef70d65a71c0a57a79d1b8f6f262bd3cc',
           'experiments/claude_j26_07_check_tables.py':
           '23970de7274502560da4a0b7d23d5f0de392ab4c0cbccaae3c942ae39fba4d80',
           'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8'}
TABLE_PINS = {'changes.csv': 'f39dcc1cc9255e4d5a12dd0c71b8c2d0101643109d858713677fa35875299cd9',
              'tables.json': 'fe2a8ce20f2e55cf1d0232638d276821ad95555064e313d8aada92f372f30b7f',
              'coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69',
              'outside_312.csv': '3eda2806bac0672cc0f2e88016a2d134a4e6af4715c08fc1b697d45237afe7f0',
              'positions.csv': '5863ea8c58467cde865ea72fd8f3f3eb3480d23255c9d85101bca5d05bc045c2',
              'unresolved.csv': '3e80921e88c7907f68277233875153ff29cd0da308fecbf49d3610afb84ef974'}
DATA = ('coverage.csv', 'outside_312.csv', 'positions.csv', 'unresolved.csv')
HEADER = ['table', 'key', 'field', 'frozen', 'corrected', 'source']


def digests(d):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).iterdir()) if p.is_file()}


def csv_bytes(rows):
    o = io.StringIO()
    csv.writer(o, lineterminator='\n').writerows(rows)
    return o.getvalue().encode()


def json_bytes(t):
    return (json.dumps(t, indent=1, sort_keys=True) + '\n').encode()


def at_path(u, dotted):
    """A value of the frozen union.json by J26-06's dotted field name (None when absent); no key contains a dot."""
    v = u
    for part in dotted.split('.'):
        if not isinstance(v, dict) or part not in v:
            return None
        v = v[part]
    return v


def derive(j6, ref):
    """The six omitted entries, each with values from J26-06's rebuild and an explanation from the positions."""
    from experiments import claude_i26_01_log_sections as i1
    archive = ref['archive']
    manifest = json.loads(j6.pinned('as9-futoshiki-large/manifest.json'))
    census_rows = json.loads(j6.pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    pos, errors = i1.census(logs, census_rows, {a['id']: h for h, a in archive.items()}, manifest)
    assert not errors and len(pos) == 480
    unread = [at for at in pos if pos[at]['section'] in j6.UNREAD]
    timeouts = Counter(pos[at]['section'] for at in unread if pos[at]['cls'] == 'timeout')
    on_checked = Counter(pos[at]['section'] for at in unread if pos[at]['digest'] in archive)
    pairs = lambda keep: {(pos[at]['log'], pos[at]['digest']) for at in keep if pos[at]['digest'] in archive}
    read = [at for at in pos if at not in set(unread)]
    new_pairs = sorted(pairs(pos) - pairs(read))
    assert len(new_pairs) == 1, new_pairs
    (log, h), = new_pairs
    rows_new = [at for at in pos if (pos[at]['log'], pos[at]['digest']) == (log, h)]
    cls = Counter(pos[at]['cls'] for at in rows_new)
    sections = sorted({pos[at]['section'] for at in rows_new})
    oid, verdict = archive[h]['id'], archive[h]['verdict']
    assert pairs(read) - pairs(pos) == set() and on_checked == {sections[0]: len(rows_new)}
    assert h not in {hh for _, hh in pairs(read)}, 'the original already had a row H26-04 read'

    where = f"{log} {sections[0]}"
    why = {
        'rows.by_reason.failed: timeout':
            f"K26-01: + {timeouts['r1901.rows']} K20-22 r1901 timeouts + {timeouts['T19-15']} T19-15 timeouts "
            f"(rows H26-04 did not read)",
        'log_originals.by_status.failed':
            f"K26-01: new (log, original) pair {where} x {oid}, only {len(rows_new)} timeout rows, status failed",
        'log_originals.pairs':
            f"K26-01: + 1 (log, original) pair {where} x {oid}; the other {len(unread) - len(rows_new)} unread "
            f"rows (T19-15) are outside the 312",
        'outside_union.not_observed_in_any_log.UNSAT':
            f"K26-01: {oid} ({verdict}) now has rows in {where}; UNSAT count",
        'outside_union.not_observed_in_any_log.total':
            f"K26-01: {oid} ({verdict}) now has rows in {where}; total count",
        f'outside_union.observed_detail.{oid}':
            f"K26-01: {oid} has {len(rows_new)} timeout rows in {where} and no other log row",
    }
    assert verdict == 'UNSAT' and set(cls) == {'timeout'}
    assert len(unread) - len(rows_new) == sum(pos[at]['section'] == 'T19-15' for at in unread)
    return why, dict(timeouts=dict(timeouts), new_pair=[log, h, oid, verdict], new_pair_rows=dict(cls),
                     section=sections[0])


def write_companion(d, entries, base):
    (d / 'changes.csv').write_bytes(csv_bytes([HEADER, *entries]))
    t = json.loads(json.dumps(base))
    t['changes'] = dict(total=len(entries), by_source=dict(Counter(r[-1] for r in entries)),
                        by_field=dict(Counter(f'{r[0]} {r[2]}' for r in entries)))
    t['files']['changes.csv'] = sha256((d / 'changes.csv').read_bytes()).hexdigest()
    (d / 'tables.json').write_bytes(json_bytes(t))


def reader(d):
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_j26_07_check_tables', '--tables', str(d)],
                       capture_output=True, text=True)
    lines = p.stdout.splitlines()
    assert 'Traceback' not in p.stdout + p.stderr, p.stderr[-800:]
    return dict(exit=p.returncode, result=lines[-1] if lines else '', stderr=p.stderr.splitlines(),
                notes=[x for x in lines if x.strip().startswith('note: known')],
                stages={x.split(':')[0]: x.split(': ', 1)[1] for x in lines
                        if x.split(':')[0] in ('identity', 'summary', 'answers', 'timing', 'pairs', 'exclusions',
                                               'per-original', 'change log')})


def main():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    real = digests(SRC)
    assert real == TABLE_PINS, 'I26-07 tables differ from the reviewed pins'
    from experiments import claude_j26_06_change_log as j6
    ref = j6.reference()
    union = json.loads(j6.pinned(UNION))

    header, *old = list(csv.reader(io.StringIO((SRC / 'changes.csv').read_text())))
    assert header == HEADER and len(old) == 17
    found, actual, _ = j6.check(SRC, ref)
    omitted = sorted(k for k in actual if k not in {(r[0], r[1], r[2]) for r in old})
    assert len(actual) == 23 and len(omitted) == 6 and all(k[0] == UNION for k in omitted), omitted
    assert [x for k, v in found.items() if k != 'omitted' for x in v] == [] and len(found['omitted']) == 6

    why, facts = derive(j6, ref)
    assert sorted(why) == sorted(k[2] for k in omitted)
    new = []
    for k in omitted:
        frozen, corrected = actual[k]
        direct = at_path(union, k[2])
        assert (j6.show(direct) if direct is not None else 'absent') == frozen, (k, direct, frozen)
        new.append([k[0], k[1], k[2], frozen, corrected, why[k[2]]])
    last = max(i for i, r in enumerate(old) if r[0] == UNION)
    entries = old[:last + 1] + new + old[last + 1:]
    assert [r for r in entries if r not in new] == old

    tmp = Path(tempfile.mkdtemp(prefix='k26-01-')).resolve()
    try:
        d = tmp / 'tables'
        shutil.copytree(SRC, d)
        base = json.loads((d / 'tables.json').read_text())
        write_companion(d, entries, base)
        after = digests(d)
        assert {f: after[f] for f in DATA} == {f: real[f] for f in DATA}
        t_new, t_old = json.loads((d / 'tables.json').read_text()), base
        changed_keys = sorted(k for k in set(t_new) | set(t_old) if t_new.get(k) != t_old.get(k))
        assert changed_keys == ['changes', 'files'] and \
            {k: v for k, v in t_new['files'].items() if k != 'changes.csv'} == \
            {k: v for k, v in t_old['files'].items() if k != 'changes.csv'}
        found, actual2, _ = j6.check(d, ref)
        assert actual2 == actual and all(not v for v in found.values()), found
        logged = {(r[0], r[1], r[2]): (r[3], r[4]) for r in entries}
        assert logged == actual and len(entries) == len(logged) == 23  # both directions, no repeats
        run_new, run_old = reader(d), reader(SRC)
        assert run_new['exit'] == 0 and not run_new['notes'] and set(run_new['stages'].values()) == {'OK'}, run_new
        assert run_old['exit'] == 0 and len(run_old['notes']) == 6, run_old

        controls = []
        def control(name, kind, edit):
            c = tmp / f'c{len(controls)}'
            shutil.copytree(d, c)
            rows = [list(r) for r in entries]
            edit(rows)
            write_companion(c, rows, base)
            f, _, _ = j6.check(c, ref)
            got = {k: len(v) for k, v in f.items() if v}
            assert got == {kind: 1}, (name, got, f)
            controls.append(dict(case=name, expected=kind, found={k: v for k, v in f.items() if v}))

        for i, r in enumerate(new):
            j = entries.index(r)
            name = r[2]
            control(f'{name}: entry removed', 'omitted', lambda rows, j=j: rows.pop(j))
            control(f'{name}: entry repeated', 'repeated', lambda rows, j=j: rows.insert(j, list(rows[j])))
            control(f'{name}: wrong frozen value', 'wrong old', lambda rows, j=j: rows[j].__setitem__(3, 'x'))
            control(f'{name}: wrong corrected value', 'substantive',
                    lambda rows, j=j: rows[j].__setitem__(4, 'x'))
        assert digests(SRC) == real
        OUT.mkdir(parents=True, exist_ok=True)
        for f in ('changes.csv', 'tables.json'):
            shutil.copyfile(d / f, OUT / f)
    finally:
        shutil.rmtree(tmp)

    by_source = Counter(r[-1] for r in entries)
    (OUT / 'verification.json').write_text(json.dumps(dict(
        task='K26-01', companion_of='I26-07',
        modules={m: h for m, h in MODULES.items()},
        i26_07_digests=real,
        companion_digests={f: sha256((OUT / f).read_bytes()).hexdigest() for f in ('changes.csv', 'tables.json')},
        data_csvs_pinned_unchanged=list(DATA),
        entries=dict(total=len(entries), kept_from_i26_07=len(old), added=len(new), sources=len(by_source)),
        added=[dict(zip(HEADER, r)) for r in new],
        derivation=facts,
        both_directions=dict(actual_differences=len(actual), entries=len(entries), unmatched_entries=0,
                             unlogged_differences=0, j26_06_kinds={k: 0 for k in j6.KINDS}),
        reader_on_companion=run_new, reader_on_i26_07=dict(exit=run_old['exit'], notes=run_old['notes']),
        controls=controls), indent=1, sort_keys=True) + '\n')
    print('entries', len(entries), '| added', len(new), '| reader on companion', run_new['exit'], run_new['result'],
          '| notes', len(run_new['notes']), '| I26-07 notes', len(run_old['notes']), '| controls', len(controls))


if __name__ == '__main__':
    main()
