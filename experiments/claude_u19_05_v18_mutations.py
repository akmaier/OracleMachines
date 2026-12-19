"""U19-05: mutation test of verifier v18 on a tiny UNSAT formula (one valid split-tree certificate, six mutations that
must be rejected). Run from a scratch directory with PYTHONPATH set to the repository root and verifier/ copied there.
Written by Opus (Claude Opus 5.5) for todo.md task U19-05.
"""
import sys, json, hashlib, copy, subprocess
sys.path.insert(0, 'verifier')
from collections import Counter
import verify_certificate_v18 as V18
import experiments.claude_v89_fast_cdcl as V89, experiments.claude_an6_fast_hints as AN6
import experiments.claude_ac17_lineages as AC17
cnf = [(1, 2, 3), (-1, 2), (1, -2), (-1, -2, 3), (-3, 4), (-3, -4), (2, 3, 4), (-2, -4)]
def proof_for(sigma):
    cl = [tuple(c) for c in cnf] + [(l,) for l in sigma]
    st, pr = V89.cdcl([list(c) for c in cl], Counter()); assert st == 'UNSAT', (sigma, st)
    return AN6.hint_fast(cl, [], pr)
sep = [1, 2, 3]
good = [[1], [-1, 2], [-1, -2, 3], [-1, -2, -3]]
cert = dict(format='oracle-cert-18', kind='split_tree_hinted', sep=sep, cases=[dict(sigma=s, proof=proof_for(s)) for s in good])
raw = AC17.dimacs(cnf); cert['cnf_sha256'] = hashlib.sha256(raw).hexdigest()
open('T.cnf', 'wb').write(raw)
def run(c, tag):
    json.dump(c, open('T.cert.json', 'w'))
    r = subprocess.run([sys.executable, 'verifier/verify_certificate_v18.py', 'T.cert.json'], capture_output=True, text=True)
    print(tag, r.returncode, r.stdout.strip()[-120:])
run(cert, 'valid')
c = copy.deepcopy(cert); del c['cases'][3]; run(c, 'missing case')
c = copy.deepcopy(cert); c['cases'].append(dict(sigma=[1, 2], proof=proof_for([1, 2]))); run(c, 'overlap')
c = copy.deepcopy(cert); c['cases'].append(copy.deepcopy(c['cases'][0])); run(c, 'repeat')
c = copy.deepcopy(cert); c['cases'][1]['sigma'] = [2, -1]; run(c, 'out of order')
c = copy.deepcopy(cert); c['cases'][2]['proof'] = c['cases'][2]['proof'][:-1]; run(c, 'truncated proof')
c = copy.deepcopy(cert); c['sep'] = [1, 2, 9]; run(c, 'sep not in source')
