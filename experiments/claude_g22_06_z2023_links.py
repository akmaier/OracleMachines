"""G22-06: link each later Z20-23 success to archived bytes -- exact role sets, full digests, sidecars included.
Calls: the 21 Z20-23 successes in F21-06's inventory (W20-11 n34 x3, W20-15 six pairs, W20-16 twelve), each a role set
{role: sha256} over every file the call left (cnf, cert.json / model.json, rup sidecar), digests as F21-06 measured them
(and re-measured now from SCRATCH when the files are still there).
Archived units (role sets with full digests, from tracked records only):
  D20      d20-05-replay-index units (the D21-01 deposit + tracked recoveries)
  Y20-18   d21-05-y2018-deposit index ids
  E21-01   e21-01-timer-deposit index (K20-21 and K20-22 Y2018 units; added after the first run, which omitted them)
  G22-02 / G22-04 / G22-11   the manifests of this batch's deposits
An object counts as ARCHIVED when its digest is a member of a tracked digest-only bundle or a tracked recovery location
(cnf-opus-dec21-review/replayed.json 'locations').
Per call: exact match = an archived unit with the same role names and the same digest in every role, and every object
archived; partial = only some roles share a digest with some unit (reported by role). Ablation: for each matched call
and each of its roles, the role set without that role must no longer match any unit exactly (so the match rests on every
role, the sidecar included). Counts: trials (calls), unique sources (cnf digest), unique bundles (exact role sets).
Run from the repository root: python3 -m experiments.claude_g22_06_z2023_links SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task G22-06.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

R = Path('experiments/results')
OUT = R / 'g22-06-z2023-links'


def archived_objects():
    objs = set()
    for p in subprocess.run(['git', 'ls-files', 'experiments/results'], capture_output=True, text=True).stdout.split():
        if p.endswith('.tar.gz'):
            try:
                with tarfile.open(p) as tf:
                    objs |= {m.name for m in tf.getmembers() if len(m.name) == 64}
            except Exception:
                pass
    objs |= set(json.loads((R / 'cnf-opus-dec21-review/replayed.json').read_text())['locations'])
    return objs


def units():
    out = []
    for u in json.loads((R / 'd20-05-replay-index/index.json').read_text())['units']:
        out.append(('D20', f"{u['run']}/{u['tag']}", {k: v['sha256'] for k, v in u['files'].items()}))
    for e in json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())['ids']:
        if e['files']:
            out.append(('Y20-18', e['id'], {k: v['sha256'] for k, v in e['files'].items()}))
    e01 = json.loads((R / 'e21-01-timer-deposit/index.json').read_text())
    for key, lab in (('k20_21', 'E21-01/K20-21'), ('k20_22_y2018', 'E21-01/K20-22')):
        for e in e01[key]:
            if e.get('files'):
                out.append((lab, e.get('tag') or e.get('id'), {k: v['sha256'] for k, v in e['files'].items()}))
    for c in json.loads((R / 'g22-02-unlinked-successes/manifest.json').read_text())['calls']:
        out.append(('G22-02', c['call'], {k: v['sha256'] for k, v in c['files'].items()}))
    for c in json.loads((R / 'g22-04-k2013-retention/manifest.json').read_text())['calls']:
        out.append(('G22-04', c['call'], {k: v['sha256'] for k, v in c['files'].items()}))
    for e in json.loads((R / 'g22-11-aj5-replication/deposit.json').read_text())['entries']:
        out.append(('G22-11', e['source'], {('cert.json' if k == 'cert.json' else 'model.json' if k == 'model.json' else k): v['sha256'] for k, v in e['files'].items()}))
    return out


def main(scratch):
    S = Path(scratch)
    f06 = json.loads((R / 'f21-06-check-files/run.json').read_text())['rows']
    arch = archived_objects()
    U = units()
    exact = {}
    for a, uid, rs in U:
        exact.setdefault(tuple(sorted(rs.items())), []).append(f'{a}:{uid}')
    by_digest = {}
    for a, uid, rs in U:
        for role, h in rs.items():
            by_digest.setdefault(h, set()).add(f'{a}:{uid}:{role}')
    calls = []
    for r in f06:
        if not (r['run'].startswith('Z20-23') and r['class'].startswith('success')):
            continue
        rs = {k: v['sha256'] for k, v in r['files'].items()}
        now = {}
        for k in rs:
            p = S / r['dir'] / f"{r['tag']}.{k}"
            now[k] = sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        key = tuple(sorted(rs.items()))
        m = exact.get(key, [])
        ablation = {role: bool(exact.get(tuple(sorted((k, v) for k, v in rs.items() if k != role)))) for role in rs} if m else None
        calls.append(dict(scenario=r['run'].split('/')[1], call=r['tag'], roles=sorted(rs), role_set=rs,
                          digests_now_equal_f21_06={k: (now[k] == rs[k]) if now[k] else None for k in rs},
                          exact_match=m, all_objects_archived=all(h in arch for h in rs.values()),
                          archived_by_role={k: h in arch for k, h in rs.items()},
                          partial_by_role={k: sorted(by_digest.get(h, set()))[:4] for k, h in rs.items()},
                          ablation_still_matches=ablation))
    linked = [c for c in calls if c['exact_match'] and c['all_objects_archived']]
    scen = sorted({c['scenario'] for c in calls})
    counts = {s: dict(trials=sum(c['scenario'] == s for c in calls),
                      unique_sources=len({c['role_set'].get('cnf') for c in calls if c['scenario'] == s}),
                      unique_bundles=len({tuple(sorted(c['role_set'].items())) for c in calls if c['scenario'] == s}),
                      linked_trials=sum(c['scenario'] == s for c in linked),
                      linked_unique_bundles=len({tuple(sorted(c['role_set'].items())) for c in linked if c['scenario'] == s})) for s in scen}
    res = dict(calls=len(calls), linked_exact=len(linked), unlinked=[c['call'] for c in calls if c not in linked],
               ablation_every_role_needed=all(not any(c['ablation_still_matches'].values()) for c in linked),
               counts=counts, archived_objects_known=len(arch), archived_units=len(U), rows=calls)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))
    for c in calls:
        print(c['scenario'], c['call'], c['roles'], c['exact_match'][:2], c['all_objects_archived'], c['ablation_still_matches'])


if __name__ == '__main__':
    main(*sys.argv[1:])
