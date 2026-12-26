"""J26-07: one read-only command checking the revised reader tables against the source records.
  python3 -B -m experiments.claude_j26_07_check_tables [--tables DIR]
DIR (default experiments/results/i26-07-corrected-tables) must hold coverage.csv, positions.csv, outside_312.csv,
unresolved.csv, tables.json and changes.csv. The command writes nothing. Exit status:
  0  OK: every check passed (known findings, listed, are reported as notes)
  1  FAILED: the tables disagree with the records (each failure is named), or cannot be read as tables
  2  INCOMPLETE: a source record, a pinned module or the Git history is unavailable; nothing was checked
  3  usage error: unknown, repeated or empty option, or a directory without the six files
All references are built before any table is read, so a missing dependency never looks like bad data. Stages, in
order; a stage marked * gates the later ones (if it fails, they are reported as not checked):
  identity *         J26-03: header, field counts, unique keys, ids, labels and row counts of the four CSVs, parsed
                     as lists before any dictionary is built; changed values only where no stage below derives them
  summary *          J26-04: tables.json read strictly (repeated names, NaN, non-integer counts); census, subtotals
                     and outside_312 rebuilt for both populations
  answers            U24-08 archive_table.csv: answer_replayed, answer_evidence, answer_record per original
  timing             J26-02: selected call, printed sum, serial / pooled, timing logs, category, exclusion blanks
  pairs              J26-01: both endpoints of every named comparator, pair identity, 24 / 36 pair counts
  exclusions         J26-05: the 97 exclusions and all 215 comparison descriptions against the raw rows
  per-original       I26-08: sections, positions, receipts and pair counts per original and per AS9 input; plus
                     positions.csv rows_all_sections
  change log         J26-06: changes.csv in both directions, digests, change counts; unchanged_fields
Each J26 module and I26-08 is imported unchanged with its sha256 pinned. Fields that no stage derives from a source
record are listed at the end (checked only against the reviewed I26-07 wording).
Written by Opus (Claude Opus 5.5) for todo.md task J26-07.
"""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys

R = Path('experiments/results')
DEFAULT = R / 'i26-07-corrected-tables'
FILES = ('coverage.csv', 'positions.csv', 'outside_312.csv', 'unresolved.csv', 'tables.json', 'changes.csv')
MODULES = {'experiments/claude_j26_01_pair_endpoints.py':
           '142cfd68c368725db686d675107b735337089d71c6d8b2623a85e0101ddd8383',
           'experiments/claude_j26_02_selected_times.py':
           '0f6b106a3e489a97efa14778e1c2d50c601d82740c5a885a8484d81c6994ff1c',
           'experiments/claude_j26_03_row_identity.py':
           '66df1ce2339ff4556b2d3d9553d4e261b8726d2c765305c5eabbe1be45ba8e54',
           'experiments/claude_j26_04_summary.py':
           '570533117138bfaadb8dc021f500e4975c2d707d5c933a64cc68e3cf84370b19',
           'experiments/claude_j26_05_exclusions_comparisons.py':
           '32a0cdfcd90c37f48f3b7cd2ffec1b45b109ea420472c6f2523a81eb00d4cc3b',
           'experiments/claude_j26_06_change_log.py':
           '6aa6744dccb9560f239dcb84298393eef70d65a71c0a57a79d1b8f6f262bd3cc',
           'experiments/claude_i26_08_check_tables.py':
           'a2a8d161ac622b011c6b5eb28029af661c262f526a54e2e8de3b855e03960908'}
PINS = {'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
        'i26-07-corrected-tables/coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69'}
# J26-06's six findings on the reviewed I26-07 change log: changes implied by the r1901 / T19-15 correction in
# H26-04 union.json that the log does not record. Reported as notes; any other change-log finding fails.
KNOWN_OMISSIONS = (
    'h26-04-union-by-log/union.json (summary) log_originals.by_status.failed: 19 -> 20, no entry',
    'h26-04-union-by-log/union.json (summary) log_originals.pairs: 260 -> 261, no entry',
    'h26-04-union-by-log/union.json (summary) outside_union.not_observed_in_any_log.UNSAT: 48 -> 47, no entry',
    'h26-04-union-by-log/union.json (summary) outside_union.not_observed_in_any_log.total: 93 -> 92, no entry',
    'h26-04-union-by-log/union.json (summary) outside_union.observed_detail.d9748eb30378b8eb: absent -> '
    '{"k20-22-replay-cpu/run.json": {"failed": 9, "status": "failed"}}, no entry',
    'h26-04-union-by-log/union.json (summary) rows.by_reason.failed: timeout: 71 -> 92, no entry')
# Columns each stage derives from source records. A changed value in any other column is reported by `identity`.
DERIVED = {
    'coverage.csv': {
        'identity': ('id', 'source', 'verdict'),
        'answers': ('answer_replayed', 'answer_evidence', 'answer_record'),
        'timing': ('timing', 'timing_call', 'timing_clock_plus_checker', 'timing_logs', 'timing_category',
                   'timing_missing'),
        'pairs': ('comparison', 'comparison_observation', 'explicit_pairs'),
        'exclusions': ('timing_missing', 'rows_all_sections', 'rows_fit', 'rows_over', 'rows_unfinished',
                       'sections_with_rows', 'comparison', 'comparison_observation', 'comparison_same_fields',
                       'comparison_qualifies'),
        'per-original': ('rows_all_sections', 'rows_fit', 'rows_over', 'rows_unfinished', 'sections_with_rows',
                         'positions_verified', 'positions_selected_files', 'positions_selected_call',
                         'positions_other_call_identical', 'positions_different_files',
                         'positions_no_verified_record', 'timing_call', 'check_receipt', 'check', 'explicit_pairs',
                         'explicit_pairs_outcomes', 'explicit_pairs_two_certified', 'explicit_pairs_qualifying',
                         'comparison_qualifies', 'verdict', 'timing_category')},
    'positions.csv': {
        'identity': ('id', 'source', 'verdict'),
        'per-original': ('rows_all_sections', 'positions_fit', 'positions_verified', 'positions_selected_files',
                         'positions_selected_call', 'positions_other_call_identical', 'positions_different_files',
                         'positions_no_verified_record')},
    'outside_312.csv': {
        'identity': ('digest', 'name', 'n', 'k', 'manifest_kind', 'label', 'in_312', 'in_22_unresolved'),
        'pairs': ('explicit_pairs',), 'per-original': ('rows', 'fit', 'timeout', 'explicit_pairs', 'in_312')},
    'unresolved.csv': {'identity': ('id', 'source', 'label', 'in_312')},
    'tables.json': {'summary': ('census', 'subtotals', 'outside_312'),
                    'change log': ('changes', 'files', 'inputs', 'unchanged_fields')},
    'changes.csv': {'change log': ('table', 'key', 'field', 'frozen', 'corrected', 'source')}}
UNAVAILABLE = (OSError, AssertionError, subprocess.CalledProcessError, ImportError, KeyError)


class Usage(Exception):
    pass


def parse(argv):
    tables = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--tables' or a.startswith('--tables='):
            if tables is not None:
                raise Usage('--tables given twice')
            if a == '--tables':
                if i + 1 >= len(argv):
                    raise Usage('--tables needs a directory')
                tables, i = argv[i + 1], i + 2
            else:
                tables, i = a.split('=', 1)[1], i + 1
            if not tables:
                raise Usage('--tables needs a directory')
        else:
            raise Usage(f'unknown argument {a!r}')
    d = Path(tables) if tables is not None else DEFAULT
    if not d.is_dir():
        raise Usage(f'{d} is not a directory')
    missing = [f for f in FILES if not (d / f).is_file()]
    if missing:
        raise Usage(f'{d} lacks ' + ', '.join(missing))
    return d


def references():
    """Import the pinned modules and build every reference. Raises UNAVAILABLE on a missing dependency."""
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, f'{m} differs from its pinned sha256'
    for p, h in PINS.items():
        assert sha256((R / p).read_bytes()).hexdigest() == h, f'{p} differs from its pinned sha256'
    from experiments import claude_i26_08_check_tables as i8
    from experiments import claude_j26_01_pair_endpoints as j1
    from experiments import claude_j26_02_selected_times as j2
    from experiments import claude_j26_03_row_identity as j3
    from experiments import claude_j26_04_summary as j4
    from experiments import claude_j26_05_exclusions_comparisons as j5
    from experiments import claude_j26_06_change_log as j6
    archive = {r['source']: r for r in csv.DictReader(io.StringIO(
        (R / 'u24-08-archive-table/archive_table.csv').read_text()))}
    assert len(archive) == 312
    return dict(mods=dict(i8=i8, j1=j1, j2=j2, j3=j3, j4=j4, j5=j5, j6=j6), archive=archive,
                i8=i8.reference(), j1=j1.reference(), j2=j2.reference(), j3=j3.reference(), j4=j4.reference(),
                j5=j5.reference(), j6=j6.reference())


def derived_columns(f):
    return {c for cols in DERIVED.get(f, {}).values() for c in cols}


def stage_identity(d, ref):
    ident, content, _ = ref['mods']['j3'].check(d, ref['j3'])
    out = list(ident)
    for x in content:
        f, rest = x.split(': ', 1)
        col = rest.split(' ', 3)[2]
        if col not in derived_columns(f):
            out.append(f'{x} (a column no stage derives from the records)')
    return out


def stage_summary(d, ref):
    return [f'{p}: {m}' for p, m in ref['mods']['j4'].check(d, ref['j4'])]


def stage_answers(d, ref):
    out = []
    for r in csv.DictReader(io.StringIO((d / 'coverage.csv').read_text())):
        a = ref['archive'][r['source']]
        for col, src in (('answer_replayed', 'replay'), ('answer_evidence', 'strongest_class'),
                         ('answer_record', 'first_strongest_record')):
            if r[col] != a[src]:
                out.append(f"{r['id']} {col}: table {r[col]!r}; U24-08 {src} {a[src]!r}")
    return out


def stage_timing(d, ref):
    return ref['mods']['j2'].check(d, ref['j2'])


def stage_pairs(d, ref):
    return ref['mods']['j1'].check(d, ref['j1'])[2]


def stage_exclusions(d, ref):
    return ref['mods']['j5'].check(d, ref['j5'])


def stage_per_original(d, ref):
    i8 = ref['mods']['i8']
    fail = i8.check(i8.read_tables(d), ref['i8'])
    out = [f'{k}: {x}' for k, v in fail.items() for x in v]
    rr = ref['i8']['ref']
    for r in csv.DictReader(io.StringIO((d / 'positions.csv').read_text())):
        if r['rows_all_sections'] != str(rr[r['source']]['rows_all_sections']):
            out.append(f"positions: {r['id']} positions.csv rows_all_sections: table {r['rows_all_sections']!r}, "
                       f"logs {rr[r['source']]['rows_all_sections']}")
    return out


def stage_change_log(d, ref):
    found, actual, _ = ref['mods']['j6'].check(d, ref['j6'])
    out, notes = [], []
    for kind, xs in found.items():
        for x in xs:
            if kind == 'omitted' and x in KNOWN_OMISSIONS:
                notes.append(f'known (J26-06): {x}')
            else:
                out.append(f'{kind}: {x}')
    t = json.loads((d / 'tables.json').read_text())
    changed = {k[2] for k in actual if k[0] == 'h26-08-coverage-table/coverage.csv'}
    frozen = list(ref['j6']['frozen_cov'][0])
    want = [c for c in frozen if c not in changed]
    if t.get('unchanged_fields') != want:
        out.append(f"substantive: tables.json unchanged_fields {t.get('unchanged_fields')}; frozen H26-08 columns "
                   f'without a difference {want}')
    return out, notes


STAGES = (('identity', stage_identity, True), ('summary', stage_summary, True), ('answers', stage_answers, False),
          ('timing', stage_timing, False), ('pairs', stage_pairs, False), ('exclusions', stage_exclusions, False),
          ('per-original', stage_per_original, False), ('change log', stage_change_log, False))


def unverified():
    """Columns of the reviewed tables that no stage derives from a source record."""
    out = []
    for f in FILES:
        if f == 'tables.json':
            names = json.loads((DEFAULT / f).read_text())
        else:
            names = next(csv.reader(io.StringIO((DEFAULT / f).read_text())))
        for c in names:
            if c not in derived_columns(f):
                out.append(f'{f} {c}')
    return out


def main(argv):
    try:
        d = parse(argv)
    except Usage as e:
        print(f'usage error: {e}', file=sys.stderr)
        print('usage: python3 -B -m experiments.claude_j26_07_check_tables [--tables DIR]', file=sys.stderr)
        return 3
    print(f'tables: {d.resolve() if d != DEFAULT else DEFAULT}')
    try:
        ref = references()
    except UNAVAILABLE as e:
        print(f'reference: UNAVAILABLE ({type(e).__name__}: {str(e)[:200]})')
        print('INCOMPLETE: nothing was checked')
        return 2
    bad, gate, notes = False, None, []
    for name, fn, gates in STAGES:
        if gate:
            print(f'{name}: NOT CHECKED ({gate} failed)')
            continue
        try:
            res = fn(d, ref)
        except (ValueError, KeyError, TypeError, IndexError, UnicodeDecodeError, AttributeError) as e:
            res = [f'the tables could not be read for this check ({type(e).__name__}: {str(e)[:120]})']
        if isinstance(res, tuple):
            res, more = res
            notes += more
        print(f'{name}: ' + ('OK' if not res else f'{len(res)} failure(s)'))
        for x in res[:12]:
            print(f'  {x[:240]}')
        if len(res) > 12:
            print(f'  ... and {len(res) - 12} more')
        if res:
            bad = True
            if gates:
                gate = name
    for x in notes:
        print(f'note: {x[:240]}')
    print('not derived from source records (checked against the reviewed I26-07 wording only): ' +
          ', '.join(unverified()))
    print('FAILED' if bad else 'OK')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
