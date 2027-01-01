"""N01-02: what can a dense width interval actually force? (January 1 afternoon review.)

Singleton leaves and binary joins. Exteriors attached through x = 1 (positive boundary unit), with one clause at each
consecutive width in an interval [2, 2 + k - 1] and positive fresh units:
  * nested: (x v z_1), (x v z_1 v z_2), ..., each clause extending the previous one;
  * disjoint: the same widths on disjoint fresh supports.
Cores (completed models, all including the unit (x)): the unit (x) alone; (a v b) with units a, b; and the T31-05
pair (x v a v b), (-x v a v b) with one or two true private literals (T1, T2).

  * exact minima (N29-09 local, N29-10 strict) for every core under no exterior and each exterior with k = 1, 2, 3
    (disjoint only while the record set stays within 11 records);
  * whether nested and disjoint exteriors with the same width set give the same minimum, core by core;
  * whether an exterior separates T1 from T2 (the T31-05 distinction) and at which interval length.

Writes experiments/results/n01-02-dense/dense.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n01-02-dense'
CORES = {
    'x': [(1,)],
    'ab': [(1,), (2, 3), (2,), (3,)],
    'T1': [(1, 2, -3), (-1, 2, -3), (1,), (2,), (3,)],
    'T2': [(1, 2, 3), (-1, 2, 3), (1,), (2,), (3,)],
}


def nested(k):
    z = list(range(10, 10 + k))
    return [tuple([1] + z[:w]) for w in range(1, k + 1)] + [(v,) for v in z]


def disjoint(k):
    out, v = [], 10
    for w in range(1, k + 1):
        zs = list(range(v, v + w))
        v += w
        out.append(tuple([1] + zs))
        out += [(u,) for u in zs]
    return out


def main():
    data, ok = {}, True
    for name, core in CORES.items():
        row = {}
        for ext_name, ext in [('none', [])] + [(f'nested_k{k}', nested(k)) for k in (1, 2, 3)] + \
                             [(f'disjoint_k{k}', disjoint(k)) for k in (1, 2, 3)]:
            R = sorted(set(core + ext))
            if len(R) > 11:
                continue
            row[ext_name] = dict(records=len(R), local=1 if one_table(R) else 2, strict=1 if one_table_strict(R) else 2)
            print(name, ext_name, row[ext_name], flush=True)
        data[name] = row
    comp = {}
    for name, row in data.items():
        for k in (1, 2, 3):
            a, b = row.get(f'nested_k{k}'), row.get(f'disjoint_k{k}')
            if a and b:
                comp[f'{name}_k{k}'] = dict(nested=[a['local'], a['strict']], disjoint=[b['local'], b['strict']],
                                            equal=(a['local'], a['strict']) == (b['local'], b['strict']))
    sep = {}
    for ext in data['T1']:
        if ext in data['T2']:
            sep[ext] = dict(T1=[data['T1'][ext]['local'], data['T1'][ext]['strict']],
                            T2=[data['T2'][ext]['local'], data['T2'][ext]['strict']])
    out = dict(minima=data, nested_vs_disjoint=comp, T1_vs_T2=sep)
    print(json.dumps(dict(nested_vs_disjoint=comp, T1_vs_T2=sep), sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'dense.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
