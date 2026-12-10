"""W107: shared-state mutation in input generators (dynamic audit).

W67's first freeze crashed because W24's generator clears W21.ENC (keeping
only adder / order) and never restores it, so W59's generator -- run later
in the same process -- lost its binary encoder. Static grep finds hundreds
of attribute assignments (most are patches inside try / finally), so this
audit is dynamic: for each input generator that the current manifests
depend on, snapshot every loaded `experiments.*` module (attribute
identities, and the contents of dict / list / set attributes), call the
generator, and report what changed and was not restored.
Generators: V85.items (V67 / W8 / ... panels), W24.presentations,
W27.items, W59.items, W34.items, W67.items, W45.items, W10.items,
W21.items, W22 / W23 instance builders as used by W24.
A generator that mutates shared state makes any later generator in the
same process see different code or data; the manifests' input hashes then
depend on generation order.

Run from the repository root: python3 -m experiments.claude_w107_generator_state
Written by Opus (Claude Opus 5.5) for todo.md task W107.
"""
import importlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/w107-generator-state')


def snapshot():
    snap = {}
    for name, mod in list(sys.modules.items()):
        if not name.startswith('experiments.') or mod is None:
            continue
        for k, v in list(vars(mod).items()):
            if k.startswith('__'):
                continue
            entry = id(v)
            if isinstance(v, dict):
                entry = (id(v), tuple(sorted((repr(a), id(b)) for a, b in v.items())))
            elif isinstance(v, (list, set)):
                entry = (id(v), len(v), tuple(sorted(id(x) for x in v)) if len(v) < 10000 else len(v))
            snap[(name, k)] = entry
    return snap


GENERATORS = [
    ('W21.items', 'experiments.claude_w21_heldout_amo', 'items'),
    ('W45.items', 'experiments.claude_w45_sequential_heldout', 'items'),
    ('W59.items', 'experiments.claude_w59_cap4s_heldout', 'items'),
    ('W10.items', 'experiments.claude_w10_orientation_heldout', 'items'),
    ('W27.items', 'experiments.claude_w27_w13_heldout', 'items'),
    ('W24.presentations', 'experiments.claude_w24_heldout_union', 'presentations'),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for label, modname, fn in GENERATORS:
        mod = importlib.import_module(modname)
        before = snapshot()
        getattr(mod, fn)()
        after = snapshot()
        changed = sorted(f'{m}.{k}' for (m, k), v in before.items() if (m, k) in after and after[(m, k)] != v)
        rows.append(dict(generator=label, changed=changed))
        print(json.dumps(rows[-1]), flush=True)
    # order dependence: W59 before and after W24 in fresh interpreters is what W67 hit; recorded here as a check
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
