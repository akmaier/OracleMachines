"""Replay the 04:00 controls on the H26-03 reader against unchanged and edited copies. No archive writes."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import tempfile

assert __debug__
root = Path("experiments/results")
replay = json.loads((root / "cnf-opus-dec26-midnight-review/replay.json").read_bytes())
locations = (root / "f25-05-recovery-locations/locations.tsv").read_bytes()
verifier = "verifier/verify_certificate_v4.py"
assert replay["verifiers"][verifier] == replay["results"]["alternate SAT"] == 1
observed = {}


def trial(name, data, *args):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "locations.tsv").write_bytes(locations)
        (Path(tmp) / "replay.json").write_text(json.dumps(data))
        argv = [a.replace("COPY", tmp) for a in (args or ["--receipts", "COPY"])]
        p = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_h26_03_reader", *argv],
                           capture_output=True, text=True, check=False)
        out = p.stdout.replace(str(Path(tmp).resolve()), "<copy>").splitlines()
        observed[name] = dict(code=p.returncode, result=out[-1] if out else "",
                              traceback="Traceback" in p.stderr,
                              reported_copy=any("receipts (<copy>)" in line for line in out))


trial("unchanged", replay)
for section, key, value in [("results", "alternate SAT", 1.0), ("results", "alternate SAT", True),
                            ("verifiers", verifier, 1.0), ("verifiers", verifier, True),
                            ("results", "alternate SAT", 2)]:
    obj = deepcopy(replay)
    obj[section][key] = value
    trial(f"{section} count one as {value!r}", obj)
for key in ["id", "verifier"]:
    obj = deepcopy(replay)
    obj["receipts"][0][key] = []
    trial("list for " + key, obj)
bad = deepcopy(replay)
bad["receipts"][0]["result"] = "rejected"
trial("changed result", bad)
trial("equals syntax on changed result", bad, "--receipts=COPY")
with tempfile.TemporaryDirectory() as ok:
    (Path(ok) / "locations.tsv").write_bytes(locations)
    (Path(ok) / "replay.json").write_text(json.dumps(replay))
    trial("repeated flag with changed second copy", bad, "--receipts", ok, "--receipts", "COPY")
trial("unknown option on changed result", bad, "--receipt", "COPY")
trial("missing argument", bad, "--receipts")
print(json.dumps(observed, indent=2, sort_keys=True))
