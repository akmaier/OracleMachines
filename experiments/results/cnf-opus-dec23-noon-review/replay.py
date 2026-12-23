"""Verify one retained answer per original with a call record. No solver is invoked."""
from collections import Counter
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path("experiments/results")
DEC14 = R / "cnf-opus-dec14-review/source-witnesses.tar.gz"


def read(path):
    return json.loads((R / path).read_bytes())


@lru_cache(None)
def archive(path):
    data = {}
    with tarfile.open(path) as t:
        for m in t:
            assert m.isfile() and m.name not in data
            data[m.name] = t.extractfile(m).read()
    return data


def payload(path):
    file, sep, member = path.partition("!")
    if sep:
        return archive(file)[member]
    raw = Path(file).read_bytes()
    return gzip.decompress(raw) if file.endswith(".gz") else raw


def verify(h, label, bodies, expected, version="v11"):
    role = "model.json" if label == "SAT" else "cert.json"
    hashes = {k: sha256(v).hexdigest() for k, v in bodies.items()}
    assert hashes == expected and hashes["cnf"] == h
    witness = json.loads(bodies[role])
    assert witness["cnf_sha256"] == h
    verifier = "verify_model.py" if role == "model.json" else f"verify_certificate_{version}.py"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "w.cnf").write_bytes(bodies["cnf"])
        name = base / ("w." + role)
        name.write_bytes(bodies[role])
        if isinstance(witness.get("proof"), str):
            proof = witness["proof"]
            assert Path(proof).name == proof and proof.endswith(".rup")
            (base / proof).write_bytes(bodies["rup"])
        else:
            assert "rup" not in bodies
        p = subprocess.run([sys.executable, "-I", str(Path("verifier", verifier).resolve()), str(name)],
                           cwd=tmp, capture_output=True, text=True, timeout=300)
        assert not p.stderr and p.returncode == 0, (h, p.stdout, p.stderr)
        if role == "model.json":
            record, total = map(json.loads, p.stdout.splitlines())
            assert record["verified"] is True and total == {"total": 1, "failed": 0}
        else:
            assert p.stdout.strip() == "ACCEPT", h
    return dict(label=label, verifier=verifier, hashes=hashes)


def main():
    rows = {}
    for r in read("i22-05-aggregate-index/index.json")["rows"]:
        refs = [x for x in r["refs"] if not x["historical"] and len(x["roles"]) > 1]
        if not refs:
            continue
        x = min(refs, key=lambda a: (a["timeout"], a["run"] not in ("K20-21", "K20-22"),
                                     a["run"], a["call"]))
        h = r["source"]
        assert h not in rows
        files = {k: payload(paths[-1]) for k, paths in x["deposits"].items()}
        version = "v13" if x["verifier"].startswith("v13 ") else "v11"
        rows[h] = dict(verify(h, r["label"], files, x["roles"], version),
                       run=x["run"], call=x["call"], timeout=x["timeout"])
    assert len(rows) == 253
    for t in read("k22-04-dec14-index/index.json")["trials"]:
        h = t["original_sha256"]
        if not t["completed"] or h in rows:
            continue
        a = archive(str(DEC14))
        bodies = {"cnf": a[t["id"] + ".cnf"], "model.json": a[t["member"]]}
        rows[h] = dict(verify(h, t["label"], bodies, {"cnf": h, "model.json": t["witness_sha256"]}),
                       run="Dec14", call=t["member"], timeout=False)
    assert len(rows) == 258 and sum(x["timeout"] for x in rows.values()) == 2
    print(json.dumps(dict(records=rows, counts=Counter(x["label"] for x in rows.values())),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main()
