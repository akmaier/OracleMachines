"""Rebuild the frozen X102 panel and replay both policies, withholding the truth label."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

from experiments import claude_x102_untouched_mixes_policy as panel
from experiments import claude_x105_policy_v7 as v7
from experiments import claude_x99_policy_v6 as v6

work = Path(sys.argv[1])
work.mkdir(parents=True, exist_ok=True)
for manifest in (v7.MANIFEST, v6.MANIFEST):
    for filename, target in json.loads(manifest.read_bytes())["files"].items():
        assert sha256(Path(filename).read_bytes()).hexdigest() == target
inputs = panel.build(work)
archive = {r["id"]: r for line in (panel.OUT/"run.jsonl").read_text().splitlines() if (r := json.loads(line))}
assert len(inputs) == len(archive) == 80
for source in inputs:
    assert source["sha256"] == archive[source["id"]]["sha256"]
def pair(item):
    i, source = item
    sid = source["id"]
    result = dict(id=sid, sha256=source["sha256"], base=source["base"], seed=source["seed"])
    for tag, operation in ([("x105",v7.one_x105),("x99",v6.one_x99)][::1 if i%2==0 else -1]):
        outcome = operation(work, dict(id=sid,truth=None))
        assert outcome["result"] in {"certified","timeout","open"}, (sid, tag, outcome)
        if outcome["result"] == "certified":
            folder=work/f"certs_{tag}"
            name=f"{sid}__{tag}"
            cert=folder/f"{name}.cert.json"
            body=json.loads(cert.read_bytes())
            assert body["cnf_sha256"]==source["sha256"]==sha256((folder/f"{name}.cnf").read_bytes()).hexdigest()
            checker="verifier/verify_certificate_v4.py" if body["format"]=="oracle-cert-4" else "verifier/verify_certificate.py"
            checked=subprocess.run([sys.executable,checker,str(cert)],capture_output=True,text=True,check=True)
            assert json.loads(checked.stdout.splitlines()[0])["verified"]
            outcome["replayed"]=True
        result[tag]=outcome
    return result
with ThreadPoolExecutor(max_workers=4) as executor, (work/"review.jsonl").open("w") as log:
    for row in executor.map(pair,enumerate(inputs)):
        print(json.dumps(row),file=log,flush=True)
