"""K26-06: one read-only reader for the I26-07 tables and the complete K26-01 companion.
  python3 -B -m experiments.claude_k26_06_reader [--tables DIR]
DIR (default experiments/results/i26-07-corrected-tables) holds tables.json and the five tables it lists. To read
the complete companion, combine the four I26-07 data CSVs with the K26-01 changes.csv and tables.json in one
directory. The command writes nothing. Exit status:
  0  OK: every stage passed and the change log is complete (23 entries, each bound to its source)
  4  LEGACY: every stage passed except that the change log is the reviewed 17-entry I26-07 log (byte for byte); its
     six missing H26-04 entries are listed. Any other incomplete log is FAILED.
  1  FAILED: the tables disagree with the records (each failure is named) or cannot be read as tables
  2  INCOMPLETE: a source record, a pinned module or the Git history is unavailable; nothing was judged
  3  usage error: unknown, repeated or empty option, or no such directory
All references are built before any table is read. Stages, in order (* gates the later ones):
  file list *    K26-02: strict manifest; task, the 13 input and 5 output names and the directory's file set from the
                 reviewed I26-07 producer, before any listed file is read; sources (INCOMPLETE) then digests
  identity *     J26-03 via J26-07          summary *      J26-04 via J26-07
  answers        U24-08 via J26-07          timing         J26-02 via J26-07
  pairs          J26-01 via J26-07          exclusions     J26-05 via J26-07
  per-original   I26-08 via J26-07
  change log     K26-03: every record bound to its archived observation or summary, values, generated
                 explanations, JSON types and counts by name; plus unchanged_fields (as in J26-07)
  eligibility    K26-04: comparator kinds, explicit pairs and qualification derived from raw rows, compared with
                 the coverage.csv flags and tables.json subtotals
The J26-07 reader, K26-02, K26-03 and K26-04 are imported unchanged with their sha256 pinned (J26-07 pins its own
J26 modules and I26-08). Fields compared only with the reviewed wording are listed at the end of every run.
Written by Opus (Claude Opus 5.5) for todo.md task K26-06.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

R = Path('experiments/results')
DEFAULT = R / 'i26-07-corrected-tables'
MODULES = {'experiments/claude_j26_07_check_tables.py':
           '23970de7274502560da4a0b7d23d5f0de392ab4c0cbccaae3c942ae39fba4d80',
           'experiments/claude_k26_02_file_list.py': '08f0fa43477f9e0546b323f6eebe32a513fa83d159d5ec24db6558f5bda62d7d',
           'experiments/claude_k26_03_change_sources.py':
           '958db1e704d1032463bb90a8a98ce1b47878666120ebd9f4f1f6f929261f0c23',
           'experiments/claude_k26_04_eligibility.py':
           'a4d9f7706d1d93a9f86aaa5847859e2fb6b2614544e94083de879106ee17a0e7'}
LEGACY_CHANGES = 'f39dcc1cc9255e4d5a12dd0c71b8c2d0101643109d858713677fa35875299cd9'  # I26-07 changes.csv
UNAVAILABLE = (OSError, AssertionError, subprocess.CalledProcessError, ImportError, KeyError)
READ_ERRORS = (ValueError, KeyError, TypeError, IndexError, UnicodeDecodeError, AttributeError)
USAGE = 'usage: python3 -B -m experiments.claude_k26_06_reader [--tables DIR]'


class Usage(Exception):
    pass


def parse(argv):
    tables, i = None, 0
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
    return d


def references():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, f'{m} differs from its pinned sha256'
    from experiments import claude_j26_07_check_tables as j7
    from experiments import claude_k26_02_file_list as k2
    from experiments import claude_k26_03_change_sources as k3
    from experiments import claude_k26_04_eligibility as k4
    ref = dict(j7=j7, k2=k2, k3=k3, k4=k4, j7ref=j7.references(), k2ref=k2.reference(), k3ref=k3.reference())
    raw, positions, archive, as9, selected = k4.load_inputs()
    pair_rows, sel_rows, _, problems = k4.derive(raw, positions, archive, as9, selected)
    assert not problems and len(pair_rows) == 60 and len(sel_rows) == 215
    ref.update(pairs=pair_rows, selected=sel_rows)
    return ref


def stage_change_log(d, ref):
    found = ref['k3'].check(d, ref['k3ref'])
    out = [f'{k}: {x}' for k, xs in found.items() for x in xs]
    j6 = ref['j7ref']['j6']
    _, actual, _ = ref['j7ref']['mods']['j6'].check(d, j6)
    t = json.loads((d / 'tables.json').read_text())
    changed = {k[2] for k in actual if k[0] == 'h26-08-coverage-table/coverage.csv'}
    want = [c for c in j6['frozen_cov'][0] if c not in changed]
    if t.get('unchanged_fields') != want:
        out.append(f"values: tables.json unchanged_fields {t.get('unchanged_fields')}; frozen H26-08 columns "
                   f'without a difference {want}')
    missing = [f'missing: {" ".join(k)}' for k, b in sorted(ref['k3ref']['bind'].items())
               if b['explanation'].startswith('K26-01:')]
    is_legacy = sorted(out) == sorted(f'records: {x}' for x in missing) and \
        sha256((d / 'changes.csv').read_bytes()).hexdigest() == LEGACY_CHANGES
    entries = len((d / 'changes.csv').read_text().splitlines()) - 1
    return dict(failures=[] if is_legacy else out, legacy=is_legacy, entries=entries, missing=missing)


def stage_eligibility(d, ref):
    return ref['k4'].compare(ref['selected'], ref['pairs'], d)


def fixed_wording(ref):
    """Columns no stage derives from a source record (the task label is now derived by K26-02)."""
    return [c for c in ref['j7'].unverified() if c != 'tables.json task']


def show(name, res):
    print(f'{name}: ' + ('OK' if not res else f'{len(res)} failure(s)'))
    for x in res[:12]:
        print(f'  {x[:240]}')
    if len(res) > 12:
        print(f'  ... and {len(res) - 12} more')


def main(argv):
    try:
        d = parse(argv)
    except Usage as e:
        print(f'usage error: {e}', file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 3
    print(f'tables: {d.resolve() if d != DEFAULT else DEFAULT}')
    try:
        ref = references()
    except UNAVAILABLE as e:
        print(f'reference: UNAVAILABLE ({type(e).__name__}: {str(e)[:200]})')
        print('INCOMPLETE: nothing was checked')
        return 2

    verdict, findings, stage = ref['k2'].check(d, ref['k2ref'])
    if verdict == 'INCOMPLETE':
        print('file list: sources UNAVAILABLE')
        for x in findings:
            print(f'  {x}')
        print('INCOMPLETE: the tables were not judged')
        return 2
    show('file list', findings)
    bad, gate, legacy = bool(findings), 'file list' if findings else None, False
    stages = [(n, f, g) for n, f, g in ref['j7'].STAGES if n != 'change log']
    stages += [('change log', stage_change_log, False), ('eligibility', stage_eligibility, False)]
    for name, fn, gates in stages:
        if gate:
            print(f'{name}: NOT CHECKED ({gate} failed)')
            continue
        try:
            res = fn(d, ref['j7ref'] if fn.__module__ != __name__ else ref)
        except READ_ERRORS as e:
            res = [f'the tables could not be read for this check ({type(e).__name__}: {str(e)[:120]})']
        if isinstance(res, dict):  # the change log stage
            legacy = res['legacy']
            if legacy:
                print(f"change log: LEGACY (the reviewed 17-entry I26-07 log; {len(res['missing'])} entries missing)")
                for x in res['missing']:
                    print(f'  {x}')
                continue
            if not res['failures']:
                print(f"change log: OK (complete: {res['entries']} entries, each bound to its source)")
                continue
            res = res['failures']
        if isinstance(res, tuple):  # J26-07 stage returning (failures, notes)
            res = res[0]
        show(name, res)
        if res:
            bad = True
            if gates:
                gate = name
    print('compared with the reviewed I26-07 wording only (not derived from source records): ' +
          ', '.join(fixed_wording(ref)))
    if bad:
        print('FAILED')
        return 1
    print('LEGACY: the tables agree with the records; the change log is the 17-entry I26-07 log' if legacy else
          'OK: the tables agree with the records; the change log is complete')
    return 4 if legacy else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
