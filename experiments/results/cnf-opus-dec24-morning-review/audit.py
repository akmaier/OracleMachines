"""Verify the archived Q24 evidence from the repository root. No solver or scratch files."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions for the review")

R = Path("experiments/results")
V = Path("verifier").resolve()


def read(path):
    return json.loads((R / path).read_bytes())


def fetch(path, wanted=None):
    files = {}
    with tarfile.open(R / path) as t:
        for member in t:
            if wanted is not None and member.name not in wanted:
                continue
            assert member.isfile() and member.name not in files
            body = t.extractfile(member).read()
            assert sha256(body).hexdigest() == member.name
            files[member.name] = body
    if wanted is not None:
        assert files.keys() == wanted
    return files


def verify(cnf, body, role, proof=None):
    checker = "verify_model.py" if role == "model.json" else "verify_certificate_v11.py"
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        (d / "w.cnf").write_bytes(cnf)
        (d / ("w." + role)).write_bytes(body)
        if proof is not None:
            filename = json.loads(body)["proof"]
            assert Path(filename).name == filename and filename.endswith(".rup")
            (d / filename).write_bytes(proof)
        p = subprocess.run([sys.executable, "-I", str(V / checker), "w." + role],
                           cwd=d, capture_output=True, text=True, timeout=600, check=True)
        if role == "model.json":
            assert json.loads(p.stdout.splitlines()[0])["verified"] is True
        else:
            assert p.stdout.strip().splitlines()[-1] == "ACCEPT"


def log_and_archive():
    # Resolve all inputs from the logged witness digest before reading any index.
    log = read("k20-21-r1908-fresh/run.json")["rows"]
    files = fetch("e21-01-timer-deposit/k20-21.tar.gz")
    rows = []
    for pos, r in enumerate(log):
        h = r["witness_sha256"]
        witness = json.loads(files[h])
        source = witness["cnf_sha256"]
        assert source in files and source.startswith(r["name"]) and source not in json.dumps(r)
        model = r["replay"] == "model:ok"
        assert model == r["truth"] and r["result"] == "certified"
        tag = f"{r['name']}_{r['run']}"
        if model:
            verify(files[source], files[h], "model.json")
        else:
            assert r["replay"] == "cert:ok" and witness["proof"] == tag + ".rup"
        rows.append(dict(position=pos, tag=tag, source=source, witness=h, needs_proof=not model))
    assert len({r["tag"] for r in rows}) == len(rows) == 12
    models = [r for r in rows if not r["needs_proof"]]
    assert len(models) == 6 and len({r["witness"] for r in models}) == 2

    return rows, files, log


def check_proofs(rows, files, log):
    # Only the second pass uses the later deposit's filename-to-proof mapping.
    deposit = {r["tag"]: r for r in read("e21-01-timer-deposit/index.json")["k20_21"]}
    for r in rows:
        rec = deposit[r["tag"]]
        assert rec["original_sha256"] == r["source"] and rec["recorded_witness_sha256"] == r["witness"]
        if r["needs_proof"]:
            digest = rec["files"]["rup"]["sha256"]
            assert digest.encode() not in files[r["witness"]] and digest not in json.dumps(log)
            verify(files[r["source"]], files[r["witness"]], "cert.json", files[digest])
            r["later_proof"] = digest
    assert len({r["later_proof"] for r in rows if r["needs_proof"]}) == 2


def aj11():
    index = read("i22-05-aggregate-index/index.json")["rows"]
    checked = {}
    for r in index:
        if r["w6_id"] not in ("02498", "02902"):
            continue
        assert all(x["timeout"] for x in r["refs"])
        cert_digest, = {x["roles"]["cert.json"] for x in r["refs"]}
        data = fetch("g22-02-unlinked-successes/leftovers.tar.gz", {r["source"], cert_digest})
        verify(data[r["source"]], data[cert_digest], "cert.json")
        checked[r["w6_id"]] = dict(source=r["source"], certificate=cert_digest, references=len(r["refs"]))
    assert len(checked) == 2
    return checked


def as9():
    trace = read("q24-01-as9-trace/trace.json")
    man = read("as9-futoshiki-large/manifest.json")
    log = read("t19-15-23/run.json")["T19-15"]
    assert len(man) == len(trace["entries"]) == 12 and len(log) == len(trace["calls"]) == 72
    identifiers = set()
    for i, (row, call) in enumerate(zip(log, trace["calls"])):
        entry = man[i // 6]
        assert all(entry[k] == row[k] for k in ("n", "k", "kind", "truth"))
        assert entry["sha256"] == trace["entries"][i // 6]["full_digest"]
        assert call["tag"] == f"{entry['name']}_{row['pair']}_{row['arm']}"
        assert call["result"] == row["result"]
        identifiers.update((entry["name"], entry["sha256"], entry["canonical_sha256"], call["tag"]))
    indexes = []
    for path, meta in trace["summary"]["searched"].items():
        body = (R / path).read_bytes()
        assert sha256(body).hexdigest().startswith(meta["sha256"])
        if meta["group"] == "named index":
            assert not any(token.encode() in body for token in identifiers)
            indexes.append(path)
    assert len(indexes) == 10
    return dict(result_counts=Counter(r["result"] for r in log), indexes_without_identifiers=indexes)


if __name__ == "__main__":
    calls, archive, logs = log_and_archive()
    if sys.argv[1:] == ["--log-only"]:
        print(json.dumps(calls, indent=2, sort_keys=True))
        sys.exit(0)
    assert len(sys.argv) == 1
    check_proofs(calls, archive, logs)
    print(json.dumps(dict(reviewed="e059025fc", k20_21=calls, aj11=aj11(), as9=as9()), indent=2, sort_keys=True))
