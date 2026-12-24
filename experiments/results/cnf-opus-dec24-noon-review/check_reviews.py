"""Replay archived December review records. No producing code or external files."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions for the review")

R = Path("experiments/results")
saved = runpy.run_path(str(R / "cnf-opus-dec23-noon-review/replay.py"))
read, archive, verify = (saved[k] for k in ("read", "archive", "verify"))
prior = read("cnf-opus-dec23-noon-review/replay.json")["records"]
ledger = read("r24-08-portable-reconcile/reconcile.json")["originals"]
checked = []


def dec14():
    files = archive(str(saved["DEC14"]))
    trials = read("cnf-opus-dec14-review/w6-audit.json")["selected_replay"]
    for row in trials:
        src = row["sha256"]
        cnf = files[row["id"] + ".cnf"]
        assert sha256(cnf).hexdigest() == src
        for arm in ("v7", "v7j", "v7k"):
            trial = row[arm]
            if trial["result"] != "certified":
                assert trial["result"] == "timeout" and "checked_artifact_sha256" not in trial
                continue
            tag = row["id"] + "__" + arm
            role = "model.json" if row["truth"] else "cert.json"
            body = files[tag + "." + role]
            hashes = {"cnf": src, role: trial["checked_artifact_sha256"]}
            assert sha256(body).hexdigest() == hashes[role]
            assert json.loads(body)["cnf_sha256"] == src
            if role == "model.json":
                result = verify(src, "SAT", {"cnf": cnf, role: body}, hashes)
            else:
                # The v4 CLI emits a record and a summary, unlike v11.
                checker = Path("verifier/verify_certificate_v4.py").resolve()
                with tempfile.TemporaryDirectory() as tmp:
                    (Path(tmp) / "w.cnf").write_bytes(cnf)
                    (Path(tmp) / "w.cert.json").write_bytes(body)
                    p = subprocess.run([sys.executable, "-I", str(checker), "w.cert.json"],
                                       cwd=tmp, check=True, capture_output=True, text=True, timeout=300)
                    record, total = map(json.loads, p.stdout.splitlines())
                    assert not p.stderr and record["verified"] and total == {"total": 1, "failed": 0}
                result = dict(label="UNSAT", verifier=checker.name, hashes=hashes)
            checked.append(dict(result, run="K22-04 (Dec 14 review)", call=tag, logged=role))
    assert len(checked) == 9


def dec16():
    cold = "cnf-opus-dec16-review"
    noon = "cnf-opus-dec16-noon"
    files = archive(str(R / cold / "ripple-replays.tar.gz"))
    for row in read(cold + "/review.json")["cold_runs"]:
        src = row["sha256"]
        label = ledger[src]["verdict"]
        role = "model.json" if label == "SAT" else "cert.json"
        for arm, trial in row["arms"].items():
            if "artifact_sha256" not in trial:
                assert trial["result"] == "timeout"
                continue
            tag = src + arm
            name = tag + "." + role
            bodies = {"cnf": files[tag + ".cnf"], role: files[name]}
            expected = {"cnf": src, role: trial["artifact_sha256"]}
            if isinstance(json.loads(files[name]).get("proof"), str):
                bodies["rup"] = files[tag + ".rup"]
                expected["rup"] = sha256(bodies["rup"]).hexdigest()
            result = verify(src, label, bodies, expected)
            checked.append(dict(result, run=cold, call=name, logged=role))
    assert len(checked) == 16
    # One retained model per remaining SAT original. The later receipts
    # give the file digest, so these checks get no producer attribution.
    seen = set(prior) | {c["hashes"]["cnf"] for c in checked}
    pairs = archive(str(R / noon / "paired-evidence.tar.gz"))
    for receipt in read(noon + "/paired-receipts.json"):
        src = receipt["sha256"]
        if src in seen or receipt["checked"] != "model:ok":
            continue
        tag = receipt["tag"]
        bodies = {role: pairs[tag + "." + role] for role in ("cnf", "model.json")}
        result = verify(src, "SAT", bodies, {"cnf": src, "model.json": receipt["evidence"]})
        checked.append(dict(result, run=noon, call=tag + ".model.json", logged=None))
        seen.add(src)
    assert len(checked) == 54


dec14()
dec16()
assert all(ledger[r["hashes"]["cnf"]]["verdict"] == r["label"] for r in checked)
print(json.dumps(checked, sort_keys=True, indent=2))
