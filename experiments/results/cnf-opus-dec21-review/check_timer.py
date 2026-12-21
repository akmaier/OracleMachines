"""Regression control for the original K20-22 CPU receipt. No SAT worker runs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from experiments.claude_k20_22_replay_cpu import replay

# The placeholder checker does the same tiny amount of work on both calls.
# It waits for the parent to finish the chosen control before it exits.
CHECKER = """
from pathlib import Path
import sys, time
directory = Path(sys.argv[1]).parent
(directory / 'started').touch()
limit = time.monotonic() + 15
while not (directory / 'done').exists():
    if time.monotonic() > limit:
        raise TimeoutError('no signal')
    time.sleep(.005)
print(time.process_time())
"""
OTHER_CHILD = """
import time
while time.process_time() < 0.6:
    pass
print(time.process_time())
"""


def control(overlap):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / 'sample.cert.json').write_text('{}')
        checker = path / 'checker.py'
        checker.write_text(CHECKER)
        other_cpu = []

        def signal():
            limit = time.monotonic() + 15
            while not (path / 'started').exists():
                if time.monotonic() > limit:
                    return
                time.sleep(.005)
            if overlap:
                # The same parent waits for another child inside replay's interval.
                other_cpu.append(float(subprocess.check_output([sys.executable, '-c', OTHER_CHILD])))
            else:
                time.sleep(.6)
            (path / 'done').touch()

        t = threading.Thread(target=signal)
        t.start()
        verdict, charged, printed = replay(path, 'sample', str(checker))
        t.join()
        assert verdict == 'cert:ok' and len(other_cpu) == int(overlap)
        observed = float(printed)
        return dict(checker_self_cpu=round(observed, 6), helper_cpu=charged,
                    sibling_cpu=round(sum(other_cpu), 6), excess=round(charged - observed, 6))


if __name__ == '__main__':
    isolated, shared = control(False), control(True)
    print(json.dumps(dict(isolated=isolated, overlapping=shared), indent=2))
    if not (isolated['excess'] < .1 and shared['excess'] > .5 and shared['sibling_cpu'] >= .6):
        raise SystemExit('Interference was not reproduced within the control tolerances')
