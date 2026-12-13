"""X131 (measurement): how much of verify_certificate_v4 time is member-reference canonicalization (what X131's
permutation-carrying references in a verifier v6 would replace), RUP checking of carriers, and the rest (parse,
normalize, source membership of every hole's local clauses, capacity bookkeeping)? Timers wrap V1.check_rup and the
canon / canon_signed calls; v4 itself is unchanged. Inputs: X100's adder certificates (k = 2-4, n = 64-192) and three
X159 class-cache certificates (k = 3, n = 48 / 64).
Run from the repository root: PYTHONPATH=. python3 experiments/claude_x131_ref_share.py CERT...
Written by Opus (Claude Opus 5.5) for todo.md task X131.
"""import json, sys, time, glob
sys.path.insert(0, 'verifier')
import verify_certificate as V1
import verify_certificate_v4 as V4
T = {'rup': 0.0, 'canon': 0.0}
orig_rup, orig_cs, orig_c = V1.check_rup, V4.canon_signed, V1.canon
def rup(*a):
    t = time.process_time(); r = orig_rup(*a); T['rup'] += time.process_time() - t; return r
def cs(*a):
    t = time.process_time(); r = orig_cs(*a); T['canon'] += time.process_time() - t; return r
def cn(*a):
    t = time.process_time(); r = orig_c(*a); T['canon'] += time.process_time() - t; return r
V1.check_rup = rup; V4.canon_signed = cs; V1.canon = cn
rows = []
for p in sys.argv[1:]:
    c = json.load(open(p))
    if c.get('format') != 'oracle-cert-4' or c.get('kind') != 'capacity_hall':
        continue
    T['rup'] = T['canon'] = 0.0
    t = time.process_time(); ok, why = V4.verify(p); tot = time.process_time() - t
    refs = sum('ref' in h for h in c['holes']); carriers = sum('proof' in h for h in c['holes'])
    rows.append(dict(cert=p.split('/')[-1], ok=ok, total=round(tot, 3), rup=round(T['rup'], 3), refs_canon=round(T['canon'], 3),
                     rest=round(tot - T['rup'] - T['canon'], 3), holes=len(c['holes']), refs=refs, carriers=carriers))
    print(json.dumps(rows[-1]), flush=True)
json.dump(rows, open('experiments/results/x131-v6-refs/share.json', 'w'), indent=1)
