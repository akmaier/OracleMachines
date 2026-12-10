"""W79 / W81: new proof families through W34's frozen route.

W79: W76's mixed-encoding weak PHP, n = 8 .. 128; original, clause
     shuffle and signed renamings (V88.rename, 4 seeds).
W81: W66 (binary / product / bimander / Sinz at-most-one), W68 (order /
     totalizer / commander / bubble / bimander3 / bimander4 / product2,
     adder / binary_xor boundary), W69 (subset / Sinz / totalizer / bubble /
     commander / order / adder at k = 2, 3) and W72 (sorting / selection
     networks at k = 2, 3) families, n = 8 .. 64 (k = 3: n <= 32);
     original, clause shuffle and one signed renaming.
Arms: W34's frozen route (manifest hashes checked) and CDCL (V89), 10 CPU
s each, trial(); timer races (W34 resume) are counted as declines.
Reported: decided per family and presentation, the deciding W34 step, CPU.

Run from the repository root:
  python3 -m experiments.claude_w79_full_route_families w79
  python3 -m experiments.claude_w79_full_route_families w81
Written by Opus (Claude Opus 5.5) for todo.md tasks W79 and W81.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import zlib

import experiments.claude_u1_union as U
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w34_freeze as W34


def trial(cnf, route):
    try:
        return V89.safe_trial(cnf, False, route)
    except V93.Slice:
        return dict(answer=None, status='race', cpu_seconds=10.0, work=Counter())


def presentations(tag, raw, renamings):
    raw = [tuple(c) for c in raw]
    sh = list(raw)
    random.Random(zlib.crc32(tag.encode())).shuffle(sh)
    out = [('original', raw), ('shuffled', sh)]
    out += [(f'renamed{s}', V88.rename(raw, f'{tag}:{s}')) for s in range(renamings)]
    return out


def w79_items():
    import experiments.claude_w76_mixed_holes as W76
    for n in (8, 16, 32, 64, 128):
        raw = W76.instance(n)[0]
        for p, cnf in presentations(f'w79:{n}', raw, 4):
            yield 'mixed', 1, n, p, cnf


def w81_items():
    import experiments.claude_w66_up_amo_php as W66
    import experiments.claude_w68_up_amo_heldout as W68
    import experiments.claude_w69_up_k_exclusive as W69
    import experiments.claude_w72_network_amk as W72
    for enc in W66.ENCODERS:
        for n in (8, 16, 32, 64):
            for p, cnf in presentations(f'w66:{enc}:{n}', W66.php(n, enc)[0], 1):
                yield f'w66_{enc}', 1, n, p, cnf
    for enc in W68.ENCODERS:
        for n in (8, 16, 32, 64):
            for p, cnf in presentations(f'w68:{enc}:{n}', W68.certificate(n, enc)[0], 1):
                yield f'w68_{enc}', 1, n, p, cnf
    for enc in W69.ENC:
        for k in (2, 3):
            for n in ((8, 16, 32, 64) if k == 2 else (8, 16, 32)):
                for p, cnf in presentations(f'w69:{enc}:{k}:{n}', W69.php(k, n, enc)[0], 1):
                    yield f'w69_{enc}', k, n, p, cnf
    for enc in W72.ENC:
        for k in (2, 3):
            for n in (8, 16, 32):
                for p, cnf in presentations(f'w72:{enc}:{k}:{n}', W72.php(k, n, enc)[0], 1):
                    yield f'w72_{enc}', k, n, p, cnf


def main(which):
    man = json.loads(W34.MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    out = Path(f'experiments/results/{which}-full-route-families')
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(out / 'run.jsonl', 'w') as log:
        for fam, k, n, p, cnf in (w79_items() if which == 'w79' else w81_items()):
            row = dict(family=fam, k=k, n=n, presentation=p, clauses=len(cnf))
            t = trial(cnf, W34.route)
            row.update(w34=t['answer'] is not None, w34_cpu=round(t['cpu_seconds'], 3), w34_status=t['status'],
                       w34_step=next((x[9:] for x in t['work'] if x.startswith('step_w34_')), None),
                       w34_wrong=t['answer'] is True, oriented=t['work'].get('w34_oriented', 0))
            t = trial(cnf, V89.route)
            row.update(cdcl=t['answer'] is not None, cdcl_cpu=round(t['cpu_seconds'], 3), cdcl_wrong=t['answer'] is True)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        for kind in ('original', 'shuffled', 'renamed'):
            g = [r for r in rows if r['family'] == fam and r['presentation'].startswith(kind)]
            if g:
                s[f'{fam}|{kind}'] = dict(n=len(g), w34=sum(r['w34'] for r in g), cdcl=sum(r['cdcl'] for r in g),
                                          w34_cpu=round(sum(r['w34_cpu'] for r in g), 1),
                                          steps=dict(Counter(r['w34_step'] for r in g if r['w34'])))
    s['total'] = dict(n=len(rows), w34=sum(r['w34'] for r in rows), cdcl=sum(r['cdcl'] for r in rows),
                      wrong=sum(r['w34_wrong'] + r['cdcl_wrong'] for r in rows),
                      races=sum(r['w34_status'] == 'race' for r in rows))
    (out / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
