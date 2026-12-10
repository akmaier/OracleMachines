"""X26: held-out encodings for X3's SAT matching witnesses.

X3: all 21 structural-only SAT witnesses came from the matching model on
renamed encoded weak-PHP siblings (Sinz, totalizer, bubble, commander,
adder). Here: tight SAT siblings PHP(kn, n) (exactly the available capacity)
under encodings X3 never saw:
  at-most-one (k = 1)   binary, product, bimander (W66); bimander3,
                        bimander4, product2, binary_xor (W68); n = 16, 32, 64
  at-most-k (k = 2, 3)  W72's sorting and selection networks (n = 8, 16, 32)
                        and W111's modulo totalizer, p = 2 (n = 16, 32, 64)
Presentations: original and one signed renaming (V88.rename, fresh seed
'x26'). (The task names bimander / product / binary / ladder at k = 2, 3;
those exist here only as at-most-one encodings, so k = 2, 3 is covered by
the networks and the modulo totalizer instead.)
Arms: X3's four cold arms (lift, match, cdcl, dispatch), each ONE process
under RLIMIT_CPU = 10 s with the model check on the original bytes.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x26_heldout_sat_encodings prepare WORKDIR
  python3 -m experiments.claude_x26_heldout_sat_encodings run WORKDIR [JOBS]
Written by Opus (Claude Opus 5.5) for todo.md task X26.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import experiments.claude_x3_sat_structure as X3

OUT = Path('experiments/results/x26-heldout-sat-encodings')


def sibling(k, n, enc_fn):
    import experiments.claude_v62_encoded_capacity as V62
    m = k * n
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    for j in range(n):
        raw += [tuple(c) for c in enc_fn([x(i, j) for i in range(m)], fresh)]
    return raw


def families():
    import experiments.claude_w66_up_amo_php as W66
    import experiments.claude_w68_up_amo_heldout as W68
    import experiments.claude_w72_network_amk as W72
    import experiments.claude_w111_modulo_totalizer as W111
    for enc in ('binary', 'product', 'bimander'):
        for n in (16, 32, 64):
            yield f'amo_{enc}', 1, n, W66.ENCODERS[enc]
    for enc in ('bimander3', 'bimander4', 'product2', 'binary_xor'):
        for n in (16, 32, 64):
            yield f'amo_{enc}', 1, n, W68.ENCODERS[enc]
    for enc in ('sorting', 'selection'):
        for k in (2, 3):
            for n in (8, 16, 32):
                yield f'net_{enc}', k, n, (lambda vs, fresh, k=k, enc=enc: W72.ENC[enc](vs, k, fresh))
    for k in (2, 3):
        for n in (16, 32, 64):
            yield 'mto_p2', k, n, (lambda vs, fresh, k=k: W111.mto(vs, k, 2, fresh)[0])


def prepare(wd):
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_w6_cold_union as W6
    wd = Path(wd)
    (wd / 'src').mkdir(parents=True, exist_ok=True)
    srcs = []
    for fam, k, n, fn in families():
        raw = sibling(k, n, fn)
        for pres, cnf in (('original', raw), ('renamed', V88.rename(raw, f'x26:{fam}:{k}:{n}'))):
            sid = f'{len(srcs):05d}'
            text = W6.dimacs([list(c) for c in cnf]).encode()
            (wd / 'src' / f'{sid}.cnf').write_bytes(text)
            srcs.append(dict(id=sid, group=fam, name=f'{fam}_{k}_{n}_{pres}', k=k, n=n, presentation=pres,
                             clauses=len(cnf), sha256=hashlib.sha256(text).hexdigest()))
    (wd / 'sources.json').write_text(json.dumps(srcs))
    print(len(srcs), dict(Counter(s['group'] for s in srcs)))


def run(wd, jobs):
    import experiments.claude_u1_union as U
    import experiments.claude_w34_freeze as W34
    man = json.loads(W34.MANIFEST.read_text())
    for f, h in man['route_files'].items():
        assert U.file_hash(f) == h, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(wd) / 'sources.json').read_text())
    meta = {s['id']: s for s in srcs}
    with ThreadPoolExecutor(jobs) as ex:
        rows = list(ex.map(lambda t: X3.attempt(wd, *t), [(s, a) for s in srcs for a in X3.ARMS]))
    for r in rows:
        r.update(presentation=meta[r['id']]['presentation'], k=meta[r['id']]['k'], n=meta[r['id']]['n'])
    by = {}
    for r in rows:
        by.setdefault(r['id'], {})[r['arm']] = r
    ok = lambda i, a: by[i][a].get('result') == 'certified'
    s = {}
    for g in list(dict.fromkeys(m['group'] for m in srcs)) + ['all']:
        for pres in ('original', 'renamed'):
            ids = [i for i in by if (g == 'all' or meta[i]['group'] == g) and meta[i]['presentation'] == pres]
            s[f'{g}|{pres}'] = dict(n=len(ids), **{a: sum(ok(i, a) for i in ids) for a in X3.ARMS},
                                    structural_only=sum((ok(i, 'lift') or ok(i, 'match')) and not ok(i, 'cdcl') and not ok(i, 'dispatch') for i in ids),
                                    dispatch_loses_to_cdcl=sum(ok(i, 'cdcl') and not ok(i, 'dispatch') for i in ids),
                                    union=sum(any(ok(i, a) for a in X3.ARMS) for i in ids))
    s['invalid_models'] = [dict(id=r['id'], arm=r['arm'], first_falsified=r.get('first_falsified')) for r in rows if r.get('result') == 'invalid']
    s['wrong'] = sum(r.get('result') == 'wrong' for r in rows)
    s['errors'] = sum(r.get('result') == 'error' for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'prepare':
        prepare(sys.argv[2])
    else:
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3)
