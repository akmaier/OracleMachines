"""K26-02: check the manifest's file list before any digest comparison.
The required names come from the reviewed scope, the I26-07 producer (experiments/claude_i26_07_corrected_tables.py,
reviewed at ef76f99c1, sha256 pinned). Its source is parsed, not imported or run: the 13 keys of PINS are the input
names, the five names in its `files` comprehension are the output names, and its `task=` argument is the task label.
Order of the check on a table directory (tables.json plus the listed outputs):
  1 manifest   tables.json is read strictly (J26-04 loader: repeated names and non-finite numbers rejected);
  2 file list  task label, then the exact key sets of 'inputs' and 'files', and the directory's own file set, are
               compared with the required names; missing and surplus names are reported separately. Only tables.json
               has been opened at this point. If a set differs, no listed file is read.
  3 sources    each of the 13 inputs under experiments/results must exist and have its reviewed digest; otherwise the
               source dependency is missing or changed (INCOMPLETE), which is not a fault of the tables;
  4 digests    the manifest's input digests are compared with the reviewed digests, and each output's bytes with its
               manifest digest (stale bytes or a stale digest are invalid tables).
Key order and row order do not matter; a reordered copy with correct digests passes.
Exit codes of the command: 0 OK, 1 INVALID tables, 2 INCOMPLETE (a source dependency is missing or changed), 3 usage.
Controls on temporary copies are in experiments/claude_k26_02_runs.py.
Command (read-only): python3 -B -m experiments.claude_k26_02_file_list [--tables DIR]
Written by Opus (Claude Opus 5.5) for todo.md task K26-02.
"""
import ast
from hashlib import sha256
from pathlib import Path
import sys

R = Path('experiments/results')
DEFAULT = R / 'i26-07-corrected-tables'
PRODUCER = 'experiments/claude_i26_07_corrected_tables.py'
MODULES = {PRODUCER: 'd37376486fe3f6538bdd342d705714c00220bc6ac86886a5308d9dd28fc84dc6',
           'experiments/claude_j26_04_summary.py': '570533117138bfaadb8dc021f500e4975c2d707d5c933a64cc68e3cf84370b19'}
MANIFEST = 'tables.json'


def scope(src):
    """(inputs {name: reviewed sha256}, output names, task) parsed from the producer's source text."""
    tree = ast.parse(src)
    pins = outputs = task = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and [getattr(t, 'id', None) for t in node.targets] == ['PINS']:
            pins = ast.literal_eval(node.value)
        if isinstance(node, ast.Assign) and [getattr(t, 'id', None) for t in node.targets] == ['files']:
            outputs = ast.literal_eval(node.value.generators[0].iter)
        if isinstance(node, ast.keyword) and node.arg == 'task':
            task = ast.literal_eval(node.value)
    assert pins and outputs and task, (bool(pins), outputs, task)
    return pins, tuple(outputs), task


def reference():
    for m, h in MODULES.items():
        got = sha256(Path(m).read_bytes()).hexdigest()
        if got != h:
            raise FileNotFoundError(f'{m}: sha256 {got[:16]}, pinned {h[:16]}')
    from experiments.claude_j26_04_summary import strict_loads, Strict
    pins, outputs, task = scope(Path(PRODUCER).read_text())
    return dict(inputs=pins, outputs=outputs, task=task, loads=strict_loads, Strict=Strict)


def diff(kind, have, want):
    out = [f'{kind}: missing {n!r}' for n in sorted(set(want) - set(have))]
    out += [f'{kind}: surplus {n!r}' for n in sorted(set(have) - set(want))]
    return out


def check(d, ref, root=R):
    """Return (verdict, findings, stage) with verdict in OK / INVALID / INCOMPLETE and stage the last stage run."""
    d = Path(d)
    m = d / MANIFEST
    if not m.is_file():
        return 'INVALID', [f'manifest: {MANIFEST} is absent'], 'manifest'
    try:
        t = ref['loads'](m.read_bytes().decode())
    except (ref['Strict'], ValueError) as e:
        return 'INVALID', [f'manifest: unreadable ({type(e).__name__}: {e})'], 'manifest'
    if not isinstance(t, dict):
        return 'INVALID', ['manifest: not a JSON object'], 'manifest'

    bad = []
    if t.get('task') != ref['task']:
        bad.append(f"task: {t.get('task', 'absent')!r}; reviewed scope {ref['task']!r}")
    for section, want in (('inputs', ref['inputs']), ('files', ref['outputs'])):
        have = t.get(section)
        if not isinstance(have, dict):
            bad.append(f'{section}: not an object ({type(have).__name__})')
            continue
        bad += diff(section, have, want)
        bad += [f'{section}: {n!r} digest is not 64 lowercase hex' for n, h in sorted(have.items())
                if n in want and not (isinstance(h, str) and len(h) == 64 and set(h) <= set('0123456789abcdef'))]
    bad += diff('directory', [p.name for p in d.iterdir()], [*ref['outputs'], MANIFEST])
    if bad:
        return 'INVALID', bad, 'file list'

    missing = []
    for n, h in sorted(ref['inputs'].items()):
        p = root / n
        if not p.is_file():
            missing.append(f'source: {n} is absent')
        elif sha256(p.read_bytes()).hexdigest() != h:
            missing.append(f'source: {n} differs from its reviewed digest {h[:16]}')
    if missing:
        return 'INCOMPLETE', missing, 'sources'

    stale = [f"inputs: {n!r} listed {t['inputs'][n][:16]}; reviewed {h[:16]}"
             for n, h in sorted(ref['inputs'].items()) if t['inputs'][n] != h]
    for n in ref['outputs']:
        got = sha256((d / n).read_bytes()).hexdigest()
        if got != t['files'][n]:
            stale.append(f"files: {n!r} listed {t['files'][n][:16]}; bytes {got[:16]}")
    return ('INVALID', stale, 'digests') if stale else ('OK', [], 'digests')


def main(argv):
    d = DEFAULT
    if argv:
        if len(argv) == 2 and argv[0] == '--tables' and argv[1]:
            d = Path(argv[1])
        elif len(argv) == 1 and argv[0].startswith('--tables=') and argv[0][9:]:
            d = Path(argv[0][9:])
        else:
            print(f'usage error: {" ".join(argv)!r}; expected [--tables DIR]')
            return 3
    if not d.is_dir():
        print(f'usage error: {d} is not a directory')
        return 3
    try:
        ref = reference()
    except (OSError, AssertionError, ImportError) as e:
        print(f'INCOMPLETE: reference unavailable ({type(e).__name__}: {e})')
        return 2
    verdict, findings, stage = check(d, ref)
    print(f'tables: {d}')
    print(f"required: task {ref['task']}, {len(ref['inputs'])} inputs, {len(ref['outputs'])} outputs + {MANIFEST}")
    for f in findings:
        print(f'  {f}')
    print(f'{verdict} (stage: {stage})')
    return {'OK': 0, 'INVALID': 1, 'INCOMPLETE': 2}[verdict]


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
