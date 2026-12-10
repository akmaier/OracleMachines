"""W114: the modulo totalizer (W111) through the routes (held-out test).

W111's instances were seen by no route. Sources: W111's 15 originals
(k = 2, p = 2; k = 3, p = 2, 3; n = 8 .. 128), one clause shuffle and one
signed renaming each (V88.rename, seeded).
In-process (W79's harness): W34's frozen route (manifest hashes checked)
and V89's CDCL, 10 CPU s each, interleaved per input.
Cold (W6 / W31 protocol: fresh process, RLIMIT_CPU = 10 s, standalone
verifier on the original bytes), originals and renamings: W31's order
(w8b -> v85 -> cdcl), then W98's worker with the unoriented CNF first
(W103) and then with pigeon-first orientation (W99), first certified wins.
W111's explicit certificate is written for each original's bytes and
verified as the comparator.

Run from the repository root (scratchpad venv's Python: V62 imports networkx):
  python3 -m experiments.claude_w114_mto_routes inproc
  python3 -m experiments.claude_w114_mto_routes cold WORKDIR [JOBS]
Written by Opus (Claude Opus 5.5) for todo.md task W114.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w6_cold_union as W6
import experiments.claude_w31_v85_cold_union as W31
import experiments.claude_w34_freeze as W34
import experiments.claude_w79_full_route_families as W79
import experiments.claude_w111_modulo_totalizer as W111

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w114-mto-routes')
CONFIGS = [(2, 2), (3, 2), (3, 3)]
NS = (8, 16, 32, 64, 128)


def originals():
    for k, p in CONFIGS:
        for n in NS:
            raw, pigeons, holes = W111.instance(k, n, p)
            yield k, p, n, raw, pigeons, holes


def inproc():
    man = json.loads(W34.MANIFEST.read_text())
    for f, h in man['route_files'].items():
        assert U.file_hash(f) == h, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'inproc.jsonl', 'w') as log:
        for k, p, n, raw, _, _ in originals():
            for pres, cnf in W79.presentations(f'w114:{k}:{p}:{n}', raw, 1):
                row = dict(k=k, p=p, n=n, presentation=pres, clauses=len(cnf))
                t = W79.trial(cnf, W34.route)
                row.update(w34=t['answer'] is not None, w34_cpu=round(t['cpu_seconds'], 3), w34_status=t['status'],
                           w34_step=next((x[9:] for x in t['work'] if x.startswith('step_w34_')), None),
                           w34_wrong=t['answer'] is True)
                t = W79.trial(cnf, V89.route)
                row.update(cdcl=t['answer'] is not None, cdcl_cpu=round(t['cpu_seconds'], 3), cdcl_wrong=t['answer'] is True)
                rows.append(row)
                log.write(json.dumps(row) + '\n')
                log.flush()
                print(json.dumps(row), flush=True)
    s = {pres: dict(n=sum(r['presentation'].startswith(pres) for r in rows),
                    w34=sum(r['w34'] for r in rows if r['presentation'].startswith(pres)),
                    cdcl=sum(r['cdcl'] for r in rows if r['presentation'].startswith(pres)),
                    steps=dict(Counter(r['w34_step'] for r in rows if r['w34'] and r['presentation'].startswith(pres))))
         for pres in ('original', 'shuffled', 'renamed')}
    s['wrong'] = sum(r['w34_wrong'] + r['cdcl_wrong'] for r in rows)
    s['races'] = sum(r['w34_status'] == 'race' for r in rows)
    (OUT / 'inproc.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


def prepare(wd):
    wd = Path(wd)
    for sub in ('src', 'explicit', 'certs_w98'):
        (wd / sub).mkdir(parents=True, exist_ok=True)
    sources, i = [], 0
    for k, p, n, raw, pigeons, holes in originals():
        raw = [tuple(c) for c in raw]
        for pres, cnf in (('original', raw), ('renamed', V88.rename(raw, f'w114:{k}:{p}:{n}:0'))):
            sid = f'{i:05d}'
            text = W6.dimacs([list(c) for c in cnf])
            (wd / 'src' / f'{sid}.cnf').write_text(text)
            h = hashlib.sha256(text.encode()).hexdigest()
            sources.append(dict(id=sid, sha256=h, truth=False, family=f'mto_k{k}_p{p}', k=k, p=p, n=n, presentation=pres,
                                aliases=[dict(run='w114', group=f'mto_k{k}_p{p}', panel=pres, name=f'mto_{k}_{p}_{n}', truth=False)]))
            if pres == 'original':
                vs0, local0, regs0 = holes[0]
                hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=W111.proof(vs0, local0, regs0, k, p))]
                hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
                (wd / 'explicit' / f'{sid}.cnf').write_text(text)
                (wd / 'explicit' / f'{sid}.cert.json').write_text(json.dumps(dict(
                    format='oracle-cert-1', cnf_sha256=h, kind='capacity_hall', pigeons=pigeons, holes=hs)))
            i += 1
    (wd / 'sources.json').write_text(json.dumps(sources))


def unflip_attempt(wd, src, flag):
    t0 = time.time()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w98_unflip', 'one',
                         str(Path(wd) / 'src' / f'{src["id"]}.cnf'), str(Path(wd) / 'certs_w98'), f'{src["id"]}{flag}', flag],
                        capture_output=True, text=True)
    lines = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    stages = [l['stage'] for l in lines if 'stage' in l]
    res = next((l for l in lines if 'result' in l), None)
    row = dict(route=f'unflip{flag}', wall=round(time.time() - t0, 2), returncode=pr.returncode)
    if res is None:
        row.update(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', stage=stages[-1] if stages else 'start')
    else:
        row.update(result=res['result'], step=res.get('orientation'), cpu=res.get('cpu'))
    return row


def cold(wd, jobs):
    wd = Path(wd)
    if not (wd / 'sources.json').exists():
        prepare(wd)
    OUT.mkdir(parents=True, exist_ok=True)
    sources = json.loads((wd / 'sources.json').read_text())

    def one(src):
        atts = []
        for route in W31.ORDER:
            atts.append(W31.attempt(wd, src, route))
            if atts[-1]['result'] in ('certified', 'wrong'):
                break
        if not any(a['result'] == 'certified' for a in atts):
            for flag in ('--plain-first', '--pigeon-first'):
                atts.append(unflip_attempt(wd, src, flag))
                if atts[-1]['result'] == 'certified':
                    break
        row = dict(id=src['id'], family=src['family'], n=src['n'], presentation=src['presentation'],
                   status=next((a['result'] for a in atts if a['result'] in ('certified', 'wrong')), 'open'),
                   certified_by=next((a['route'] for a in atts if a['result'] == 'certified'), None), attempts=atts)
        e = wd / 'explicit' / f'{src["id"]}.cert.json'
        if e.exists():
            t0 = time.process_time()
            ok, why = VC.verify(e)
            row.update(explicit_verified=ok, explicit_reason=why, explicit_cpu=round(time.process_time() - t0, 2))
        print(json.dumps({k: v for k, v in row.items() if k != 'attempts'}), flush=True)
        return row
    with ThreadPoolExecutor(jobs) as ex:
        rows = list(ex.map(one, sources))
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        for pres in ('original', 'renamed'):
            g = [r for r in rows if r['family'] == fam and r['presentation'] == pres]
            s[f'{fam}|{pres}'] = dict(n=len(g), certified=sum(r['status'] == 'certified' for r in g),
                                      by=dict(Counter(r['certified_by'] for r in g if r['certified_by'])),
                                      explicit=sum(bool(r.get('explicit_verified')) for r in g) if pres == 'original' else None)
    s['total'] = dict(n=len(rows), certified=sum(r['status'] == 'certified' for r in rows),
                      wrong=sum(r['status'] == 'wrong' for r in rows),
                      explicit_verified=sum(bool(r.get('explicit_verified')) for r in rows))
    (OUT / 'cold.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'inproc':
        inproc()
    else:
        cold(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2)
