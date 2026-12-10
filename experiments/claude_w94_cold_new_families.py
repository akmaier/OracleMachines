"""W94: cold certified union on the new families (W66-W92).

W31's cold protocol, unchanged (its worker and attempt function are
reused; W31's own result files are not touched): every attempt is a fresh
process under RLIMIT_CPU = 10 s that imports, routes, re-derives the
certificate (or model) and checks it with the standalone verifier on the
original DIMACS bytes; routes in the order w8b -> v85 -> cdcl, stopping at
the first certified attempt.
Sources: weak PHP from W66 (binary / product / bimander / Sinz), W68
(order / totalizer / commander / bubble / bimander3 / bimander4 / product2
/ adder / binary_xor), W76 (mixed), V72's adder at k = 1, 2, 3 (W87 / W89);
n = 8, 16, 32, 64; original and one signed renaming (V88). All UNSAT.
For each original, the explicit certificate of W66 / W82 / W87 / W89
(whichever applies) is also written for the same bytes and checked.

Run from the repository root: python3 -m experiments.claude_w94_cold_new_families WORKDIR [JOBS]
Written by Opus (Claude Opus 5.5) for todo.md task W94.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_w6_cold_union as W6
import experiments.claude_w31_v85_cold_union as W31

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w94-cold-new-families')
NS = (8, 16, 32, 64)


def families():
    import experiments.claude_w66_up_amo_php as W66
    import experiments.claude_w68_up_amo_heldout as W68
    import experiments.claude_w76_mixed_holes as W76
    import experiments.claude_w82_xor_layer_proof as W82
    import experiments.claude_w87_adder_explicit as W87
    import experiments.claude_w89_adder_tree_counter as W89
    for enc in W66.ENCODERS:
        for n in NS:
            yield f'w66_{enc}', n, (lambda n=n, enc=enc: W66.certificate(n, enc)[:2])
    for enc in W68.ENCODERS:
        for n in NS:
            if enc == 'binary_xor':
                yield 'w68_binary_xor', n, (lambda n=n: W82.certificate(n))
            elif enc == 'adder':
                yield 'w68_adder', n, (lambda n=n: W87.certificate(n))
            else:
                yield f'w68_{enc}', n, (lambda n=n, enc=enc: W68.certificate(n, enc)[:2])
    for n in NS:
        yield 'w76_mixed', n, (lambda n=n: W76.certificate(n))
    for k in (2, 3):
        for n in NS:
            yield f'adder_k{k}', n, (lambda n=n, k=k: W89.certificate(n, k))


def prepare(wd):
    wd = Path(wd)
    (wd / 'src').mkdir(parents=True, exist_ok=True)
    (wd / 'explicit').mkdir(exist_ok=True)
    sources, i = [], 0
    for fam, n, make in families():
        raw, cert = make()
        for pres, cnf in (('original', [tuple(c) for c in raw]), ('renamed', V88.rename([tuple(c) for c in raw], f'w94:{fam}:{n}'))):
            sid = f'{i:05d}'
            text = W6.dimacs([list(c) for c in cnf])
            (wd / 'src' / f'{sid}.cnf').write_text(text)
            h = hashlib.sha256(text.encode()).hexdigest()
            row = dict(id=sid, sha256=h, truth=False, family=fam, n=n, presentation=pres,
                       aliases=[dict(run='w94', group=fam, panel=pres, name=f'{fam}_{n}', truth=False)])
            if pres == 'original':
                (wd / 'explicit' / f'{sid}.cnf').write_text(text)
                (wd / 'explicit' / f'{sid}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, **cert)))
            sources.append(row)
            i += 1
    (wd / 'sources.json').write_text(json.dumps(sources))
    print(f'{len(sources)} sources', flush=True)


def run(wd, jobs):
    wd = Path(wd)
    OUT.mkdir(parents=True, exist_ok=True)
    sources = json.loads((wd / 'sources.json').read_text())
    log = OUT / 'run.jsonl'
    done = {json.loads(l)['id'] for l in log.open()} if log.exists() else set()

    def one(src):
        atts = []
        for route in W31.ORDER:
            a = W31.attempt(wd, src, route)
            atts.append(a)
            if a['result'] in ('certified', 'wrong'):
                break
        row = dict(id=src['id'], family=src['family'], n=src['n'], presentation=src['presentation'], attempts=atts,
                   status=next((a['result'] for a in atts if a['result'] in ('certified', 'wrong')), 'open'),
                   certified_by=next((a['route'] for a in atts if a['result'] == 'certified'), None),
                   step=next((a.get('step') for a in atts if a['result'] == 'certified'), None))
        p = wd / 'explicit' / f'{src["id"]}.cert.json'
        if p.exists():
            ok, why = VC.verify(p)
            row.update(explicit_verified=ok, explicit_reason=why)
        return row
    with ThreadPoolExecutor(jobs) as ex, log.open('a') as f:
        for row in ex.map(one, [s for s in sources if s['id'] not in done]):
            f.write(json.dumps(row) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        for pres in ('original', 'renamed'):
            g = [r for r in rows if r['family'] == fam and r['presentation'] == pres]
            s[f'{fam}|{pres}'] = dict(n=len(g), certified=sum(r['status'] == 'certified' for r in g),
                                      by=dict(Counter(f"{r['certified_by']}:{r['step']}" for r in g if r['certified_by'])),
                                      explicit_verified=sum(bool(r.get('explicit_verified')) for r in g) if pres == 'original' else None)
    s['total'] = dict(n=len(rows), certified=sum(r['status'] == 'certified' for r in rows),
                      wrong=sum(r['status'] == 'wrong' for r in rows),
                      originals_open_but_explicit=sum(r['presentation'] == 'original' and r['status'] != 'certified'
                                                      and bool(r.get('explicit_verified')) for r in rows),
                      explicit_verified=sum(bool(r.get('explicit_verified')) for r in rows),
                      explicit_total=sum('explicit_verified' in r for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    wd = sys.argv[1]
    if not (Path(wd) / 'sources.json').exists():
        prepare(wd)
    run(wd, int(sys.argv[2]) if len(sys.argv) > 2 else 4)
