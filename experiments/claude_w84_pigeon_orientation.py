"""W84: pigeon-first orientation.

W83: W52's combined rule flips variables on mixed-encoding weak PHP so that
no pigeon clause stays all-positive; V74 then finds no holes. Alternative:
take the clauses of maximum length (at least 3) and greedily keep a
variable-disjoint family F (candidate pigeons; a first try with all
clauses of length >= 3 also flipped the encodings' own clauses and broke
the hole structure); flip the
variables that occur negatively in F, so every clause of F becomes
all-positive, and choose the other variables' signs so that no clause
outside F becomes all-positive (V74 would read it as a pigeon): a small
SAT problem, one sign variable per auxiliary, solved by V89's CDCL --
signs that greedy and local-search rules did not find on the n >= 32
renamings (development notes in the W84 doc); then run W34's capacity step (V81 with W26's guard) on the
flipped copy. If |F| < 3 or no such signs exist, use W34's oriented_capacity (W52).
A signed renaming preserves (un)satisfiability, and the capacity step's
certificate is checked on the flipped copy, so answers are sound.
Arms, interleaved in one process, 10 CPU s each, trial():
  w52     W34.oriented_capacity (frozen)
  pigeon  this step
Inputs: W79's mixed-encoding PHP (n = 8 .. 128; original, shuffle, 4
signed renamings) and W10's 216 orientation-panel inputs (regression).

Run from the repository root: python3 -m experiments.claude_w84_pigeon_orientation
Written by Opus (Claude Opus 5.5) for todo.md task W84.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w34_freeze as W34

OUT = Path('experiments/results/w84-pigeon-orientation')


def pigeon_family(cnf):
    longest = max(len(c) for c in cnf)
    used, fam = set(), []
    for c in (c for c in cnf if len(c) == longest and len(c) >= 3 and len({abs(l) for l in c}) == len(c)):
        vs = {abs(l) for l in c}
        if vs & used:
            continue
        fam.append(c)
        used |= vs
    return fam


def aux_signs(cnf, fam, work):
    """Signs for the other variables such that no clause outside F (length >= 2) is all-positive: a small SAT
    problem over one 'keep' variable per auxiliary, solved by V89's CDCL. None if impossible."""
    pv = {abs(l) for c in fam for l in c}
    sign = {abs(l): (1 if l > 0 else -1) for c in fam for l in c}
    famset = {tuple(c) for c in fam}
    cls = []
    for c in cnf:
        if len(c) < 2 or tuple(c) in famset:
            continue
        if any(abs(l) in pv and l * sign[abs(l)] < 0 for l in c):
            continue
        aux = [l for l in c if abs(l) not in pv]
        if not aux:
            return None
        cls.append(tuple(abs(l) if l < 0 else -abs(l) for l in aux))
    if not cls:
        return set()
    st, model = V89.cdcl(cls, work)
    if st != 'SAT':
        return None
    return {abs(l) for c in cls for l in c if model.get(abs(l)) is False}


def pigeon_oriented(raw, work):
    cnf = [tuple(c) for c in raw]
    fam = pigeon_family(cnf)
    aux = aux_signs(cnf, fam, work) if len(fam) >= 3 else None
    if aux is None:
        work['w84_fallback'] += 1
        return W34.oriented_capacity(cnf, work)
    flip = {abs(l) for c in fam for l in c if l < 0} | aux
    work['w84_family'] = len(fam)
    work['w84_flipped'] = len(flip)
    ren = [tuple(-l if abs(l) in flip else l for l in c) for c in cnf] if flip else cnf
    a, m = W34.capacity(ren, work)
    return (False, None) if a is False else (None, None)


def trial(cnf, truth, route):
    try:
        return V89.safe_trial(cnf, truth, route)
    except V93.Slice:
        return dict(answer=None, cpu_seconds=10.0, status='race', work=Counter())


def items():
    import experiments.claude_w10_orientation_heldout as W10
    import experiments.claude_w76_mixed_holes as W76
    import experiments.claude_w79_full_route_families as W79
    for n in (8, 16, 32, 64, 128):
        for p, cnf in W79.presentations(f'w79:{n}', W76.instance(n)[0], 4):
            yield 'mixed', f'mixed_{n}', p, False, cnf
    for e, k, n, sat, p, cnf in W10.items():
        yield 'w10', f'{e}_{k}_{n}', p, sat, [tuple(c) for c in cnf]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for panel, name, p, truth, cnf in items():
            row = dict(panel=panel, name=name, presentation=p, truth=truth)
            for tag, r in (('w52', W34.oriented_capacity), ('pigeon', pigeon_oriented)):
                t = trial(cnf, truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_wrong'] = t['answer'] is not None and t['answer'] != truth
                row[f'{tag}_holes'] = t['work'].get('v74_holes')
                if tag == 'pigeon':
                    row['family'] = t['work'].get('w84_family')
                    row['fallback'] = bool(t['work'].get('w84_fallback'))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for panel in ('mixed', 'w10'):
        for kind in ('original', 'shuffled', 'renamed', ''):
            g = [r for r in rows if r['panel'] == panel and (r['presentation'].startswith(kind) if kind else True)]
            if g and (kind or panel == 'w10'):
                s[f'{panel}|{kind or "all"}'] = dict(n=len(g), w52=sum(r['w52'] for r in g), pigeon=sum(r['pigeon'] for r in g),
                                                     gained=sum(r['pigeon'] and not r['w52'] for r in g),
                                                     lost=sum(r['w52'] and not r['pigeon'] for r in g),
                                                     cpu=dict(w52=round(sum(r['w52_cpu'] for r in g), 1),
                                                              pigeon=round(sum(r['pigeon_cpu'] for r in g), 1)))
    s['wrong'] = sum(r['w52_wrong'] + r['pigeon_wrong'] for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
