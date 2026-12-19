"""D17-P**-A: panel inventories. For each panel the selected inputs are rebuilt from the frozen generator and the
original bytes hashed; missing inputs and hash collisions are listed.
Manifest panels (ak4-queens-colouring, ak12-graceful-cycles, am4-knights-tour, ao11-costas, ap4-nonogram,
as8-skyscrapers-large, ac17-lineages): the panel module's own generate() is run with OUT redirected to WORK/<panel>, and
the regenerated manifest is compared field by field with the committed one (every row's full sha256 and canonical
sha256), plus the written source files are re-hashed.
Panels without a manifest:
  aq8-magic-lux        AN11.magic(6), blinded 'aq8:blind:' + canonical hash
  at3-costas-prefix    AO11's canonical prefix members n = 13, 16
  at8-latin-incremental AR4's generator (seeds ar4:<n>:<k>, true clues) n = 4-12, blinded 'as2:<n>:<k>'
  ar6-v7k24            AQ6's 134 sources via AM9.load (names = first 16 hex of the blinded sha256, checked)
  as10-up-front-100k   the six sources over 100k clauses (AR6's five by name + AQ8's magic6)
  ac14-mixed-ablation  as D17-10 (452 presentations, AC4's parameters)
A frozen manifest (name, sha256, clauses) is written for each of these.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_pa_inventory WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks D17-P01..P09, P12, P14, P17, P18 (column A).
"""
from collections import Counter
import hashlib
import importlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/d17-pa-inventory')
MANIFEST = {'ak4-queens-colouring': 'claude_ak4_queens_colouring', 'ak12-graceful-cycles': 'claude_ak12_graceful_cycles',
            'am4-knights-tour': 'claude_am4_knights_tour', 'ao11-costas': 'claude_ao11_costas', 'ap4-nonogram': 'claude_ap4_nonogram',
            'as8-skyscrapers-large': 'claude_as8_skyscrapers_large', 'ac17-lineages': 'claude_ac17_lineages'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest_panel(panel, mod, work):
    import contextlib
    import io
    M = importlib.import_module(f'experiments.{mod}')
    d = Path(work) / panel
    d.mkdir(parents=True, exist_ok=True)
    M.OUT = d
    with contextlib.redirect_stdout(io.StringIO()):
        M.generate(d)
    old = json.loads(Path(f'experiments/results/{panel}/manifest.json').read_text())
    new = json.loads((d / 'manifest.json').read_text())
    on = {m['name']: m for m in old}
    nn = {m['name']: m for m in new}
    files = {p.stem: sha(p.read_bytes()) for p in (d / 'src').glob('*.cnf')}
    diff = [n for n in on if n in nn and on[n] != nn[n]]
    return dict(rows=len(old), regenerated=len(new), identical=old == new, missing=sorted(set(on) - set(nn)), extra=sorted(set(nn) - set(on)),
                field_differences=diff, file_hash_mismatch=sorted(n for n, m in on.items() if files.get(n) != m['sha256']),
                collisions=sorted(h for h, c in Counter(m['sha256'] for m in old).items() if c > 1))


def frozen(panel, items):
    """items: list of (name, raw bytes); returns the manifest summary and writes it."""
    man = [dict(name=n, sha256=sha(b), bytes=len(b)) for n, b in items]
    (OUT / f'{panel}.manifest.json').write_text(json.dumps(man, indent=1))
    return dict(rows=len(man), collisions=sorted(h for h, c in Counter(m['sha256'] for m in man).items() if c > 1),
                name_mismatch=[m['name'] for m in man if len(m['name']) == 16 and not m['sha256'].startswith(m['name'])])


def main(work):
    import experiments.claude_ac17_lineages as AC17
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for panel, mod in MANIFEST.items():
        res[panel] = manifest_panel(panel, mod, work)
        print(panel, json.dumps(res[panel])[:300], flush=True)
    import experiments.claude_an11_magic as AN11
    cnf = AN11.magic(6)
    ch = sha(AC17.dimacs(cnf))
    res['aq8-magic-lux'] = frozen('aq8-magic-lux', [('magic6', AC17.dimacs(AC17.blind(cnf, f'aq8:blind:{ch}')))])
    import experiments.claude_ao11_costas as AO11
    res['at3-costas-prefix'] = frozen('at3-costas-prefix', [(f"prefix_{m['n']}", AC17.dimacs(c)) for m, c in AO11.instances()
                                                           if m['kind'] == 'prefix' and m['n'] in (13, 16)])
    import experiments.claude_aq4_skyscrapers as AQ4
    import experiments.claude_ar4_futoshiki as AR4
    it = []
    for n in (4, 6, 8, 9, 10, 11, 12):
        for k in (0, 1):
            rng = random.Random(f'ar4:{n}:{k}')
            g = AQ4.latin(n, rng)
            it.append((f'futoshiki_{n}_{k}', AC17.dimacs(AC17.blind(AR4.encode(n, AR4.clues_of(n, g, rng)), f'as2:{n}:{k}'))))
    res['at8-latin-incremental'] = frozen('at8-latin-incremental', it)
    import experiments.claude_ar6_v7k24 as AR6
    d6 = Path(work) / 'ar6'
    srcs = AR6.sources(d6)
    res['ar6-v7k24'] = frozen('ar6-v7k24', [(s['name'], Path(s['path']).read_bytes()) for s in srcs])
    recorded = {json.loads(l)['name'] for l in open('experiments/results/ar6-v7k24/run.jsonl')}
    res['ar6-v7k24'].update(recorded_names=len(recorded), regenerated_names=len({s['name'] for s in srcs}),
                            names_not_regenerated=sorted(recorded - {s['name'] for s in srcs}))
    big = [(s['name'], Path(s['path']).read_bytes()) for s in srcs if len(Path(s['path']).read_bytes().splitlines()) > 100_001]
    res['as10-up-front-100k'] = frozen('as10-up-front-100k', big + [('magic6', AC17.dimacs(AC17.blind(cnf, f'aq8:blind:{ch}')))])
    d10 = json.loads(Path('experiments/results/d17-10-ac14-levels/summary.json').read_text())
    res['ac14-mixed-ablation'] = dict(rows=d10['levels']['presentation']['denominator'], distinct_bytes=d10['levels']['bytes']['denominator'],
                                      collisions=sorted(d10['byte_groups_with_several_rows']), note='hashes from D17-10 (experiments/claude_d17_10_ac14_levels.py)')
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1)[:4000])


if __name__ == '__main__':
    main(sys.argv[1])
