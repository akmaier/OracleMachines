"""P24-07: check O23-08's dependency and scope statements.
Inputs (read only): I22-05's index and K22-04's trials; O23-01's roles() (imported unchanged) run on a counting proxy of
N23-01's Store; O23-01's and O23-08's code (snippets asserted); O23-08's manifest (read, never rewritten); and O23-08's
run_row() (imported unchanged) for two rows.
  counts     the 661 index refs by role set: with a rup role (certificate + rup, bare rup), without one (model,
             certificate without a proof file, cnf only); distinct bundles, proof digests and inputs; the arithmetic
             behind O23-08's figure of 561 (refs minus bundles);
  opened     which roles O23-01's classification actually reads: every deposit location fetched by roles(), by role,
             and the archives they come from, against O23-08's data list for O23-01; the roles its bundle check reads
             (asserted from the code, not rerun);
  replay     O23-08's default entry point selects rows by their status in todo.md at HEAD; with the current statuses it
             would run nothing. One history-free row (O23-03) and one history-dependent row (O23-06) are replayed with
             run_row() regardless of status, into a new output, and compared with the old manifest and the committed
             outputs; the old manifest's digest is checked before and after.
Output: experiments/results/p24-07-manifest-scope/scope.json
Run from the repository root: python3 -m experiments.claude_p24_07_manifest_scope     (serial; about 2 min)
Written by Opus (Claude Opus 5.5) for todo.md task P24-07.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from experiments import claude_n23_01_digest_validation as valid
from experiments import claude_o23_01_proof_binding as O1
from experiments import claude_o23_08_portable_manifest as M

R = Path('experiments/results')
OUT = Path('experiments/results/p24-07-manifest-scope')
OLD = M.OUT / 'manifest.json'
SNIPPETS = [
    (Path('experiments/claude_o23_01_proof_binding.py'), "seen[d] = json.loads(store.get(x['deposits'][role][-1]))"),
    (Path('experiments/claude_o23_01_proof_binding.py'), "bodies = {role: store.get(ref['deposits'][role][-1]) for role in ref['roles']}"),
    (Path('experiments/claude_o23_01_proof_binding.py'), "dbytes = store.get(donor['deposits']['rup'][-1])"),
    (Path('experiments/claude_o23_08_portable_manifest.py'), "if not s.startswith('Ready for review'):"),
    (Path('experiments/claude_o23_08_portable_manifest.py'),
     "untested='the 561 refs without a rup role are classed by role only (their certificates and models read, not checked)'"),
]


class Counting:
    def __init__(self, store, role_of):
        self.store, self.role_of, self.got = store, role_of, Counter()
        self.locs = []

    def get(self, loc):
        self.got[self.role_of.get(loc, 'not an index location')] += 1
        self.locs.append(loc)
        return self.store.get(loc)


def main():
    for f, s in SNIPPETS:
        assert s in f.read_text(), (f, s)
    old_before = sha256(OLD.read_bytes()).hexdigest()
    old = json.loads(OLD.read_bytes())
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']
    k04 = json.loads((R / 'k22-04-dec14-index/index.json').read_bytes())['trials']
    refs = [(r, x) for r in i05 for x in r['refs']]
    # counts
    def roleset(x):
        k = set(x['roles']) - {'cnf'}
        return ('certificate + rup' if k == {'cert.json', 'rup'} else 'bare rup' if k == {'rup'} else
                'model' if k == {'model.json'} else 'certificate without a proof file' if k == {'cert.json'} else
                'cnf only' if not k else 'other: ' + '+'.join(sorted(k)))
    by_set = Counter(roleset(x) for _, x in refs)
    rup = [(r, x) for r, x in refs if 'rup' in x['roles']]
    bundles = {(r['source'], tuple(sorted(x['roles'].items()))) for r, x in rup}
    counts = dict(
        refs=len(refs), by_role_set=dict(by_set), with_rup=len(rup), without_rup=len(refs) - len(rup),
        rup_bundles=len(bundles), rup_bundles_by_kind=dict(Counter('certificate + rup' if 'cert.json' in dict(b[1]) else 'bare rup'
                                                                  for b in bundles)),
        distinct_proof_digests=len({x['roles']['rup'] for _, x in rup}), rup_inputs=len({r['source'] for r, _ in rup}),
        o23_08_figure=dict(stated=561, refs_minus_bundles=len(refs) - len(bundles), correct_complement=len(refs) - len(rup)))
    assert counts['without_rup'] == 508 and counts['with_rup'] == 153 and counts['rup_bundles'] == 100
    assert counts['o23_08_figure']['refs_minus_bundles'] == 561
    # which roles O23-01's classification opens
    role_of = {loc: role for _, x in refs for role, ls in x['deposits'].items() for loc in ls}
    proxy = Counting(valid.Store(), role_of)
    rc, tc = O1.roles(i05, k04, proxy)
    assert rc == json.loads((R / 'o23-01-proof-binding/binding.json').read_bytes())['role_classes']
    archives = sorted({loc.split('!')[0].split(' (')[0] for loc in proxy.locs})
    o1_pin = old['rows']['O23-01']['pin']
    listed = set(old['rows']['O23-01']['data'])
    cert_refs = [x for _, x in refs if 'cert.json' in x['roles']]
    opened = dict(
        fetches_by_role=dict(proxy.got), distinct_locations=len(set(proxy.locs)),
        distinct_certificates=len({x['roles']['cert.json'] for x in cert_refs}),
        certificate_refs=len(cert_refs),
        roles_classed_by_name_only=sorted({role for _, x in refs for role in x['roles']} - set(proxy.got)),
        archives=len(archives), archives_in_o23_08_list=sum(a in listed for a in archives),
        archives_not_listed=[a for a in archives if a not in listed],
        bundle_check_reads='every role of each of the 100 rup bundles (cnf, cert.json, rup) and one donor rup per bundle '
                           '(asserted from the code; the checks themselves were replayed in O23-01 and at midnight)',
        o23_08_statement=old['rows']['O23-01']['untested'],
        o23_08_pin=o1_pin)
    assert set(proxy.got) == {'cert.json'}
    # replay independent of queue status
    st = M.statuses()
    would_run = sorted(rid for rid in M.ROWS if st.get(rid, '').startswith('Ready for review'))
    replays = {}
    for rid in ('O23-03', 'O23-06'):
        res = M.run_row(rid, M.ROWS[rid])
        o = old['rows'][rid]
        replays[rid] = dict(
            history_needed=res['history_needed'], history_commits=res['history_commits'], pin=res['pin'][:9],
            inputs=res['inputs'], inputs_as_in_old_manifest=res['inputs'] == o['inputs'] and res['code'] == o['code'] and res['data'] == o['data'],
            command_succeeded=res['command_succeeded'], output_identical=res['output_identical'],
            output_sha256=res['output_sha256'], old_manifest_output_sha256=o['output_sha256'],
            status_at_head=st.get(rid, 'absent').split(' · ')[0])
        assert res['output_identical'] and res['output_sha256'] == o['output_sha256'], rid
    old_after = sha256(OLD.read_bytes()).hexdigest()
    assert old_after == old_before
    replay = dict(
        statuses_at_head={rid: st.get(rid, 'absent').split(' · ')[0] for rid in M.ROWS},
        default_entry_point_would_run=would_run, rows=replays,
        old_manifest=dict(path=str(OLD), sha256_before=old_before, sha256_after=old_after, unchanged=old_after == old_before),
        how=("from experiments import claude_o23_08_portable_manifest as m; r = m.run_row(rid, m.ROWS[rid]); "
             "compare r['output_sha256'] and r['output_identical'] with the old manifest's rows[rid]"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(dict(counts=counts, opened=opened, replay=replay), indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(counts=counts, opened={k: v for k, v in opened.items() if k != 'archives_not_listed'},
                          replay=replay), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
