"""G22-11: how many of AJ5's 184 reported answers have an independently replayable complete bundle, from saved files only.
AJ5 deleted every witness after its replay (G22-01), so any bundle must come from another run on the same source bytes.
Search: every *.cert.json / *.model.json under the given roots (the scratch directory and the repository's
experiments/results) whose cnf_sha256 field names one of the 208 X253 source sha256 (scan(): chunked read + regex); each hit
is parsed and kept when its cnf_sha256 is an X253 source. Complete bundle = the source bytes (SCRATCH/x253/src or the G22-01
deposit, digest-checked) + the witness + any sidecar the certificate names (next to it). Each bundle is replayed on a
COPY with the unchanged verifier (v11 for certificates, verify_model for models); its answer kind (certificate = UNSAT,
model = SAT) is compared with AJ5's reported answer for that source. A witness made to be rejected (a mutant fixture)
counts only if it is accepted.
Reported: per source of the 184-source union, bundle available / replay ok / answer agrees; per round coverage of the
reporting set; SAT / UNSAT counts of covered and uncovered sources; the uncovered IDs; witnesses found for sources AJ5
did not report. W6 is kept apart: the overlap of X253's source digests with W6's 3,500 is computed and must be empty.
Run from the repository root: python3 -m experiments.claude_g22_11_aj5_replication SCRATCH   (then: ... deposit SCRATCH)
Written by Opus (Claude Opus 5.5) for todo.md task G22-11.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

OUT = Path('experiments/results/g22-11-aj5-replication')
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


KEY = re.compile(rb'"cnf_sha256"\s*:\s*"([0-9a-f]{64})"')


def scan(roots, wanted):
    """every *.cert.json / *.model.json under the roots whose first cnf_sha256 field names a wanted digest (chunked read + regex;
    the system grep -F with 208 patterns was too slow on this host)."""
    out = []
    for root in roots:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in ('.git', '__pycache__')]
            for f in fn:
                if not (f.endswith('.cert.json') or f.endswith('.model.json')):
                    continue
                p = os.path.join(dp, f)
                k = None
                try:
                    with open(p, 'rb') as fh:                  # chunked, overlapping; stops at the first cnf_sha256
                        prev = b''
                        while k is None:
                            chunk = fh.read(1 << 20)
                            if not chunk:
                                break
                            k = KEY.search(prev + chunk)
                            prev = chunk[-200:]
                except OSError:
                    continue
                if k and k.group(1).decode() in wanted:
                    out.append(p)
    return sorted(out)


def main(scratch):
    S = Path(scratch)
    x253 = {r['id']: r for r in map(json.loads, open('experiments/results/x253-heldout13/j3/run.jsonl'))}
    by_sha = {r['sha256']: i for i, r in x253.items()}
    rows = [json.loads(l) for l in open('experiments/results/aj5-hashseed-audit/run.jsonl')]
    rep = lambda c: c['result'] == 'certified' and str(c.get('replay', '')).endswith(':ok')
    reported = {}                                   # source -> {round: answer}
    for r in rows:
        for a in ('v7k23r2', 'v7k23'):
            if rep(r[a]):
                reported.setdefault(r['id'], {})[r['round']] = r[a]['answer']
    w6 = {json.loads(l)['bytes_sha256'] for l in open('experiments/results/aa1-w6-transfer/run.jsonl')}
    hits = scan([S, Path('experiments/results')], set(by_sha))
    # sources: scratch copy or the G22-01 deposit
    dep = {}
    with tarfile.open('experiments/results/g22-01-aj5-witnesses/focus-sources.tar.gz') as tf:
        for m in tf.getmembers():
            dep[m.name] = tf.extractfile(m).read()

    def source_bytes(sid):
        p = S / 'x253' / 'src' / f'{sid}.cnf'
        b = p.read_bytes() if p.is_file() else dep.get(x253[sid]['sha256'])
        return b if b is not None and sha256(b).hexdigest() == x253[sid]['sha256'] else None
    bundles = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, w in enumerate(hits):
            wp = Path(w)
            try:
                j = json.loads(wp.read_text())
            except Exception:
                continue
            sid = by_sha.get(j.get('cnf_sha256'))
            if sid is None:
                continue
            kind = 'cert' if wp.name.endswith('.cert.json') else 'model'
            stem = wp.name[:-len('.cert.json')] if kind == 'cert' else wp.name[:-len('.model.json')]
            side = j.get('proof') if kind == 'cert' and isinstance(j.get('proof'), str) else None
            src = source_bytes(sid)
            d = Path(tmp) / f'b{i}'
            d.mkdir()
            ok = src is not None and (side is None or (wp.parent / side).is_file())
            res = None
            if ok:
                (d / f'{stem}.cnf').write_bytes(src)
                shutil.copyfile(wp, d / wp.name)
                if side:
                    shutil.copyfile(wp.parent / side, d / side)
                cmd = [sys.executable, 'verifier/verify_certificate_v11.py', str(d / wp.name)] if kind == 'cert' else [sys.executable, '-c', MODEL, str(d / wp.name)]
                p = subprocess.run(cmd, capture_output=True, text=True)
                res = dict(rc=p.returncode, out=(p.stdout.strip().splitlines() or [''])[-1][:100])
            ans = kind == 'model'
            aj5 = set(reported.get(sid, {}).values())
            bundles.append(dict(witness=str(wp).replace(str(S), 'SCRATCH'), source=sid, kind=kind, witness_sha256=sha256(wp.read_bytes()).hexdigest(),
                                sidecar=side, complete=ok, replay=res, accepted=bool(res and res['rc'] == 0), answer=ans,
                                aj5_reported=sid in reported, agrees_with_aj5=(aj5 == {ans}) if sid in reported else None))
    good = {b['source'] for b in bundles if b['accepted'] and b['agrees_with_aj5']}
    lab = lambda sid: 'SAT' if set(reported[sid].values()) == {True} else 'UNSAT' if set(reported[sid].values()) == {False} else 'mixed'
    per_round = {}
    for rnd in range(3):
        rs = [s for s, v in reported.items() if rnd in v]
        per_round[str(rnd)] = dict(reported=len(rs), with_replayable_bundle=sum(s in good for s in rs))
    unc = sorted(s for s in reported if s not in good)
    res = dict(sources=len(x253), reported_union=len(reported), reported_by_answer={k: sum(lab(s) == k for s in reported) for k in ('SAT', 'UNSAT', 'mixed')},
               witness_files_searched_roots=['SCRATCH', 'experiments/results'], witness_hits=len(hits), bundles_binding_x253=len(bundles),
               bundles_accepted=sum(b['accepted'] for b in bundles),
               replayable_reported_answers=len(good), replayable_by_answer={k: sum(lab(s) == k for s in good) for k in ('SAT', 'UNSAT')},
               upper_bound_statement=f'{len(good)} of {len(reported)} reported answers have an independently replayable complete bundle from saved files',
               per_round=per_round, uncovered=len(unc), uncovered_by_answer={k: sum(lab(s) == k for s in unc) for k in ('SAT', 'UNSAT', 'mixed')},
               uncovered_ids=unc, witnesses_for_unreported_sources=[b for b in bundles if not b['aj5_reported']],
               w6_overlap=len({r['sha256'] for r in x253.values()} & w6), bundles=bundles)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k not in ('uncovered_ids', 'bundles')}, indent=1))
    for b in bundles:
        print(b['source'], b['kind'], b['witness'].split('/')[-2:], b['accepted'], b['aj5_reported'], b['agrees_with_aj5'], b['replay'])


def deposit(scratch):
    """Addendum after the run: the accepted bundles live only in scratch; deposit them (source + witness + sidecar) as one
    D21-14 digest-only bundle with a manifest, D21-14-check it, and replay each from the bundle bytes on a copy."""
    import experiments.claude_d21_14_deposit_portability as D14
    S = Path(scratch)
    r = json.loads((OUT / 'run.json').read_text())
    x253 = {q['id']: q for q in map(json.loads, open('experiments/results/x253-heldout13/j3/run.jsonl'))}
    objs, man = {}, []
    for b in r['bundles']:
        if not b['accepted']:
            continue
        wp = Path(b['witness'].replace('SCRATCH', str(S)))
        stem = wp.name[:-len('.cert.json')] if b['kind'] == 'cert' else wp.name[:-len('.model.json')]
        src = (S / 'x253' / 'src' / f"{b['source']}.cnf").read_bytes()
        assert sha256(src).hexdigest() == x253[b['source']]['sha256']
        files = {'cnf': (f'{stem}.cnf', src), b['kind'] + '.json': (wp.name, wp.read_bytes())}
        if b['sidecar']:
            files['rup'] = (b['sidecar'], (wp.parent / b['sidecar']).read_bytes())
        ent = dict(source=b['source'], witness=b['witness'], kind=b['kind'], aj5_reported=b['aj5_reported'], files={})
        for role, (name, data) in files.items():
            h = sha256(data).hexdigest()
            objs[h] = data
            ent['files'][role] = dict(name=name, sha256=h, size=len(data))
        man.append(ent)
    blob = D14.build([(h, objs[h], {}) for h in sorted(objs)])
    (OUT / 'bundles.tar.gz').write_bytes(blob)
    bsha = sha256(blob).hexdigest()
    ok, why = D14.check((OUT / 'bundles.tar.gz').read_bytes(), {h: len(d) for h, d in objs.items()}, bsha)
    rep = {}
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(OUT / 'bundles.tar.gz') as tf:
            data = {m.name: tf.extractfile(m).read() for m in tf.getmembers()}
        for i, e in enumerate(man):
            d = Path(tmp) / f'd{i}'
            d.mkdir()
            for f in e['files'].values():
                (d / f['name']).write_bytes(data[f['sha256']])
            w = next(f['name'] for role, f in e['files'].items() if role.endswith('.json'))
            cmd = [sys.executable, 'verifier/verify_certificate_v11.py', str(d / w)] if e['kind'] == 'cert' else [sys.executable, '-c', MODEL, str(d / w)]
            p = subprocess.run(cmd, capture_output=True, text=True)
            rep[e['source'] + ':' + w] = (p.stdout.strip().splitlines() or [''])[-1][:60]
    out = dict(bundle_sha256=bsha, bytes=len(blob), objects=len(objs), d21_14_check=ok, reason=why, replay_from_bundle=rep, entries=man)
    (OUT / 'deposit.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'entries'}, indent=1))


if __name__ == '__main__':
    deposit(sys.argv[2]) if sys.argv[1] == 'deposit' else main(*sys.argv[1:])
