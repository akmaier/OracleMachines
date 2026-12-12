"""X4: recover two renamed roles per row on a held-out encoding (W111's modulo totalizer).

Panel (maps withheld from every blind arm):
  bases      W111.instance(k, n, p) for (k, p) in (2, 2), (3, 2), (3, 3) and
             n in (8, 16, 32): UNSAT (m = kn + 1 pigeons); and a SAT sibling
             with the last pigeon clause dropped (m - 1 = kn pigeons to place)
  transform  per base and seed 4004 + t, t < T:
             - row-preserving permutation: pigeon rows and hole columns
               permuted, x(i, j) -> x(pi(i), sigma(j))
             - two local roles per row (hole), remapped independently: the
               hole's remainder registers r_N (all internal nodes) permuted
               among themselves, and its quotient registers q_N likewise; carries
               keep their place
             - all auxiliary variables relabelled at random, a random sign flip
               per variable, clause order shuffled
             The composite map is a bijection on variables (checked), so it is
             applied consistently at every interface and the transformed truth
             equals the base's. The map is written to WORK/maps and read only
             by the supplied-map control.
Arms (cold, RLIMIT_CPU = 10 s each worker):
  w114     W114's cold union on the bytes: W31's routes (w8b, v85, cdcl), then
           W98's unflip worker plain-first and pigeon-first, each attempt its
           own 10 s (as in W114; a union of independent budgets)
  blind    correspondence without the map: X87's canonical order when the
           source-order classes split (holes <= 1,200 local clauses), X98's
           batch recovery and W116's tree proof; reports the search work
           (refinements, leaves, automorphisms found) and classes
  v7       X105's frozen v7 portfolio (covers SAT siblings too)
  map      supplied-map positive control: W111's explicit proof on the base
           (hole 0, other holes as refs) or a placed base model completed by
           V89, transported through the map to the transformed variables
           (the verifier's tree registers renumbered above the new top), and
           checked on the transformed bytes by verify_certificate_v4 /
           verify_model
Nonunique correspondences: a row (hole) whose canonical search finds an
automorphism has more than one correspondence to the base; counted per source.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x4_role_correspondence WORKDIR
  python3 -m experiments.claude_x4_role_correspondence one ARM CNF OUTDIR [MAP]   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X4.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/x4-role-correspondence')
T = 3
BASES = [(k, n, p) for k, p in ((2, 2), (3, 2), (3, 3)) for n in (8, 16, 32)]
CANON_MAX_LOCAL = 1200


def base(k, n, p, sat):
    import experiments.claude_w111_modulo_totalizer as W111
    raw, pigeons, holes = W111.instance(k, n, p)
    if sat:
        raw = raw[:len(pigeons) - 1] + raw[len(pigeons):]
        pigeons = pigeons[:-1]
    return raw, pigeons, holes


def transform(raw, pigeons, holes, k, n, seed):
    rng = random.Random(seed)
    m = len(holes[0][0])
    pi = list(range(m))
    rng.shuffle(pi)
    sg = list(range(n))
    rng.shuffle(sg)
    f = {}
    for i in range(m):
        for j in range(n):
            f[i * n + j + 1] = pi[i] * n + sg[j] + 1
    aux = sorted({abs(l) for c in raw for l in c} - set(f))
    role = {}
    for _, _, regs in holes:                              # two roles per row: remainders and quotients, permuted within the hole
        rs = sorted({v for key, (r, q, c) in regs.items() if key[1] - key[0] > 1 for v in r})
        qs = sorted({v for key, (r, q, c) in regs.items() for v in q})
        for grp in (rs, qs):
            perm = list(grp)
            rng.shuffle(perm)
            role.update(zip(grp, perm))
    slots = list(range(m * n + 1, m * n + 1 + len(aux)))
    rng.shuffle(slots)
    relabel = dict(zip(aux, slots))
    for v in aux:
        f[v] = relabel[role.get(v, v)]
    assert len(set(f.values())) == len(f) and set(f) == {abs(l) for c in raw for l in c} | set(f)
    sign = {v: rng.choice((1, -1)) for v in f}
    mp = lambda l: sign[abs(l)] * f[abs(l)] * (1 if l > 0 else -1)
    out = [tuple(mp(l) for l in c) for c in raw]
    rng.shuffle(out)
    return out, {str(v): [f[v], sign[v]] for v in f}


def build(wd):
    import experiments.claude_w6_cold_union as W6
    wd = Path(wd)
    (wd / 'src').mkdir(parents=True, exist_ok=True)
    (wd / 'maps').mkdir(exist_ok=True)
    srcs = []
    for k, n, p in BASES:
        for sat in (False, True):
            raw, pigeons, holes = base(k, n, p, sat)
            for t in range(T):
                seed = 4004 + 100 * len(srcs) + t
                cnf, mp = transform(raw, pigeons, holes, k, n, seed)
                sid = f'mto_{k}_{p}_{n}_{"sat" if sat else "unsat"}_{t}'
                text = W6.dimacs([list(c) for c in cnf]).encode()
                (wd / 'src' / f'{sid}.cnf').write_bytes(text)
                (wd / 'maps' / f'{sid}.json').write_text(json.dumps(dict(k=k, n=n, p=p, sat=sat, map=mp)))
                srcs.append(dict(id=sid, k=k, n=n, p=p, truth=sat, seed=seed, sha256=hashlib.sha256(text).hexdigest(),
                                 aliases=[dict(name=sid, group='x4', truth=sat)]))
    (wd / 'sources.json').write_text(json.dumps(srcs, indent=1))
    return srcs


def worker(arm, cnf_path, outdir, map_path=None):
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    name = Path(cnf_path).stem + f'__x4{arm}'
    out = Path(outdir)

    def check_cert(cert, **kw):
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
        t0 = time.process_time()
        ok, why = V4.verify(p)
        say(step='verify', verified=ok, reason=why, step_cpu=round(time.process_time() - t0, 3))
        say(final='certified' if ok else 'rejected', answer=False, **kw)

    def check_model(model, **kw):
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        nv = max(abs(l) for c in cnf for l in c)
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v in range(1, nv + 1) if model.get(v)))))
        ok, why = VM.verify(p)
        say(final='certified' if ok else 'rejected', answer=True, reason=why, **kw)

    if arm == 'blind':
        import experiments.claude_w116_tree_recognition as W116
        import experiments.claude_x60_shape_classes as X60
        import experiments.claude_x87_fast_canon as X87
        import experiments.claude_x98_batch_recovery as X98
        W116.recover = X98.recover
        t0 = time.process_time()
        fam, holes = X60.holes_of(cnf)
        classes0 = len({V4.canon_signed(x['lits'], x['local']) for x in holes})
        st = Counter()
        if classes0 > 1 and holes and max(len(x['local']) for x in holes) <= CANON_MAX_LOCAL:
            kn = set()
            per = []
            for x in holes:
                a0 = st['automorphisms']
                lits, local = X87.order_hole(x['lits'], x['local'], st, kn)
                per.append(st['automorphisms'] > a0)
                x['lits'], x['local'] = lits, local
            st['rows_with_automorphism'] = sum(per)
        say(step='order', step_cpu=round(time.process_time() - t0, 3), classes_source=classes0, **st)
        base_holes = X60.holes_of
        X60.holes_of = lambda c: (fam, holes)
        t0 = time.process_time()
        try:
            cert, info = W116.construct(cnf)
        finally:
            X60.holes_of = base_holes
        say(step='construct', step_cpu=round(time.process_time() - t0, 3), classes=info.get('classes'), stage=info.get('stage'),
            reason=info.get('reason'), lines=info.get('proof_lines'))
        if cert is None:
            say(final='declined', stage=info.get('stage'))
            return
        check_cert(cert, lines=info.get('proof_lines'))
        return
    if arm == 'map':
        import experiments.claude_v89_fast_cdcl as V89
        import experiments.claude_w111_modulo_totalizer as W111
        info = json.loads(Path(map_path).read_text())
        k, n, p, sat = info['k'], info['n'], info['p'], info['sat']
        f = {int(v): (t, s) for v, (t, s) in info['map'].items()}
        mp = lambda l: f[abs(l)][1] * f[abs(l)][0] * (1 if l > 0 else -1)
        t0 = time.process_time()
        braw, pigeons, holes = base(k, n, p, sat)
        if sat:
            units = [(pigeons[i][i // k],) for i in range(len(pigeons))]
            st, model = V89.cdcl([tuple(c) for c in braw] + units, Counter())
            say(step='base_model', status=st, step_cpu=round(time.process_time() - t0, 3))
            tm = {f[v][0]: (val if f[v][1] > 0 else not val) for v, val in model.items() if v in f}
            check_model(tm, build_cpu=round(time.process_time() - t0, 3))
            return
        vs0, local0, regs0 = holes[0]
        pr = W111.proof(vs0, local0, regs0, k, p)
        top_b = max([abs(l) for c in local0 for l in c] + [abs(l) for l in vs0])
        tl0 = [[mp(l) for l in c] for c in local0]
        tv0 = [mp(l) for l in vs0]
        top_t = max([abs(l) for c in tl0 for l in c] + [abs(l) for l in tv0])
        mpr = lambda l: mp(l) if abs(l) <= top_b else (1 if l > 0 else -1) * (top_t + abs(l) - top_b)   # verifier registers sit above the top
        hs = [dict(lits=tv0, c=k, local=tl0, counter='tree', proof=[[mpr(l) for l in c] for c in pr])]
        hs += [dict(lits=[mp(l) for l in vs], c=k, local=[[mp(l) for l in c] for c in local], counter='tree', ref=0, signed=True)
               for vs, local, _ in holes[1:]]
        cert = dict(kind='capacity_hall', pigeons=[[mp(l) for l in q] for q in pigeons], holes=hs)
        say(step='transport', step_cpu=round(time.process_time() - t0, 3), lines=len(pr))
        check_cert(cert, lines=len(pr))
        return
    raise SystemExit(f'unknown arm {arm}')


def call(arm, cnf_path, d, map_path=None):
    import time
    t0 = time.time()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x4_role_correspondence', 'one', arm, str(cnf_path), str(d)]
                        + ([str(map_path)] if map_path else []), capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    steps = {e['step']: e for e in ev if 'step' in e}
    res = dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
               cpu=fin['cpu'] if fin else 10.0, wall=round(time.time() - t0, 2), steps=steps,
               last_step=ev[-1].get('step') if ev else None)
    if res['result'] == 'error':
        res['stderr'] = pr.stderr[-300:]
    return res


def main(wd):
    import experiments.claude_u1_union as U
    import experiments.claude_w114_mto_routes as W114
    import experiments.claude_w31_v85_cold_union as W31
    import experiments.claude_x105_policy_v7 as X105
    for f_, hh in json.loads(X105.MANIFEST.read_text())['files'].items():
        assert U.file_hash(f_) == hh, f'{f_} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    wd = Path(wd)
    srcs = build(wd)
    (wd / 'certs').mkdir(exist_ok=True)

    def one(s):
        cnf = wd / 'src' / f"{s['id']}.cnf"
        r = dict({k: s[k] for k in ('id', 'k', 'n', 'p', 'truth', 'seed', 'sha256')})
        r['map'] = call('map', cnf, wd / 'certs', wd / 'maps' / f"{s['id']}.json")
        r['blind'] = call('blind', cnf, wd / 'certs')
        v7 = X105.one_x105(wd, dict(id=s['id'], truth=str(s['truth'])))
        r['v7'] = dict(result=v7['result'], route=v7.get('route'), cpu=v7.get('cpu'))
        atts = []
        src = dict(id=s['id'], truth=s['truth'])
        for route in W31.ORDER:
            atts.append(W31.attempt(wd, src, route))
            if atts[-1]['result'] in ('certified', 'wrong'):
                break
        if not any(a['result'] == 'certified' for a in atts):
            for flag in ('--plain-first', '--pigeon-first'):
                atts.append(W114.unflip_attempt(wd, src, flag))
                if atts[-1]['result'] == 'certified':
                    break
        r['w114'] = dict(result=next((a['result'] for a in atts if a['result'] in ('certified', 'wrong')), 'open'),
                         route=next((a['route'] for a in atts if a['result'] == 'certified'), None), attempts=len(atts))
        print(json.dumps(dict(id=s['id'], map=r['map']['result'], blind=r['blind']['result'], v7=r['v7']['result'], w114=r['w114']['result'])), flush=True)
        return r
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as fo:
        for r in ex.map(one, srcs):
            rows.append(r)
            fo.write(json.dumps(r) + '\n')
            fo.flush()
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for part, g in (('unsat', [r for r in rows if r['truth'] is False]), ('sat', [r for r in rows if r['truth'] is True])):
        s[part] = dict(n=len(g), **{a: sum(ok(r, a) for r in g) for a in ('map', 'blind', 'v7', 'w114')},
                       wrong=sum(r[a]['result'] == 'wrong' or (ok(r, a) and r[a].get('steps', {}).get('verify') is not None and part == 'sat')
                                 for r in g for a in ('blind',)),
                       rejected=sum(r[a]['result'] == 'rejected' for r in g for a in ('map', 'blind')),
                       by_kpn={f"{r['k']}/{r['p']}/{r['n']}": {a: sum(ok(x, a) for x in g if (x['k'], x['p'], x['n']) == (r['k'], r['p'], r['n']))
                                                              for a in ('map', 'blind', 'v7', 'w114')} for r in g},
                       blind_rows_with_automorphism=sum((r['blind']['steps'].get('order') or {}).get('rows_with_automorphism', 0) for r in g),
                       blind_sources_nonunique=sum(((r['blind']['steps'].get('order') or {}).get('rows_with_automorphism', 0) or 0) > 0 for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    else:
        main(sys.argv[1])
