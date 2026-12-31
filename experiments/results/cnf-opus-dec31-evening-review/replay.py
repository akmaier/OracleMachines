"""Replay U31-05 and U31-06 with independent upper and lower certificates.
Run python3 -B -m experiments.results.cnf-opus-dec31-evening-review.replay.
"""
import contextlib
import hashlib
from importlib import import_module
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments import claude_u31_05_greatest as u5, claude_u31_06_incomparable as u6

audit = import_module("experiments.results.cnf-opus-dec31-afternoon-review.audit")


def replay():
    originals = {}
    with TemporaryDirectory() as d:
        for m in (u5, u6):
            old, score, cores = m.OUT, m.score, m.cores
            filename = old.name.split('-')[-1]+'.json'
            # One-sign singletons contribute no pairs to either comparison.
            # Keep all input generators, but replace the score calculation.
            m.OUT = Path(d)
            m.score = lambda R,vis: audit.score(R,vis=='strict')
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    assert m.main()==0
                expected = (old/filename).read_bytes()
                assert (m.OUT/filename).read_bytes()==expected
                originals[filename] = hashlib.sha256(expected).hexdigest()
            finally:
                m.OUT, m.score, m.cores = old,score,cores
    return dict(submissions=originals,checks=audit.stats)


if __name__ == '__main__':
    print(json.dumps(replay(),indent=2,sort_keys=True))
