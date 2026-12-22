"""Recount archived receipts and replay two stored timeout certificates. Run from repo root."""
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path("experiments/results")


def read(pattern):
    f, = R.glob(pattern)
    return json.loads(f.read_bytes())


def controls(copies):
    """Count complete positive/negative transcripts, then remove repeated source swaps."""
    pairs, intact, errors = Counter(), set(), Counter()
    accepted = {"cert": "ACCEPT\n", "model": "None\n"}
    rejected = {"cert": "REJECT: cnf hash mismatch\n", "model": "cnf hash mismatch\n"}
    assert len({c["copy"] for c in copies}) == len(copies) == 16
    for copy in copies:
        if not copy["check_completed"]:
            assert not copy["negatives"]
            errors["wrapper"] += 1
            continue
        assert len(copy["positives"]) == 4 and len(copy["negatives"]) == 15
        good = {(p["kind"], p["witness"]) for p in copy["positives"]
                if p["rc"] == 0 and not p["stderr"] and p["stdout"] == accepted[p["kind"]]}
        for n in copy["negatives"]:
            assert n["h22_11_counted_ok"]
            kind, witness = n["kind"], n["witness"]
            err = n["stderr"]
            if n["rc"] == 1 and not err and n["stdout"] == rejected[kind]:
                assert n["role"] == "swapped source" and n["verdict"] == "reject"
                assert (kind, witness) in good and n["source_from"] != witness
                key = kind, witness, n["source_from"]
                pairs[key] += 1
                if copy["copy"] == "full copy":
                    intact.add(key)
            else:
                assert n["verdict"] == "unknown" and not n["stdout"] and err
                if copy["copy"] == "full copy":
                    assert n["role"] == "omitted proof" and ".rup" in err
                    errors["missing_proof"] += 1
                else:
                    assert "No module named" in err or "verify_certificate_v11.py'" in err
                    errors["unavailable"] += 1
    assert errors == dict(wrapper=6, missing_proof=3, unavailable=111)
    assert set(pairs) == intact
    assert Counter((k[0], count) for k, count in pairs.items()) == {("cert", 1): 9, ("model", 9): 3}
    return dict(explicit=sum(pairs.values()), distinct=len(pairs), errors=errors,
                swaps=[dict(kind=k, witness=w, replacement=r, occurrences=count)
                       for (k, w, r), count in sorted(pairs.items())])


def replay(excluded, ids):
    """Only these two source/certificate pairs are new to the inclusive accounting."""
    archive = R / "g22-02-unlinked-successes/leftovers.tar.gz"
    stored = {}
    with tarfile.open(archive) as tar:
        for member in tar:
            assert member.isfile() and member.name not in stored
            body = tar.extractfile(member).read()
            assert sha256(body).hexdigest() == member.name
            stored[member.name] = body
    proofs = {}
    for row in excluded:
        h = row["source"]
        assert row["stage"] == "excluded: timeout only" and row["label"] == "UNSAT"
        refs = row["refs"]
        assert all(r["timeout"] and r["run"] == "AJ11" and r["roles"]["cnf"] == h for r in refs)
        cert, = {r["roles"]["cert.json"] for r in refs}
        assert json.loads(stored[cert])["cnf_sha256"] == h
        proofs[ids[h]] = dict(source=h, certificate=cert, receipts=sorted(r["call"] for r in refs))
    assert {i: len(p["receipts"]) for i, p in proofs.items()} == {"02498": 3, "02902": 1}
    for i, proof in proofs.items():
        results = []
        for j, other in proofs.items():
            for version in ("v4", "v11"):
                verifier = Path(f"verifier/verify_certificate_{version}.py").resolve()
                with tempfile.TemporaryDirectory() as tmp:
                    (Path(tmp) / "w.cnf").write_bytes(stored[other["source"]])
                    cert = Path(tmp) / "w.cert.json"
                    cert.write_bytes(stored[proof["certificate"]])
                    p = subprocess.run([sys.executable, "-I", str(verifier), str(cert)], cwd=tmp,
                                       text=True, capture_output=True, timeout=120)
                assert p.returncode == int(i != j) and not p.stderr
                last = p.stdout.splitlines()[-1]
                if version == "v4":
                    assert json.loads(last) == {"total": 1, "failed": int(i != j)}
                else:
                    assert last == ("ACCEPT" if i == j else "REJECT: cnf hash mismatch")
                results.append(dict(input=j, verifier=version, exit=p.returncode, response=last))
        proof["checks"] = results
    return proofs


def coverage():
    records = (R / "x251-php-table/w6/run.jsonl").read_text().splitlines()
    w6 = {r["bytes_sha256"]: r for r in map(json.loads, records)}
    ids = {h: r["id"] for h, r in w6.items()}
    assert len(w6) == len(set(ids.values())) == len(records) == 3500
    misses = {h for h, r in w6.items() if r["v7k17"]["result"] == "timeout"}
    indexed = read("i22-05-*/index.json")["rows"]
    completed = {r["source"]: r["label"] for r in indexed if type(r["stage"]) is int}
    excluded = [r for r in indexed if type(r["stage"]) is not int]
    assert len(completed) == 305 and len(excluded) == 2
    for trial in read("k22-04-*/index.json")["trials"]:
        if trial["completed"]:
            assert trial["witness_sha256"]
            h = trial["original_sha256"]
            assert completed.setdefault(h, trial["label"]) == trial["label"]
    assert len(completed) == 310
    proofs = replay(excluded, ids)
    extra = {p["source"]: "UNSAT" for p in proofs.values()}
    assert extra.keys() <= misses and extra.keys().isdisjoint(completed)
    inclusive = completed | extra
    labels = {h: "SAT" if r["truth"] else "UNSAT" for h, r in w6.items()}
    assert all(labels[h] == inclusive[h] for h in w6.keys() & inclusive.keys())

    receipts = read("h22-01-*/ledger.json")["rows"]
    lookup = {(r["source"], r["run"], r["call"]): r for r in receipts}
    assert len(lookup) == len(receipts)
    rows = read("k22-05-*/misses.json")["rows"]
    assert len(rows) == len(misses) == 41 and {r["source"] for r in rows} == misses
    groups, bundles, fits = defaultdict(list), defaultdict(set), set()
    for row in rows:
        h = row["source"]
        assert ids[h] == row["w6_id"] and labels[h] == row["label"]
        for c in row["calls"]:
            times = c["readings"] or {}
            timed = all(times.get(k) is not None for k in ("worker", "checker"))
            fit = (c["completed"] and bool(c["witness"]) and timed and
                   sum(Decimal(str(times[k])) for k in ("worker", "checker")) <= 10)
            assert c["fits"] == fit
            if not fit:
                continue
            key = h, c["run"], c["call"]
            receipt = lookup[key]
            assert h in completed and key not in fits
            assert all(receipt["timing"][k] == times[k] for k in ("worker", "checker"))
            assert receipt["category"] == "none" and receipt["receipt_digests"] in ([], [h])
            assert all(not v["digested_in_receipt"] for v in receipt["roles"].values())
            assert set(receipt["receipt_digests"]).isdisjoint(c["witness"].values())
            assert {k: v["sha256"] for k, v in receipt["roles"].items()} == c["witness"]
            bundles[h].add(tuple(sorted(c["witness"].items())))
            fits.add(key)
        group = ("recorded_fit" if h in bundles else "completed_without_fit" if h in completed
                 else "timeout_only" if h in extra else "no_checked_artifact")
        groups[group].append(h)
    assert len(fits) == 41 and len(bundles) == 12
    assert {ids[h]: len(b) for h, b in bundles.items() if len(b) > 1} == {"02583": 2}
    return dict(completed=Counter(completed.values()), inclusive=Counter(inclusive.values()),
                w6_completed=Counter(labels[h] for h in w6.keys() & completed.keys()),
                w6_inclusive=Counter(labels[h] for h in w6.keys() & inclusive.keys()),
                timeout_replays=proofs, recorded_fit_calls=len(fits), receipt_witness_hashes=0,
                receipt_source_hashes=sum(bool(lookup[key]["receipt_digests"]) for key in fits),
                fitted_witness_sets=sum(map(len, bundles.values())),
                misses={g: dict(ids=sorted(ids[h] for h in keys), counts=Counter(labels[h] for h in keys))
                        for g, keys in groups.items()})


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for this replay.")
    result = dict(coverage=coverage(), controls=controls(read("k22-01-*/verdicts.json")["copies"]))
    print(json.dumps(result, indent=2, sort_keys=True))
