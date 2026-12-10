"""W110: negative control for W98's un-flip (signed renamings).

W98 rests on one premise: the verifier's capacity_hall check is sign-exact,
so a certificate is accepted on a CNF exactly when its signs match that
CNF's signs, and flipping a variable set G in both CNF and certificate
(hole-own variables only in proof lines) preserves acceptance. If the
verifier were sign-blind somewhere, W98's gains could be an artefact.
Per stored W98 certificate (W94 renamed sources, certs_w98), with the
standalone verifier, unchanged:
  pos      CNF and certificate both flipped on a random G (30 % of the
           CNF's variables, seeded by the id): must be accepted
  stale    the G-flipped certificate against the unflipped CNF: must be
           rejected
  single   the certificate with one pigeon variable re-flipped, against
           the unflipped CNF: must be rejected
  aux      one auxiliary variable of one hole (in its local clauses, in no
           pigeon) re-flipped in that hole only, against the unflipped
           CNF: must be rejected (exercises the hole checks, not the
           pigeon check that rejects stale / single)
  naive    pos's certificate but with every variable of G flipped in proof
           lines too (W98's first, rejected version): reported, since it
           is wrong only where counter ids meet G
A rejection on pos or an acceptance on stale / single is a failure of the
premise.

Run from the repository root: python3 -m experiments.claude_w110_unflip_control W94WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task W110.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import time
import zlib

import experiments.claude_w98_unflip as W98

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w110-unflip-control')


def flip_text(text, G):
    out = []
    for line in text.decode().splitlines():
        s = line.strip()
        if not s or s[0] in 'cp%':
            out.append(line)
        else:
            out.append(' '.join(str(-int(t) if abs(int(t)) in G else int(t)) for t in s.split()))
    return ('\n'.join(out) + '\n').encode()


def naive(cert, G):
    cert = W98.expand_refs(cert)
    f = lambda l: -l if abs(l) in G else l
    holes = [dict(h, lits=[f(l) for l in h['lits']], local=[[f(l) for l in c] for c in h['local']],
                  **({'proof': [[f(l) for l in c] for c in h['proof']]} if 'proof' in h else {})) for h in cert['holes']]
    return dict(kind='capacity_hall', pigeons=[[f(l) for l in p] for p in cert['pigeons']], holes=W98.dedupe(holes))


def check(d, name, text, cert):
    (d / f'{name}.cnf').write_bytes(text)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    t0 = time.process_time()
    ok, why = VC.verify(p)
    p.unlink()
    (d / f'{name}.cnf').unlink()
    return ok, why, round(time.process_time() - t0, 2)


def main(wd):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    src = Path(wd) / 'certs_w98'
    rows = []
    for p in sorted(src.glob('*.cert.json')):
        name = p.name[:-len('.cert.json')]
        text = (src / f'{name}.cnf').read_bytes()
        cert = json.loads(p.read_text())
        body = dict(kind=cert['kind'], pigeons=cert['pigeons'], holes=cert['holes'])
        rng = random.Random(zlib.crc32(name.encode()))
        nv = max(abs(l) for h in body['holes'] for l in h['lits'] + [x for c in h['local'] for x in c])
        nv = max(nv, max(abs(l) for q in body['pigeons'] for l in q))
        G = {v for v in range(1, nv + 1) if rng.random() < 0.3}
        pos = W98.unflip(body, G)
        pos['holes'] = W98.dedupe(pos['holes'])
        ftext = flip_text(text, G)
        row = dict(id=name, G=len(G), holes=len(body['holes']))
        row['orig_ok'], _, row['orig_cpu'] = check(d, 'o' + name, text, body)
        row['pos_ok'], row['pos_why'], row['pos_cpu'] = check(d, 'p' + name, ftext, pos)
        row['stale_ok'], row['stale_why'], _ = check(d, 's' + name, text, pos)
        v = rng.choice(sorted({abs(l) for q in body['pigeons'] for l in q}))
        one = W98.unflip(body, {v})
        one['holes'] = W98.dedupe(one['holes'])
        row['single_ok'], row['single_why'], _ = check(d, 'x' + name, text, one)
        pv = {abs(l) for q in body['pigeons'] for l in q}
        cand = [(i, sorted({abs(l) for c in h['local'] for l in c} - pv)) for i, h in enumerate(body['holes'])]
        cand = [(i, vs) for i, vs in cand if vs]
        if cand:
            i, vs = rng.choice(cand)
            a = rng.choice(vs)
            hs = W98.expand_refs(body)['holes']
            hs[i] = W98.unflip(dict(body, holes=[hs[i]]), {a})['holes'][0]
            row['aux_ok'], row['aux_why'], _ = check(d, 'a' + name, text, dict(body, holes=W98.dedupe(hs)))
        else:
            row['aux_ok'], row['aux_why'] = None, 'no aux variable'
        row['naive_ok'], row['naive_why'], _ = check(d, 'n' + name, ftext, naive(body, G))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), orig_accepted=sum(r['orig_ok'] for r in rows), pos_accepted=sum(r['pos_ok'] for r in rows),
             stale_accepted=sum(r['stale_ok'] for r in rows), single_accepted=sum(r['single_ok'] for r in rows),
             aux_tested=sum(r['aux_ok'] is not None for r in rows), aux_accepted=sum(bool(r['aux_ok']) for r in rows),
             naive_accepted=sum(r['naive_ok'] for r in rows),
             reasons=dict(stale=dict(Counter(r['stale_why'].split(' [')[0] for r in rows)), single=dict(Counter(r['single_why'].split(' [')[0] for r in rows)),
                          aux=dict(Counter((r['aux_why'] or 'accepted').split(':')[1 if ':' in (r['aux_why'] or '') else 0].strip()[:40] for r in rows)),
                          naive=dict(Counter(r['naive_why'].split(': [')[0] for r in rows if not r['naive_ok']))),
             premise_holds=all(r['pos_ok'] and not r['stale_ok'] and not r['single_ok'] and not r['aux_ok'] for r in rows if r['orig_ok']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
