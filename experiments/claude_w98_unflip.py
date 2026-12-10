"""W98: certificates for signed renamings by un-flipping an oriented certificate.

The verifier's capacity_hall requires neither positive pigeon literals nor
positive hole literals (pigeons: source clauses on distinct variables; the
counter is built over the hole's literals as given; the canonical form
keeps signs). So a capacity certificate found on an oriented copy -- the
CNF with the variables in a set F negated -- becomes a certificate of the
original by negating, in every literal of every pigeon, hole lits, local
clause, the variables in F; in proof lines only the hole's own variables
(the verifier numbers a hole's counter variables from just above that
hole's top variable, so they can share ids with other holes' variables,
which may be in F -- a first version flipped those and was rejected).
Per renamed source of W94 (64): orient with W52's combined rule (as W34),
and if that copy yields no certificate, with W84's pigeon-first
orientation; on the oriented copy run V74.find with V81's fast capacity
(fallback V68's search); un-flip; write; check with the standalone
verifier on the original renamed bytes. Cold: each attempt is a fresh
process under RLIMIT_CPU = 10 s (W6 / W31 protocol).

Run from the repository root:
  python3 -m experiments.claude_w98_unflip run W94WORKDIR [JOBS]
  python3 -m experiments.claude_w98_unflip one CNF OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task W98.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/w98-unflip')
LIMIT = 10
PIGEON_FIRST = False
PLAIN_FIRST = False
AUTO = False
ONLY = None          # W106: one orientation candidate per process ('plain', 'w52', 'pigeon'); default: all


def stage(s):
    print(json.dumps(dict(stage=s, cpu=round(time.process_time(), 3))), flush=True)


def find_on(cnf):
    import experiments.claude_v74_single_clause_holes as V74
    import experiments.claude_v81_fast_capacity as V81
    import experiments.claude_v68_direct_proofs as V68
    import experiments.claude_v71_emit_tree as V71
    saved = V74.capacity
    V74.capacity = V81.fast_capacity
    try:
        c = V74.find(cnf, Counter())
    finally:
        V74.capacity = saved
    if c is None or not V68.check(cnf, c):
        c = V74.find(cnf, Counter())
        if c is None or not V68.check(cnf, c):
            return None
    return dict(pigeons=c['pigeons'], holes=dedupe(V71.holes_out(c)))


def dedupe(holes):
    """Replace a hole's proof by a ref to an earlier proof-carrying hole with the verifier's same canonical form,
    capacity and counter (W103: V74 emitted a proof on every one of 64 identical Sinz holes, 262k lines, 18 s)."""
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    seen, out = {}, []
    for h in holes:
        if 'proof' in h and not h.get('carrier'):
            key = (VC.canon(h['lits'], h['local']), h['c'], h.get('counter', 'sequential'))
            if key in seen:
                h = {k: v for k, v in h.items() if k != 'proof'}
                h['ref'] = seen[key]
            else:
                seen[key] = len(out)
        out.append(h)
    return out


def expand_refs(cert):
    """Give every ref hole its own proof (oriented space): the referenced hole's proof mapped through the
    positional correspondence of the two holes (equal canonical forms), counter variables shifted by the
    difference of the holes' top variables. Needed because a renaming flips holes differently, so after
    un-flipping their signed canonical forms differ and a ref would be rejected."""
    holes = [dict(h) for h in cert['holes']]
    for h in holes:
        if 'ref' not in h:
            continue
        r = holes[h['ref']]
        m = {abs(a): abs(b) for a, b in zip(r['lits'], h['lits'])}
        for ca, cb in zip(r['local'], h['local']):
            for a, b in zip(ca, cb):
                assert m.setdefault(abs(a), abs(b)) == abs(b)
        top_r = max([abs(l) for c in r['local'] for l in c] + [abs(l) for l in r['lits']])
        top_h = max([abs(l) for c in h['local'] for l in c] + [abs(l) for l in h['lits']])
        mv = lambda v: m[v] if v in m else (v - top_r + top_h if v > top_r else None)
        h['proof'] = [[(1 if l > 0 else -1) * mv(abs(l)) for l in c] for c in r['proof']]
        del h['ref']
    return dict(cert, holes=holes)


def unflip(cert, F):
    cert = expand_refs(cert)
    f = lambda l: -l if abs(l) in F else l
    holes = []
    for h in cert['holes']:
        e = dict(h)
        e['lits'] = [f(l) for l in h['lits']]
        e['local'] = [[f(l) for l in c] for c in h['local']]
        if 'proof' in h:                     # the verifier's counter variables start just above THIS hole's
            own = {abs(l) for c in h['local'] for l in c} | {abs(l) for l in h['lits']}   # top variable and may
            g = lambda l: -l if abs(l) in F and abs(l) in own else l                          # coincide with other
            e['proof'] = [[g(l) for l in c] for c in h['proof']]                                # holes' variables
        holes.append(e)
    return dict(kind='capacity_hall', pigeons=[[f(l) for l in p] for p in cert['pigeons']], holes=holes)


def worker(cnf_path, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    stage('import')
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_model as VM
    import experiments.claude_w83_oriented_diagnosis as W83
    import experiments.claude_w84_pigeon_orientation as W84
    raw_bytes = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw_bytes)]
    stage('orient')
    tried = []
    cert = None
    if AUTO:                                          # W105: plain first iff V74's dry pass finds >= 3 holes
        import experiments.claude_w102_v62_open as W102
        _, comps = W102.dry(cnf)
        print(json.dumps(dict(dry_components=comps)), flush=True)
        globals()['PLAIN_FIRST'] = comps >= 3
    canonical, flip, ocnf = W83.oriented(cnf) if not PLAIN_FIRST and ONLY not in ('plain', 'pigeon') else (None, None, None)
    candidates = []
    if flip:
        candidates.append(('w52', set(flip), ocnf))
    fam = W84.pigeon_family(cnf) if ONLY in (None, 'pigeon') else []
    aux = W84.aux_signs(cnf, fam, Counter()) if len(fam) >= 3 else None
    if aux is not None:
        F = {abs(l) for c in fam for l in c if l < 0} | aux
        candidates.append(('pigeon', F, [tuple(-l if abs(l) in F else l for l in c) for c in cnf]))
    if PIGEON_FIRST:                                  # W99: try pigeon-first orientation before W52's
        candidates.sort(key=lambda t: t[0] != 'pigeon')
    if PLAIN_FIRST:                                   # W103: the unoriented CNF first (capacity route, fast emission)
        candidates.insert(0, ('plain', set(), cnf))
    if ONLY:
        candidates = [t for t in candidates if t[0] == ONLY]
    for tag, F, oc in candidates:
        stage(f'find_{tag}')
        c = find_on(oc)
        tried.append(tag)
        if c is not None:
            cert, used, Fu = c, tag, F
            break
    if cert is None:
        print(json.dumps(dict(result='declined', tried=tried)), flush=True)
        return
    stage('emit')
    out = Path(outdir)
    (out / f'{name}.cnf').write_bytes(raw_bytes)
    h = hashlib.sha256(raw_bytes).hexdigest()
    final = unflip(cert, Fu)
    final['holes'] = dedupe(final['holes'])          # re-share proofs among holes that are sign-identical after un-flipping
    (out / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, **final)))
    stage('verify')
    ok, why = VC.verify(out / f'{name}.cert.json')
    print(json.dumps(dict(result='certified' if ok else 'rejected', orientation=used, reason=why,
                          cpu=round(time.process_time(), 3))), flush=True)


def attempt(wd, src):
    d = Path(wd) / 'certs_w98'
    d.mkdir(exist_ok=True)
    t0 = time.time()
    p = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w98_unflip', 'one',
                        str(Path(wd) / 'src' / f'{src["id"]}.cnf'), str(d), src['id']], capture_output=True, text=True)
    lines = [json.loads(l) for l in p.stdout.splitlines() if l.startswith('{')]
    stages = [l['stage'] for l in lines if 'stage' in l]
    res = next((l for l in lines if 'result' in l), None)
    row = dict(id=src['id'], family=src['family'], n=src['n'], wall=round(time.time() - t0, 2), returncode=p.returncode)
    if res is None:
        row.update(result='timeout' if p.returncode in (-24, -9, 152, 137) else 'error', stage=stages[-1] if stages else 'start',
                   stderr=p.stderr[-300:] if p.returncode not in (-24, -9) else None)
    else:
        row.update(res)
    return row


def run(wd, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = [s for s in json.loads((Path(wd) / 'sources.json').read_text()) if s['presentation'] == 'renamed']
    w94 = {json.loads(l)['id']: json.loads(l)['status'] for l in open('experiments/results/w94-cold-new-families/run.jsonl')}
    rows = []
    with ThreadPoolExecutor(jobs) as ex, open(OUT / 'run.jsonl', 'w') as f:
        for row in ex.map(lambda s: attempt(wd, s), srcs):
            row['w94_status'] = w94.get(row['id'])
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
    s = dict(n=len(rows), certified=sum(r['result'] == 'certified' for r in rows),
             rejected=sum(r['result'] == 'rejected' for r in rows), timeout=sum(r['result'] == 'timeout' for r in rows),
             declined=sum(r['result'] == 'declined' for r in rows), error=sum(r['result'] == 'error' for r in rows),
             w94_certified=sum(r['w94_status'] == 'certified' for r in rows),
             union=sum(r['result'] == 'certified' or r['w94_status'] == 'certified' for r in rows),
             by_orientation=dict(Counter(r.get('orientation') for r in rows if r['result'] == 'certified')),
             by_family={fam: f"{sum(r['result'] == 'certified' for r in rows if r['family'] == fam)} / "
                             f"{sum(r['family'] == fam for r in rows)}" for fam in dict.fromkeys(r['family'] for r in rows)})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        PIGEON_FIRST = '--pigeon-first' in sys.argv
        PLAIN_FIRST = '--plain-first' in sys.argv
        AUTO = '--auto' in sys.argv
        ONLY = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--only=')), None)
        if ONLY == 'plain':
            PLAIN_FIRST = True
        worker(*sys.argv[2:5])
    else:
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4)
