"""X126: verifier v5 (cheaper per-source work, same accept set as v4) on the adder route (growing-family bound).

X100: at k = 2, n = 128 the frozen v4 verifier alone uses 7.3 s, more than the whole build. verifier/verify_certificate_v5.py
keeps v4's checks and changes three costs (one-pass parse, source set without sorting, carrier canonical form cached).
Here:
  equivalence  v4 and v5 on every oracle-cert-4 certificate found under the given directories (with its .cnf beside
               it): the (accepted, reason) pairs must be equal; CPU of both recorded
  tampers      on three seed certificates (an adder, a renamed shape+canon mix, a tree certificate): 8 mutations each
               (member local clause sign flip, extra local clause, wrong ref index, ref c changed, carrier proof line
               dropped, pigeon literal removed from a hole, cnf byte change, counter kind changed), and 6 DIMACS
               layouts of one source (comments mid-file, a clause split over lines, missing final 0, '%' trailer,
               blank lines, tabs) whose certificate must verify (or not) identically
  clock        cold one-clock runs (RLIMIT_CPU = 10 s) of X100's build followed by v4 or by v5, on X100's adder
               instances (k = 2, 3, 4; n = 64, 96, 128, 192)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x126_verifier_v5 WORKDIR X100WORK CERTDIR...
  python3 -m experiments.claude_x126_verifier_v5 one VERIFIER CNF OUTDIR   (cold worker; VERIFIER = v4 or v5)
Written by Opus (Claude Opus 5.5) for todo.md task X126.
"""
import copy
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402
import verify_certificate_v5 as V5   # noqa: E402

OUT = Path('experiments/results/x126-verifier-v5')


def both(p):
    res = {}
    for name, mod in (('v4', V4), ('v5', V5)):
        t = time.process_time()
        try:
            ok, why = mod.verify(p)
        except Exception as e:
            ok, why = False, f'error: {type(e).__name__}'
        res[name] = dict(ok=ok, reason=why, cpu=round(time.process_time() - t, 3))
    res['agree'] = (res['v4']['ok'], res['v4']['reason']) == (res['v5']['ok'], res['v5']['reason'])
    return res


def write_pair(d, name, cert, cnf_bytes):
    (d / f'{name}.cnf').write_bytes(cnf_bytes)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(cert))
    return p


def tampers(seed_cert, cnf_bytes, d, tag):
    rng = random.Random(f'x126:{tag}')
    out = []
    holes = seed_cert['holes']
    refs = [i for i, h in enumerate(holes) if 'ref' in h]
    carriers = [i for i, h in enumerate(holes) if 'proof' in h]

    def mut(name, f):
        c = copy.deepcopy(seed_cert)
        b = cnf_bytes
        r = f(c)
        if isinstance(r, bytes):
            b = r
            c['cnf_sha256'] = hashlib.sha256(b).hexdigest() if name != 'cnf_byte' else c['cnf_sha256']
        out.append((name, write_pair(d, f'{tag}_{name}', c, b)))
    if refs:
        i = rng.choice(refs)
        mut('member_sign', lambda c: c['holes'][i]['local'][0].__setitem__(0, -c['holes'][i]['local'][0][0]))
        mut('ref_index', lambda c: c['holes'][i].__setitem__('ref', (c['holes'][i]['ref'] + 1) % len(holes)))
        mut('ref_c', lambda c: c['holes'][i].__setitem__('c', c['holes'][i]['c'] + 1))
        mut('ref_counter', lambda c: c['holes'][i].__setitem__('counter', 'tree' if c['holes'][i].get('counter', 'sequential') == 'sequential' else 'sequential'))
    j = rng.choice(carriers)
    mut('extra_local', lambda c: c['holes'][j]['local'].append([1, 2, 3]))
    mut('proof_line', lambda c: c['holes'][j]['proof'].pop(len(c['holes'][j]['proof']) // 2))
    mut('pigeon_literal', lambda c: c['holes'][j]['lits'].pop())
    mut('cnf_byte', lambda c: cnf_bytes.replace(b' 0\n', b' 0\nc tamper\n1 -1 0\n', 1) + b'')
    return out


def layouts(seed_cert, cnf_bytes, d, tag):
    text = cnf_bytes.decode()
    lines = text.split('\n')
    head = [l for l in lines if l.startswith('p')]
    body = [l for l in lines if l and not l.startswith(('c', 'p'))]
    variants = {
        'comments_mid': '\n'.join(head + body[:len(body) // 2] + ['c a comment', '   c indented comment'] + body[len(body) // 2:]) + '\n',
        'split_clause': '\n'.join(head + [body[0].replace(' ', '\n', 1)] + body[1:]) + '\n',
        'no_final_zero': '\n'.join(head + body[:-1] + [body[-1].rsplit(' 0', 1)[0]]) + '\n',
        'percent_trailer': '\n'.join(head + body) + '\n%\n0\n',
        'blank_lines': '\n'.join(head + [x for b in body for x in (b, '')]) + '\n',
        'tabs': '\n'.join(head + [b.replace(' ', '\t') for b in body]) + '\n',
    }
    out = []
    for name, t in variants.items():
        b = t.encode()
        c = dict(seed_cert, cnf_sha256=hashlib.sha256(b).hexdigest())
        out.append((f'layout_{name}', write_pair(d, f'{tag}_layout_{name}', c, b)))
    return out


def worker(which, cnf_path, outdir):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import experiments.claude_x100_adder_cost as X100
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cert, info = X100.measure(raw, 'x100')
    say(step='build', **info)
    name = Path(cnf_path).stem + '__' + which
    p = Path(outdir) / f'{name}.cert.json'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
    t = time.process_time()
    ok, why = (V4 if which == 'v4' else V5).verify(p)
    say(final='certified' if ok else 'rejected', reason=why, verify=round(time.process_time() - t, 3))


def call(which, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x126_verifier_v5', 'one', which, str(path), str(d)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), cpu=fin['cpu'] if fin else 10.0,
                verify=(fin or {}).get('verify'))


def main(work, x100work, *certdirs):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    # 1. equivalence on existing certificates
    paths = []
    for d in certdirs + (x100work,):
        for p in sorted(Path(d).glob('*.cert.json')):
            try:
                if json.loads(p.read_text()).get('format') == 'oracle-cert-4' and p.with_name(p.name[:-10] + '.cnf').exists():
                    paths.append(p)
            except Exception:
                pass
    eq = []
    with (OUT / 'equivalence.jsonl').open('w') as f:
        for p in paths:
            r = dict(cert=str(p), **both(p))
            eq.append(r)
            f.write(json.dumps(r) + '\n')
    # 2. tampers and layouts on three seeds
    seeds = [p for p in paths if 'adder_2_64' in p.name][:1] + [p for p in paths if 'shape' in p.read_text()[:0] or '__v7' in p.name][:1] + \
        [p for p in paths if json.loads(p.read_text())['holes'][0].get('counter') == 'tree'][:1]
    tam = []
    td = work / 'tamper'
    td.mkdir(exist_ok=True)
    with (OUT / 'tampers.jsonl').open('w') as f:
        for si, sp in enumerate(seeds):
            cert = json.loads(sp.read_text())
            cnf_bytes = sp.with_name(sp.name[:-10] + '.cnf').read_bytes()
            for name, p in tampers(cert, cnf_bytes, td, f's{si}') + layouts(cert, cnf_bytes, td, f's{si}'):
                r = dict(seed=sp.name, mutation=name, **both(p))
                tam.append(r)
                f.write(json.dumps(r) + '\n')
    # 3. one clock on X100's adder instances
    clock = []
    cd = work / 'clock'
    cd.mkdir(exist_ok=True)
    with (OUT / 'clock.jsonl').open('w') as f:
        for k in (2, 3, 4):
            for n in (64, 96, 128, 192):
                p = Path(x100work) / f'adder_{k}_{n}.cnf'
                r = dict(k=k, n=n, **{w: call(w, p, cd) for w in (('v4', 'v5') if (k + n) % 2 == 0 else ('v5', 'v4'))})
                clock.append(r)
                f.write(json.dumps(r) + '\n')
                print(json.dumps(r), flush=True)
    s = dict(equivalence=dict(n=len(eq), agree=sum(r['agree'] for r in eq), accepted_v4=sum(r['v4']['ok'] for r in eq), accepted_v5=sum(r['v5']['ok'] for r in eq),
                              cpu_v4=round(sum(r['v4']['cpu'] for r in eq), 2), cpu_v5=round(sum(r['v5']['cpu'] for r in eq), 2)),
             tampers=dict(n=len(tam), agree=sum(r['agree'] for r in tam), rejected_v5=sum(not r['v5']['ok'] for r in tam if not r['mutation'].startswith('layout')),
                          mutations=sum(not r['mutation'].startswith('layout') for r in tam),
                          layouts_accepted_v5=sum(r['v5']['ok'] for r in tam if r['mutation'].startswith('layout')), layouts=sum(r['mutation'].startswith('layout') for r in tam)),
             clock={f"{r['k']}_{r['n']}": dict(v4=(r['v4']['result'], r['v4']['cpu'], r['v4']['verify']), v5=(r['v5']['result'], r['v5']['cpu'], r['v5']['verify'])) for r in clock})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(*sys.argv[1:])
