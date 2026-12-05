import json
import unittest
from copy import deepcopy
from hashlib import sha256

from experiments.verify_cnf_frontier_certificates import rup_check, verify


class FrontierCertificateTests(unittest.TestCase):
    def test_rup_replays_guarded_branches_and_serialized_empty_clause(self):
        cnf = [[x, y] for x in (-7, 7) for y in (-41, 41)]
        self.assertTrue(rup_check(cnf, [[7], [-7], []]))
        self.assertFalse(rup_check(cnf, [[]]))
        self.assertFalse(rup_check(cnf, [[7]]))
        self.assertFalse(rup_check([[3, 3]], [[-3], []]))
        self.assertTrue(rup_check([[-3, -3], [3]], [[]]))

    def test_bundle_rejects_missing_duplicate_or_wrong_evidence(self):
        raw = json.dumps(dict(
            records=[dict(case=i, mode='polarity', discovery={'summary': {'closed': False}}, answer=sat)
                     for i, sat in enumerate((True, False))],
            cases=[{'source': [[20]]}, {'source': [[9], [-9]]}])).encode()
        sat = dict(case=0, true_labels=[20])
        unsat = dict(case=1, proof=[[]])
        bundle = dict(format='cnf-frontier-source-certificates-v1',
                      archive_sha256=sha256(raw).hexdigest(), sources=[sat, unsat])
        self.assertEqual(verify(raw, bundle), {'SAT': 1, 'UNSAT': 1})
        for rows in ([sat], [sat, sat], [unsat, dict(case=0, true_labels=[])],
                     [unsat, dict(case=0, proof=[[]])], [sat, dict(case=1, proof=[])],
                     [sat, dict(case=1, proof=[[0], []])],
                     [dict(case=0, proof=[[]], true_labels=[20]), unsat]):
            with self.assertRaises(ValueError):
                verify(raw, dict(bundle, sources=rows))
        altered = deepcopy(bundle)
        altered['archive_sha256'] = 'wrong'
        with self.assertRaises(ValueError):
            verify(raw, altered)
