"""Replay the accepted answers for the y2018 loss using only D21-05 for payloads.

Run from repository root with python3 -B - < .../backup.py. Use the existing
D25-04 checker invocation. Do not fetch, generate or retime any answers.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tarfile

from experiments.claude_d25_04_y2018_loss import body, check

assert __debug__
root = Path("experiments/results")
backup = root / "d21-05-y2018-deposit/objects.tar.gz"
lost = root / "e21-01-timer-deposit/k20-22-y2018.tar.gz"


def read(path):
    return json.loads((root / path).read_bytes())


pin = next(p for p in read("d25-02-recovery-export/recovery_export.json")["pins"] if p["path"] == str(backup))
assert sha256(backup.read_bytes()).hexdigest() == pin["sha256"]
data = {}
with tarfile.open(backup, "r|*") as t:
    for m in t:
        if m.isfile():
            raw = body(t.extractfile(m).read())
            d = sha256(raw).hexdigest()
            assert d not in data
            data[d] = raw
assert len(data) == 448
manifest = read("c25-07-portable-manifest/manifest.json")["manifest"]
targets = [e for e in manifest if any(x["deposit"] == str(lost) for x in e["set"]["roles"].values())]
claimed = {r["source"]: r for r in read("d25-04-y2018-loss/y2018_loss.json")["originals"]}
assert len(targets) == 200 and claimed.keys() == {e["source"] for e in targets}
alternatives = {a["source"]: a["checked"] for a in
                read("cnf-opus-dec25-early-review/audit.json")["checked_alternatives"]}
used = set()
out = {}
for e in targets:
    h, rid, verdict = e["source"], e["id"], e["verdict"]
    verifier = Path(e["set"]["verifier"]).name
    assert verifier == ("verify_model.py" if verdict == "SAT" else "verify_certificate_v11.py")
    assert all(x["deposit"] == str(lost) for x in e["set"]["roles"].values())
    hashes = {k: v["sha256"] for k, v in e["set"]["roles"].items()}
    assert h == hashes["cnf"] and claimed[h]["verdict"] == verdict
    missing = sorted(k for k, d in hashes.items() if d not in data)
    assert claimed[h]["archive_selected"] == (not missing)
    mode = "selected"
    if missing:
        if h not in alternatives:
            assert rid == "02780" and missing == ["cert.json", "cnf"] and not claimed[h]["archive_any"]
            out[rid] = dict(source=h, verdict=verdict, mode="unavailable", missing=missing)
            continue
        alt = alternatives[h]
        assert rid == "02156" and missing == ["model.json"]
        assert alt["label"] == verdict and alt["verifier"] == verifier and alt["hashes"]["cnf"] == h
        hashes, mode = alt["hashes"], "alternate"
    assert claimed[h]["archive_any"]
    payload = {k: data[d] for k, d in hashes.items()}
    if "rup" in payload:
        name = json.loads(payload["cert.json"])["proof"]
        assert name == Path(name).name and name.endswith(".rup")
    result = check(verdict, verifier, payload)
    assert result["rc"] == 0 and result["result"] == "accepted", (rid, result)
    if verdict == "SAT":
        assert json.loads(result["output"]) == {"total": 1, "failed": 0}
    else:
        assert result["output"] == "ACCEPT"
    used.update(hashes.values())
    out[rid] = dict(source=h, verdict=verdict, mode=mode, checked=True, verifier=verifier)
assert len(out) == 200 and used == data.keys()
summary = {mode: Counter(r["verdict"] for r in out.values() if r["mode"] == mode)
           for mode in ("selected", "alternate", "unavailable")}
assert summary == {"selected": {"SAT": 114, "UNSAT": 84}, "alternate": {"SAT": 1}, "unavailable": {"UNSAT": 1}}
print(json.dumps(dict(deposit=str(backup), sha256=pin["sha256"], digests=len(used),
                      checked=199, outcomes=summary, originals=out), sort_keys=True, indent=2))
