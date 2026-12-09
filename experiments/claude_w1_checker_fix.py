"""W1: the meaning of repeated Boolean indicators -- corrected checker and replays.

Codex's December 9 review found two satisfiable sources accepted by the
standalone verifier (experiments/results/cnf-opus-dec09-review/counterexamples.json):
  nonbinary-rhs   `xor` with right-hand sides 2 and 3: with b = 2 the parity
                  test `popcount % 2 != 1 - b` required no clause at all, and
                  2 xor 3 = 1 made the sum look contradictory;
  shared-literal  `linear_modq` with groups {1, 2} and {1, 3}: the vertex brute
                  force chose one literal per group independently, so a tuple
                  could set variable 1 true in one group and false in the
                  other -- not a Boolean assignment.
Fixes (verifier/verify_certificate.py; the pre-W1 revision is kept as
experiments/results/w1-checker-fix/verify_certificate_pre_w1.py):
  xor          b must be 0 or 1 (not a bool), variables positive and distinct;
  linear_modq  groups must have pairwise disjoint variables (and no repeated
               variable inside a group), a vertex may not list a group twice.
The same disjointness rule is added to V105's in-run checker; V40's in-run
XOR checker is hashed by the V48 / V56 / V67 freezes and only ever receives
detected equations (bits by construction), so it is documented, not edited.
This script: (1) negative controls -- both counterexamples, signed renamings
and variable shuffles of them, and crafted forgeries (rhs -1, rhs True,
repeated equation variable, variable 0, repeated group in a vertex, a
repeated variable inside a group, groups overlapping through a negated
literal) on satisfiable sources; (2) replays every certificate directory
written so far (V51 / V79 / V97 / V100 / V103 / V107 / V115) with the old and
the new verifier: lost genuine proofs and check CPU.

Run from the repository root: python3 -m experiments.claude_w1_checker_fix
Written by Opus (Claude Opus 5.5) for todo.md task W1.
"""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/w1-checker-fix')
OLD = OUT / 'verify_certificate_pre_w1.py'
NEW = Path('verifier/verify_certificate.py')
REPLAY_DIRS = ['experiments/results/claude-v51-certificates/certs',
               'experiments/results/claude-v79-v67-certificates/certs',
               'experiments/results/claude-v97-eo-xor-certificates/certs',
               'experiments/results/claude-v100-parity-certificates/certs',
               'experiments/results/claude-v103-modq-certificates/certs',
               'experiments/results/claude-v107-linear-certificates/certs',
               'experiments/results/claude-v115-more-certificates/certs']


def write(d, name, raw, cert):
    nv = max([abs(l) for c in raw for l in c] + [1])
    src = (f'p cnf {nv} {len(raw)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in raw)).encode()
    (d / f'{name}.cnf').write_bytes(src)
    cert = dict(cert, cnf_sha256=hashlib.sha256(src).hexdigest())
    (d / f'{name}.cert.json').write_text(json.dumps(cert))


def rename_lit(l, perm, flip):
    v = perm[abs(l)]
    return (-v if l < 0 else v) * (-1 if v in flip else 1)


def rename_cert(cert, perm, flip):
    c = json.loads(json.dumps(cert))
    if c['kind'] == 'xor':
        out = []
        for vs, b in c['equations']:
            nb = b
            nvs = []
            for v in vs:
                w = perm[v]
                nvs.append(w)
                if w in flip and isinstance(b, int) and not isinstance(b, bool):
                    nb = b ^ 1 if b in (0, 1) else b + 1      # keep a non-bit a non-bit
            out.append([nvs, nb])
        c['equations'] = out
    else:
        c['groups'] = [[rename_lit(l, perm, flip) for l in g] for g in c['groups']]
        for t in c.get('terms', []):
            t['coef'] = {str(rename_lit(int(l), perm, flip)): a for l, a in t['coef'].items()}
        if 'vertices' in c:
            c['vertices'] = [[gi, [[rename_lit(l, perm, flip) for l in cl] for cl in local]] for gi, local in c['vertices']]
    return c


def run_verifier(script, d):
    out = subprocess.run([sys.executable, str(script), str(d)], capture_output=True, text=True)
    return {json.loads(l)['certificate']: json.loads(l) for l in out.stdout.splitlines() if l.startswith('{"certificate"')}


def negative_controls(d):
    rng = random.Random(1)
    cx = json.loads(Path('experiments/results/cnf-opus-dec09-review/counterexamples.json').read_text())
    made = {}
    for c in cx:
        raw = c['raw']
        cert = {k: v for k, v in c['certificate'].items() if k != 'cnf_sha256'}
        write(d, c['name'], raw, cert)
        made[c['name']] = 'review counterexample'
        nv = max(abs(l) for cl in raw for l in cl)
        for s in range(3):
            vs = list(range(1, nv + 1))
            rng.shuffle(vs)
            perm = {i + 1: vs[i] for i in range(nv)}
            flip = {v for v in vs if rng.random() < 0.5}
            raw2 = [[rename_lit(l, perm, flip) for l in cl] for cl in raw]
            write(d, f'{c["name"]}__renamed{s}', raw2, rename_cert(cert, perm, flip))
            made[f'{c["name"]}__renamed{s}'] = 'signed renaming + shuffle'
    sat = [[1, 2], [-1, -2]]                                    # x1 xor x2 = 1: satisfiable
    forg = {
        'xor_rhs_minus1': (sat, dict(kind='xor', equations=[[[1, 2], -1], [[1, 2], 0]])),
        'xor_rhs_bool': (sat, dict(kind='xor', equations=[[[1, 2], True], [[1, 2], False]])),
        'xor_repeated_var': (sat, dict(kind='xor', equations=[[[1, 1, 2], 1], [[2], 0]])),
        'xor_var_zero': (sat, dict(kind='xor', equations=[[[0, 1, 2], 1], [[0], 0]])),
    }
    # linear_modq: one exactly-one group used twice in a vertex, a repeated variable, and groups that
    # overlap through a negated literal ({1, 2} and {-1, 3} share variable 1)
    shared_neg = [[1, 2], [-1, -2], [-1, 3], [1, -3]]
    forg['lin_repeated_group'] = (shared_neg, dict(kind='linear_modq', q=3, groups=[[1, 2]], vertices=[[[0, 0], []]],
                                               terms=[dict(kind='vertex', index=0, coef={'1': 1, '2': 1}, c=2, mult=1),
                                                      dict(kind='edge', index=0, coef={'1': 1, '2': 1}, c=1, mult=2)]))
    forg['lin_repeated_var'] = (shared_neg, dict(kind='linear_modq', q=3, groups=[[1, -1]], vertices=[[[0], []]],
                                             terms=[dict(kind='edge', index=0, coef={'1': 1, '-1': 1}, c=1, mult=1)]))
    forg['lin_negated_overlap'] = (shared_neg, dict(kind='linear_modq', q=3, groups=[[1, 2], [-1, 3]],
                                                vertices=[[[0, 1], [[-1, -2]]]],
                                                terms=[dict(kind='vertex', index=0, coef={'1': 1, '-1': 1}, c=0, mult=1)]))
    for name, (raw, cert) in forg.items():
        write(d, name, raw, dict(format='oracle-cert-1', **cert))
        made[name] = 'crafted forgery'
    return made


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    neg = OUT / 'negative-controls'
    neg.mkdir(exist_ok=True)
    made = negative_controls(neg)
    old_n, new_n = run_verifier(OLD, neg), run_verifier(NEW, neg)
    controls = [dict(name=n, kind=made[n[:-len('.cert.json')]] if n[:-len('.cert.json')] in made else None,
                     old=old_n[n]['verified'], new=new_n[n]['verified'], new_reason=new_n[n]['reason'])
                for n in sorted(new_n)]
    replay = {}
    for dpath in REPLAY_DIRS:
        d = Path(dpath)
        if not d.exists():
            replay[dpath] = 'missing (regenerate with its emitter)'
            continue
        o, n = run_verifier(OLD, d), run_verifier(NEW, d)
        lost = [k for k in o if o[k]['verified'] and not n.get(k, {}).get('verified')]
        gained = [k for k in n if n[k]['verified'] and not o.get(k, {}).get('verified')]
        replay[dpath] = dict(certificates=len(n), old_verified=sum(v['verified'] for v in o.values()),
                             new_verified=sum(v['verified'] for v in n.values()), lost=lost, gained=gained,
                             old_cpu=round(sum(v['cpu'] for v in o.values()), 2), new_cpu=round(sum(v['cpu'] for v in n.values()), 2),
                             kinds=sorted({v['kind'] for v in n.values()}))
    s = dict(negative_controls=dict(n=len(controls), old_accepted=sum(c['old'] for c in controls),
                                    new_accepted=sum(c['new'] for c in controls)),
             replay=replay)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, controls=controls), indent=1))
    print(json.dumps(s, indent=1))
    for c in controls:
        print(c)


if __name__ == '__main__':
    main()
