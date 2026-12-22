"""L22-10: K22-07's deposit audit reconciled by unique original and by trial, its RUP requirements rechecked, and its
scan snapshot reconciled with the producer pins.
Input: K22-07's audit.json (682 records), read only; the Dec 13 new-refutations.tar.gz for the one located RUP
certificate; git ls-tree at the commits around each producer.
  trials     the 682 records split into the 601 declarations and the 81 records without one (by file and reason);
  originals  one row per distinct source digest over all 682 records: trials, declarations, kinds, files, controls,
             whether the source bytes were located (K22-07's source_locations); located against unlocated digests;
  rup        all 116 declarations of kind 'rup', each placed in exactly one class:
               certificate located, proof named and resolved   the certificate's bytes are tracked; its 'proof' names a
                                                              member beside it that exists, with its digest; its
                                                              cnf_sha256 is compared with the declared source;
               certificate declared, bytes not located        the declared digest is not found: which proof file the
                                                              certificate names is unknown, so no proof requirement
                                                              can be checked ('missing proof' would assert more);
               kind declared, no witness digest              maps.json declares only the kind 'rup': neither a
                                                              certificate nor a proof is identified;
  snapshot   for K22-06 (rule: tracked paths minus .part-NNNN), K22-07 (minus parts and its own output path) and the
             evening review's repeat (K22-07's rule): the commits from the producer's base to its result commit whose
             path counts reproduce the recorded count; whether those commits have identical path sets; parts and
             joined streams (bases) at each. A scan of the working tree records no commit, so when several commits
             match, the exact snapshot (and any uncommitted working-tree content) is unknown and stated as such.
Output: experiments/results/l22-10-deposit-reconcile/reconcile.json.
Run from the repository root: python3 -m experiments.claude_l22_10_deposit_reconcile
Written by Opus (Claude Opus 5.5) for todo.md task L22-10.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'l22-10-deposit-reconcile'
PART = re.compile(r'.*\.part-\d{4}$')
PRODUCERS = [
    dict(name='K22-06', base='924b5ec20', result='696bb35dc', recorded=101128, exclude=None, source='k22-06-miss-inventory/inventory.json summary.files_scanned'),
    dict(name='K22-07', base='696bb35dc', result='68463d072', recorded=101134, exclude='k22-07-deposit-audit', source='k22-07-deposit-audit/audit.json summary.files_scanned'),
    dict(name='evening review (K22-07 repeat)', base='d59a718d9', result='d59a718d9', recorded=101139, exclude='k22-07-deposit-audit',
         source='2026-12-22-evening-review.md: nonsplit paths 101,134 -> 101,139'),
]


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def paths_at(c):
    return git('ls-tree', '-r', '--name-only', c).splitlines()


def snapshot(p):
    commits = git('rev-list', '--reverse', f"{p['base']}^..{p['result']}").split()
    rows = []
    for c in commits:
        ps = paths_at(c)
        parts = [x for x in ps if PART.match(x)]
        excl = [x for x in ps if p['exclude'] and p['exclude'] in x]
        n = len(ps) - len(parts) - len(excl)
        rows.append(dict(commit=c[:9], subject=git('log', '-1', '--format=%s', c).strip(), tracked=len(ps), parts=len(parts),
                         joined_streams=len({re.sub(r'\.part-\d{4}$', '', x) for x in parts}), excluded_output_paths=len(excl), nonsplit=n,
                         matches=n == p['recorded'], path_set=sha256('\n'.join(sorted(ps)).encode()).hexdigest()[:16]))
    m = [r for r in rows if r['matches']]
    sets = {r['path_set'] for r in m}
    state = ('no commit in the range reproduces the count' if not m else
             f"exactly one commit ({m[0]['commit']})" if len(m) == 1 else
             f"{len(m)} commits with identical path sets; which one was checked out, and any uncommitted working-tree content, is not recorded"
             if len(sets) == 1 else f"{len(m)} commits with {len(sets)} different path sets: snapshot unknown")
    return dict(producer=p['name'], recorded=p['recorded'], recorded_in=p['source'], exclusion=p['exclude'] or 'parts only',
                range=f"{p['base']}^..{p['result']}", commits=rows, matching=[r['commit'] for r in m], snapshot=state)


def main():
    a = json.loads((R / 'k22-07-deposit-audit/audit.json').read_bytes())
    recs = a['records']
    decl = [r for r in recs if r['status'] != 'no declaration']
    nodecl = [r for r in recs if r['status'] == 'no declaration']
    trials = dict(records=len(recs), declarations=len(decl), without_declaration=len(nodecl),
                  declarations_by_status=dict(Counter(r['status'] for r in decl)),
                  declarations_by_file=dict(Counter(r['file'].split('/')[-1] for r in decl)),
                  without_declaration_by_file_and_result=dict(Counter(f"{r['file'].split('/')[-1]} / {r['arm']} / {r['result']}" for r in nodecl)),
                  without_declaration_controls=dict(Counter(str(r['control']) for r in nodecl)))
    by = defaultdict(list)
    for r in recs:
        by[r['source']].append(r)
    originals = []
    for s, rs in sorted(by.items()):
        d = [r for r in rs if r['status'] != 'no declaration']
        originals.append(dict(source=s, trials=len(rs), declarations=len(d), resolved=sum(r['status'] == 'resolved' for r in d),
                              located=any(r['source_locations'] for r in rs), kinds=dict(Counter(str(r['kind']) for r in d)),
                              files=sorted({r['file'].split('/')[-1] for r in rs}), controls=sorted({r['control'] for r in rs if r['control']}),
                              ids=sorted({r['id'] for r in rs})[:3]))
    decl_src = {r['source'] for r in decl}
    orig = dict(distinct_sources=len(originals), with_declaration=len(decl_src), without_any_declaration=len(originals) - len(decl_src),
                located=sum(o['located'] for o in originals), located_with_declaration=sum(o['located'] for o in originals if o['source'] in decl_src),
                unlocated_with_declaration=sum(not o['located'] for o in originals if o['source'] in decl_src),
                unlocated_without_declaration=sum(not o['located'] for o in originals if o['source'] not in decl_src),
                located_ids=[o['ids'] for o in originals if o['located']],
                by_trial_count=dict(sorted(Counter(o['trials'] for o in originals).items())),
                by_declaration_count=dict(sorted(Counter(o['declarations'] for o in originals).items())))
    with tarfile.open(R / 'cnf-opus-dec13-review/new-refutations.tar.gz') as tf:
        members = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    by_digest = {sha256(b).hexdigest(): (n, b) for n, b in members.items()}
    rup = []
    for r in decl:
        if r['kind'] != 'rup':
            continue
        if r['witness'] is None:
            cls, detail = 'kind declared, no witness digest', dict(declared_kind='rup')
        elif r['witness'] in by_digest:
            name, b = by_digest[r['witness']]
            c = json.loads(b)
            pn = c.get('proof')
            pm = [n for n in members if n == pn]
            cls = 'certificate located, proof named and resolved' if pn and len(pm) == 1 else 'certificate located, proof not resolved'
            detail = dict(certificate=name, proof=pn, proof_sha256=sha256(members[pm[0]]).hexdigest() if len(pm) == 1 else None,
                          proof_bytes=len(members[pm[0]]) if len(pm) == 1 else None,
                          cert_cnf_sha256=c.get('cnf_sha256'), cert_cnf_matches_declared_source=c.get('cnf_sha256') == r['source'])
        else:
            cls, detail = 'certificate declared, bytes not located', dict(witness=r['witness'])
        rup.append(dict(file=r['file'].split('/')[-1], id=r['id'], arm=r['arm'], source=r['source'], control=r['control'], truth=r['truth'],
                        k22_07_missing=r['missing'], cls=cls, detail=detail))
    rup_s = dict(declarations=len(rup), by_class=dict(Counter(x['cls'] for x in rup)),
                 k22_07_counted_missing_proof=sum('proof' in x['k22_07_missing'] for x in rup),
                 k22_07_missing_proof_by_recheck=dict(Counter(x['cls'] for x in rup if 'proof' in x['k22_07_missing'])),
                 distinct_sources=len({x['source'] for x in rup}), located_certificate=[x for x in rup if x['cls'].startswith('certificate located')])
    snaps = [snapshot(p) for p in PRODUCERS]
    summ = dict(trials=trials, originals=orig, rup=rup_s,
                snapshots=[{k: v for k, v in s.items() if k != 'commits'} for s in snaps])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reconcile.json').write_text(json.dumps(dict(summary=summ, originals=originals, rup=rup, snapshots=snaps), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
