"""H26-01: a reader command that checks exactly the directories it is given.
  python3 -B -m experiments.claude_h26_01_reader                                    the reviewed originals
  python3 -B -m experiments.claude_h26_01_reader --companion DIR --receipts DIR     supplied copies
Each option may be written --companion DIR or --companion=DIR, in either order, at most once. It wraps G26-08's
verify() unchanged (module sha256 pinned): pins, the D25-02 history references, G26-01's strict companion check and
G26-02's receipt-link check. Before anything is checked, the arguments are parsed strictly; the command stops with
exit 3 and a usage error (on stderr, no traceback, nothing checked) for:
  an unknown or abbreviated option (--receipt, --rec, -r, --demo, --help=x, ...), a positional argument,
  a repeated option (in any mix of the two forms), an empty value (--receipts= or --receipts ''),
  a missing value (--receipts at the end, or followed by another option),
  a value that is not a directory holding the check's files (companion.csv and summary.json; replay.json and
  locations.tsv).
A value written after a space may not start with '-'; write --receipts=-dir or ./-dir for such a path.
The first output lines name the directory each check reads, as an absolute path, or the reviewed originals.
Exit 0: every check passed; 1: a check found errors; 2: no errors, but Git history or a pinned file is unavailable,
so a check did not run; 3: usage error, nothing checked. --help prints this text and exits 0.
The command writes no files of its own. (G26-08's default receipt check links the two reviewed files into a
temporary directory, removed afterwards.) The controls are in experiments/claude_h26_01_controls.py.
Written by Opus (Claude Opus 5.5) for todo.md task H26-01.
"""
from hashlib import sha256
from pathlib import Path
import sys

G26_08 = ('experiments/claude_g26_08_verify.py', '2114312c39f544651da39087d074c1171a7635ed2e8f337cabc769fb63ce035c')
OPTIONS = {'--companion': ('companion.csv', 'summary.json'), '--receipts': ('replay.json', 'locations.tsv')}
DEFAULTS = {'--companion': 'experiments/results/f25-08-companion (reviewed original)',
            '--receipts': 'experiments/results/cnf-opus-dec26-midnight-review/replay.json + '
                          'experiments/results/f25-05-recovery-locations/locations.tsv (reviewed originals)'}


class Usage(Exception):
    pass


def parse(argv):
    """Returns {option: absolute directory} for the options given; raises Usage."""
    given, i = {}, 0
    while i < len(argv):
        a = argv[i]
        name, eq, value = a.partition('=')
        if name not in OPTIONS:
            if a.startswith('-'):
                raise Usage(f'unknown option {a!r} (options: --companion DIR, --receipts DIR; no abbreviations)')
            raise Usage(f'unexpected argument {a!r} (give a directory as --companion DIR or --receipts DIR)')
        if name in given:
            raise Usage(f'{name} given more than once')
        if not eq:
            if i + 1 >= len(argv) or argv[i + 1].startswith('-'):
                raise Usage(f'{name} needs a directory')
            value = argv[i + 1]
            i += 1
        if value == '':
            raise Usage(f'{name} has an empty directory')
        d = Path(value)
        if not d.is_dir():
            raise Usage(f'{name} {value!r} is not a directory')
        missing = [f for f in OPTIONS[name] if not (d / f).is_file()]
        if missing:
            raise Usage(f'{name} {value!r} lacks {", ".join(missing)}')
        given[name] = d.resolve()
        i += 1
    return given


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ['--help']:
        print(__doc__.strip())
        return 0
    try:
        given = parse(argv)
    except Usage as e:
        print(f'usage error: {e}', file=sys.stderr)
        print('usage: python3 -B -m experiments.claude_h26_01_reader [--companion DIR] [--receipts DIR]',
              file=sys.stderr)
        return 3
    b = Path(G26_08[0]).read_bytes() if Path(G26_08[0]).is_file() else b''
    if sha256(b).hexdigest() != G26_08[1]:
        print(f'pins: {G26_08[0]} is missing or differs from its reviewed sha256 {G26_08[1][:16]}')
        print('unavailable: use a tracked checkout at or after the reviewed revision')
        return 2
    from experiments import claude_g26_08_verify as g8
    for name in OPTIONS:
        print(f'{name[2:]} directory: {given[name]} (supplied)' if name in given else
              f'{name[2:]} directory: {DEFAULTS[name]}')
    code, lines = g8.verify(*(str(given[n]) if n in given else None for n in OPTIONS))
    print('\n'.join(lines))
    return code


if __name__ == '__main__':
    sys.exit(main())
