"""X91: the last W114 sources under one clock: trimmed blind tree proofs (growing-family bound, after W116 / X84 / X86).

W116 certifies 28 / 30 W114 sources; mto_3_2_128 (original and renamed)
builds in 4.3 s (2,559 lines) and v4 verification does not finish in the
rest of the 10 s. A first profile (development, mto_3_2_128 original, no
limit): construct 3.2 s (X60 holes_of 1.3 s of it), v4 verify 4.1-4.3 s, of
which the proof's RUP check is small: read_dimacs + normalize of the source
are about 2 s and canon_signed for the 127 signed refs (carrier and member,
recomputed per member) about 1.5-2 s. So the levers on the certificate side
are the proof's lines and every hole's local clause list.
Arm 'trim' (W116's construct unchanged, then):
  1. a forward pass over the carrier's problem (local + the verifier's tree
     counter) with X54's reason-tracking unit propagation records each
     line's antecedents, proof lines and problem clauses alike;
  2. a backward pass from the empty clause keeps the needed lines and the
     needed local clauses (plus the first local clause holding the hole's
     top variable, so the verifier numbers its tree registers as before);
  3. every class member keeps the same clause positions, so canon_signed
     still matches its carrier (the verifier checks).
Arm 'w116': W116's worker unchanged.
Protocol: cold process, RLIMIT_CPU = 10 s, paired and alternating, one job:
all 30 W114 sources once per arm, then REPS more pairs on the four sources
at the edge (mto_3_2_128, mto_3_3_128, original and renamed).

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x91_mto_trim W114DIR
  python3 -m experiments.claude_x91_mto_trim one CNF OUTDIR      (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X91.
"""
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x91-mto-trim')
REPS = 4
EDGE = ('mto_3_2_128', 'mto_3_3_128')


def trim_cert(cert):
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    H = cert['holes']
    for car, h0 in enumerate(H):
        if 'proof' not in h0:
            continue
        local, k = h0['local'], h0['c']
        top = max([abs(l) for c in local for l in c] + [abs(l) for l in h0['lits']])
        prob = [tuple(c) for c in V1.normalize(local + V1.tree_at_least(list(h0['lits']), k + 1, top))]
        e, n = X54.TraceUP(), len(prob)
        for i, c in enumerate(prob):
            e.add(list(c), i)
        ante, proof = [], h0['proof']
        for j, c in enumerate(proof):
            core = e.implied_core(list(c))
            if core is None:
                raise AssertionError(f'line {j} not RUP')
            ante.append(set(core))
            e.add(list(c), n + j)
            if e.inconsistent is not None:
                ante[-1] |= set(e.core_of(e.inconsistent))
                proof = proof[:j + 1]
                break
        need, used = {len(proof) - 1}, set()
        for j in range(len(proof) - 1, -1, -1):
            if j in need:
                need |= {a - n for a in ante[j] if a >= n and a != n + j}
                used |= {a for a in ante[j] if a < n}
        keep = [proof[j] for j in range(len(proof)) if j in need]
        if keep[-1]:
            keep.append([])
        usedc = {prob[a] for a in used}
        topc = next(i for i, c in enumerate(local) if top in {abs(l) for l in c})
        idx = [i for i, c in enumerate(local) if tuple(sorted(set(c))) in usedc or i == topc]
        h0['proof'] = keep
        for h in H:
            if h is h0 or h.get('ref') == car:
                h['local'] = [h['local'][i] for i in idx]
    return cert


def worker(cnf_path, outdir):
    import hashlib
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_w116_tree_recognition as W116
    import verify_certificate_v4 as V4
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    t0 = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    say(step='parse', step_cpu=round(time.process_time() - t0, 3))
    t0 = time.process_time()
    cert, info = W116.construct(cnf)
    say(step='construct', step_cpu=round(time.process_time() - t0, 3), stage=info.get('stage'), lines=info.get('proof_lines'))
    if cert is None:
        say(final='declined', stage=info.get('stage'))
        return
    t0 = time.process_time()
    before = sum(len(x['local']) for x in cert['holes'])
    cert = trim_cert(cert)
    lines = sum(len(x.get('proof', [])) for x in cert['holes'])
    say(step='trim', step_cpu=round(time.process_time() - t0, 3), lines=lines, local_before=before,
        local_after=sum(len(x['local']) for x in cert['holes']))
    t0 = time.process_time()
    name = Path(cnf_path).stem + '__x91'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p = Path(outdir) / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
    say(step='write', step_cpu=round(time.process_time() - t0, 3), bytes=p.stat().st_size)
    t0 = time.process_time()
    ok, why = V4.verify(p)
    say(step='verify', verified=ok, reason=why, step_cpu=round(time.process_time() - t0, 3))
    say(final='certified' if ok else 'rejected', lines=lines)
    p.unlink()
    (Path(outdir) / f'{name}.cnf').unlink()


def call(cnf_path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x91_mto_trim', 'one', str(cnf_path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    steps = {e['step']: e for e in ev if 'step' in e}
    res = dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
               cpu=fin['cpu'] if fin else 10.0, lines=(fin or {}).get('lines'), last_step=ev[-1].get('step') if ev else None,
               **{f'{s}_cpu': steps.get(s, {}).get('step_cpu') for s in ('parse', 'construct', 'trim', 'write', 'verify')},
               local_before=steps.get('trim', {}).get('local_before'), local_after=steps.get('trim', {}).get('local_after'),
               bytes=steps.get('write', {}).get('bytes'), reason=steps.get('verify', {}).get('reason'))
    if res['result'] == 'error':
        res['stderr'] = pr.stderr[-300:]
    return res


def main(wdir):
    import experiments.claude_w116_tree_recognition as W116
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(wdir) / 'certs_x91'
    d.mkdir(exist_ok=True)
    srcs = json.loads((Path(wdir) / 'sources.json').read_text())
    plan = [(s, 0) for s in srcs] + [(s, r) for r in range(1, REPS + 1) for s in srcs if s['aliases'][0]['name'] in EDGE]
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for i, (s, rep) in enumerate(plan):
            cnf = Path(wdir) / 'src' / f"{s['id']}.cnf"
            arms = ('trim', 'w116') if i % 2 == 0 else ('w116', 'trim')
            res = {a: (call(cnf, d) if a == 'trim' else W116.call(cnf, d)) for a in arms}
            row = dict(id=s['id'], name=s['aliases'][0]['name'], presentation=s['presentation'], rep=rep, sha256=s['sha256'],
                       first=arms[0], **res)
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(name=row['name'], pres=row['presentation'], rep=rep, trim=(res['trim']['result'], res['trim']['cpu']),
                                  w116=(res['w116']['result'], res['w116']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(once=dict(n=sum(r['rep'] == 0 for r in rows), **{a: sum(ok(r, a) for r in rows if r['rep'] == 0) for a in ('trim', 'w116')}),
             rejected=sum(r[a]['result'] == 'rejected' for r in rows for a in ('trim', 'w116')),
             edge={f"{n}/{p}": {a: f"{sum(ok(r, a) for r in rows if r['name'] == n and r['presentation'] == p)}/{REPS + 1}" for a in ('trim', 'w116')}
                   for n in EDGE for p in ('original', 'renamed')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1])
