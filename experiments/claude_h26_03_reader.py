"""H26-03: the corrected reader, combining H26-01's argument handling and H26-02's receipt validation.
  python3 -B -m experiments.claude_h26_03_reader                                    the reviewed originals
  python3 -B -m experiments.claude_h26_03_reader --companion DIR --receipts DIR     supplied copies
Arguments: H26-01's strict parser, imported unchanged (--companion DIR or --companion=DIR, either order, at most once;
unknown, abbreviated, repeated, empty and missing options and directories without the check's files are usage
errors). Checks, read-only and in order:
  1. pins       H26-01, H26-02 and G26-08 by full sha256; then G26-08's pins: the G26-01, G26-02, F25-08 and F25-06
                modules, the four reviewed originals and the D25-02 history list;
  2. history    the nine D25-02 history references (git cat-file -e), as in G26-08;
  3. companion  F25-08's reference rows are rebuilt from the pinned sources (the eight logs, each compared with its
                history revision through git show); then G26-01's strict check of DIR/companion.csv and summary.json;
  4. receipts   G26-02's pinned records are loaded; then H26-02's check of DIR/replay.json (strict structure first,
                then G26-02's links and exact recount) and DIR/locations.tsv.
The outcomes are kept apart, and every one is printed:
  exit 0  OK          every check ran and passed;
  exit 1  FAILED      a check ran and found invalid content (each error printed);
  exit 2  INCOMPLETE  no invalid content found, but a check could not run: Git history, a pinned file or a pinned
                      source is unavailable or differs (the check is marked UNAVAILABLE with the reason);
  exit 3  usage error, nothing checked (stderr);
  exit 4  ERROR       a checker raised an unexpected exception (reported as one line; no traceback).
No check falls back to another directory: the output names each directory read. The command writes no files of its
own; the default receipt check links the two reviewed files into a temporary directory, removed afterwards.
Controls and the read trace: experiments/claude_h26_03_controls.py.
Written by Opus (Claude Opus 5.5) for todo.md task H26-03.
"""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_h26_01_reader.py': '7b33e9ee7bdc4949be8b8b27f41f1c7b8f039c025d34bcaf33ef69dffeff38d2',
           'experiments/claude_h26_02_receipt_counts.py':
               'd24816d282a8947b594c6ff664ecde3646c2a10bddd31d764359bbb3cff80751',
           'experiments/claude_g26_08_verify.py': '2114312c39f544651da39087d074c1171a7635ed2e8f337cabc769fb63ce035c'}
UNAVAILABLE = (OSError, AssertionError, subprocess.CalledProcessError)


def own_pins():
    out = []
    for p, h in MODULES.items():
        if not Path(p).is_file():
            out.append(f'pins: {p} is missing')
        elif sha256(Path(p).read_bytes()).hexdigest() != h:
            out.append(f'pins: {p} differs from its reviewed sha256 {h[:16]}')
    return out


def why(e):
    return f'{type(e).__name__}: {e}'.splitlines()[0][:200]


def checks(given):
    """Returns (exit code, lines); given = {option: absolute directory}."""
    from experiments import claude_g26_08_verify as g8
    problems = g8.pins()
    if problems:
        return 2, problems + ['INCOMPLETE: a pinned file is missing or changed, so nothing was checked; use a '
                              'tracked checkout at or after the reviewed revision']
    lines = ['pins: OK (7 modules, 4 reviewed originals, D25-02 history list)']
    from experiments import claude_g26_01_strict_check as g1
    from experiments import claude_g26_02_replay_links as g2
    from experiments import claude_h26_02_receipt_counts as h2
    invalid, unavailable, crashed = False, [], False
    try:
        n, missing = g8.history()
    except UNAVAILABLE as e:
        n, missing = 9, [f'git unavailable ({why(e)})']
    # companion
    where = str(given.get('--companion', g1.f8.OUT))
    if missing:
        lines += [f'history: {len(missing)} of {n} history references unavailable, e.g. {missing[0]}',
                  f'companion ({where}): UNAVAILABLE: it compares the eight logs with their D25-02 history '
                  'revisions (git show); run it in a clone with full Git history']
        unavailable.append('companion')
    else:
        lines.append(f'history: OK ({n} D25-02 history references resolve)')
        try:
            rows = g1.f8.compute(g1.f8.sources())
        except UNAVAILABLE as e:
            rows = None
            lines.append(f'companion ({where}): UNAVAILABLE: a pinned F25-08 source could not be read or differs '
                         f'({why(e)})')
            unavailable.append('companion')
        if rows is not None:
            try:
                errors = g1.validate(Path(where), rows)
            except Exception as e:
                errors, crashed = [f'ERROR: checker raised {why(e)}'], True
            invalid |= bool(errors) and not crashed
            lines += [f'companion ({where}): OK'] if not errors else [f'companion ({where}): {e}' for e in errors]
    # receipts
    tmp = None
    if '--receipts' in given:
        where, d = str(given['--receipts']), given['--receipts']
    else:
        where = 'midnight replay.json + F25-05 locations.tsv'
        d = tmp = Path(tempfile.mkdtemp(prefix='h26-03-'))
        (d / 'replay.json').symlink_to((g2.R / g2.REPLAY[0]).resolve())
        (d / 'locations.tsv').symlink_to((g2.R / g2.LOCATIONS).resolve())
    try:
        try:
            src = g2.records()
        except UNAVAILABLE as e:
            src = None
            lines.append(f'receipts ({where}): UNAVAILABLE: a pinned G26-02 record could not be read or differs '
                         f'({why(e)})')
            unavailable.append('receipts')
        if src is not None:
            try:
                errors, _ = h2.validate(d, src)
            except Exception as e:
                errors = [f'checker error: {why(e)}']
            bad = [e for e in errors if e.startswith('checker error: ')]
            crashed |= bool(bad)
            invalid |= bool(errors) and not bad
            lines += [f'receipts ({where}): OK'] if not errors else [f'receipts ({where}): {e}' for e in errors]
    finally:
        if tmp:
            shutil.rmtree(tmp)
    if crashed:
        return 4, lines + ['ERROR: a checker raised an exception; the result is not a verdict']
    if invalid:
        return 1, lines + ['FAILED'] + ([f'INCOMPLETE as well: the {" and ".join(unavailable)} check did not run']
                                         if unavailable else [])
    if unavailable:
        return 2, lines + [f'INCOMPLETE: the {" and ".join(unavailable)} check did not run']
    return 0, lines + ['OK']


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    problems = own_pins()
    if problems:
        print('\n'.join(problems + ['INCOMPLETE: nothing was checked; use a tracked checkout at or after the '
                                    'reviewed revision']))
        return 2
    from experiments import claude_h26_01_reader as h1
    if argv == ['--help']:
        print(__doc__.strip())
        return 0
    try:
        given = h1.parse(argv)
    except h1.Usage as e:
        print(f'usage error: {e}', file=sys.stderr)
        print('usage: python3 -B -m experiments.claude_h26_03_reader [--companion DIR] [--receipts DIR]',
              file=sys.stderr)
        return 3
    for name in h1.OPTIONS:
        print(f'{name[2:]} directory: {given[name]} (supplied)' if name in given else
              f'{name[2:]} directory: {h1.DEFAULTS[name]}')
    code, lines = checks(given)
    print('\n'.join(lines))
    return code


if __name__ == '__main__':
    sys.exit(main())
