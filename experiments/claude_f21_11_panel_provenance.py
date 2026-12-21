"""F21-11: archival provenance of the K20-13 and K20-14 panels (outside W6; not part of any W6 / four-deposit accounting).
K20-13 (AK7 mu^j(G) panel + AK6 controls): per call (source x arm) the source bytes in SCRATCH/k2013/src (sha256 against
K20-13's tracked manifest where listed), the witness left in SCRATCH/k2013/certs, the recorded outcome and replay; every
available witness re-checked independently on a COPY with the unchanged verifier v13 (certificates; it delegates older
formats) or verify_model; missing files / sidecars listed. K20-14 (Z20-22 encoding-2 + AQ4 panels): the route's models
were checked in-process and NOT written; the sources are in SCRATCH/z2022/src and SCRATCH/aq4/src (sha256 against the
tracked manifests), so each SAT decision is repeatable only by re-running the deterministic route -- receipt only for the
witness; the recorded outcomes are listed.
Digests are first measured now (after the calls); no witness digest was recorded at execution in either run.
Run from the repository root: python3 -m experiments.claude_f21_11_panel_provenance SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task F21-11.
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'f21-11-panel-provenance'
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


def main(scratch):
    S = Path(scratch)
    k13 = json.loads((R / 'k20-13-base-gate/run.json').read_text())
    man = {m['tag']: m['sha256'] for m in json.loads((R / 'k20-13-base-gate/manifest.json').read_text())}
    rows13 = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        calls = [(r['tag'], a, r[a]) for r in k13['rows'] for a in ('v7k59', 'v7k23')]
        calls += [(f"ak6_{c['name']}", 'gate', dict(result='certified' if c['certified'] else 'declined', replay=None)) for c in k13['controls']]
        for n, (src_tag, arm, rec) in enumerate(calls):
            src = S / 'k2013' / 'src' / f'{src_tag}.cnf'
            tag = f'{src_tag}__{arm}' if arm != 'gate' else src_tag
            files = {p.name[len(tag) + 1:]: p for p in (S / 'k2013' / 'certs').glob(f'{tag}.*')}
            row = dict(source_tag=src_tag, arm=arm, recorded=rec['result'], recorded_replay=rec.get('replay'),
                       source_sha256=sha256(src.read_bytes()).hexdigest() if src.is_file() else None,
                       source_matches_manifest=(sha256(src.read_bytes()).hexdigest() == man[src_tag]) if src.is_file() and src_tag in man else None,
                       witness={r: sha256(p.read_bytes()).hexdigest()[:16] for r, p in files.items() if r != 'cnf'})
            kind = 'cert' if 'cert.json' in files else 'model' if 'model.json' in files else None
            if kind:
                w = tmp / f'w{n}'
                w.mkdir()
                for p in files.values():
                    shutil.copyfile(p, w / p.name)
                c = json.loads((w / f'{tag}.cert.json').read_text()) if kind == 'cert' else {}
                side = c.get('proof') if isinstance(c.get('proof'), str) else None
                row['missing_sidecar'] = side if side and not (w / side).is_file() else None
                if kind == 'cert':
                    pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v13.py', str(w / f'{tag}.cert.json')], capture_output=True, text=True)
                else:
                    pr = subprocess.run([sys.executable, '-c', MODEL, str(w / f'{tag}.model.json')], capture_output=True, text=True)
                row['recheck'] = 'ok' if pr.returncode == 0 else 'FAIL'
            row['class'] = ('certified, witness available' if kind else 'certified, receipt only') if rec['result'] == 'certified' else \
                           ('not decided, leftover witness' if kind else 'not decided, no file')
            rows13.append(row)
    k14 = json.loads((R / 'k20-14-latin-recogniser/run.json').read_text())
    srcdirs = {'Z20-22 encoding 2': (S / 'z2022' / 'src', 'experiments/results/z20-22-skyscraper-enc2/manifest.json'),
               'AQ4 encoding': (S / 'aq4' / 'src', 'experiments/results/aq4-skyscrapers/manifest.json')}
    mans = {p: {m['name']: m['sha256'] for m in json.loads(Path(mp).read_text())} for p, (_, mp) in srcdirs.items()}
    rows14 = []
    for r in k14['rows']:
        d, _ = srcdirs[r['panel']]
        f = d / f"{r['name']}.cnf"
        rows14.append(dict(panel=r['panel'], name=r['name'], truth=r['truth'], recorded=r['result'], model_checked_in_process=r['model_checked'],
                           source_available=f.is_file(), source_matches_manifest=f.is_file() and sha256(f.read_bytes()).hexdigest() == mans[r['panel']][r['name']],
                           witness='none written (model checked in-process); repeatable by re-running the deterministic route on the source'))
    from collections import Counter
    summ = dict(k20_13=dict(calls=len(rows13), classes=dict(Counter(r['class'] for r in rows13)),
                            recheck_ok=sum(r.get('recheck') == 'ok' for r in rows13), recheck_fail=sum(r.get('recheck') == 'FAIL' for r in rows13),
                            missing_sidecars=[r['source_tag'] for r in rows13 if r.get('missing_sidecar')],
                            sources_available=sum(r['source_sha256'] is not None for r in rows13),
                            sources_match_manifest=sum(r['source_matches_manifest'] is True for r in rows13)),
                k20_14=dict(sources=len(rows14), sources_available=sum(r['source_available'] for r in rows14),
                            sources_match_manifest=sum(r['source_matches_manifest'] for r in rows14),
                            sat_decided_receipts=sum(r['recorded'] == 'SAT' for r in rows14), witnesses_archived=0),
                binding='no witness digest recorded at execution in either run; digests measured now',
                accounting='outside W6: not part of the four-deposit or W6 union')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, k20_13=rows13, k20_14=rows14), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
