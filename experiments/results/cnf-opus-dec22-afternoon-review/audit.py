"""Verify the stored December 14 W6 records and recount the J22 omission diagnostics."""
from collections import Counter
from decimal import Decimal
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile

R = Path("experiments/results")
D = R / "cnf-opus-dec14-review"
sys.path.insert(0, "verifier")
import verify_certificate_v4
import verify_model


def read(name):
    file, = R.glob(name)
    return json.loads(file.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def ledger(name):
    file, = R.glob(name)
    records = [json.loads(line) for line in file.read_text().splitlines()]
    assert len(records) == len({r["id"] for r in records}) == 3500
    assert len({r["bytes_sha256"] for r in records}) == 3500
    return {r["id"]: r for r in records}


def archive(w6):
    records = read("cnf-opus-dec14-review/w6-audit.json")["selected_replay"]
    assert len(records) == len({r["sha256"] for r in records}) == 6
    with tarfile.open(D / "source-witnesses.tar.gz") as t:
        assert len(t.getnames()) == len(set(t.getnames())) == 15
        bodies = {f.name: t.extractfile(f).read() for f in t if f.isfile()}
    seen, verified = set(), []
    with tempfile.TemporaryDirectory() as td:
        for i, record in enumerate(records):
            sid, h, label = record["id"], record["sha256"], record["truth"]
            src = sid + ".cnf"
            raw = bodies[src]
            assert digest(raw) == h == w6[sid]["bytes_sha256"]
            assert label is w6[sid]["truth"]
            seen.add(src)
            for arm in ("v7", "v7j", "v7k"):
                trial = record[arm]
                if trial["result"] == "timeout":
                    assert trial["answer"] is None and "checked_artifact_sha256" not in trial
                    continue
                assert trial["result"] == "certified" and trial["answer"] is label
                assert "checker_cpu" not in trial
                ext = ".model.json" if label else ".cert.json"
                member = sid + "__" + arm + ext
                data = bodies[member]
                assert digest(data) == trial["checked_artifact_sha256"]
                assert json.loads(data)["cnf_sha256"] == h
                seen.add(member)
                cnf, artifact = Path(td) / "w.cnf", Path(td) / ("w" + ext)
                artifact.write_bytes(data)
                check = verify_model.verify if label else verify_certificate_v4.verify
                cnf.write_bytes(raw)
                ok, reason = check(artifact)
                assert ok, (member, reason)
                other = records[(i + 1) % len(records)]["id"]
                cnf.write_bytes(bodies[other + ".cnf"])
                assert check(artifact) == (False, "cnf hash mismatch")
                verified.append(dict(id=sid, source=h, witness=digest(data), member=member,
                                     label="SAT" if label else "UNSAT", swapped_source=other))
    assert seen == bodies.keys() and len(verified) == 9
    return verified


def coverage():
    w6 = ledger("x251-php-table/w6/run.jsonl")
    old = read("i22-05-*/index.json")["rows"]
    prior = {r["source"]: r["label"] for r in old if isinstance(r["stage"], int)}
    assert len(prior) == 305
    verified = archive(w6)
    extra = {r["source"]: r["label"] for r in verified}
    assert all(prior[h] == extra[h] for h in prior.keys() & extra.keys())
    union = prior | extra
    all_w6 = {r["bytes_sha256"]: "SAT" if r["truth"] else "UNSAT" for r in w6.values()}
    assert all(all_w6[h] == union[h] for h in union.keys() & all_w6.keys())
    misses = {r["bytes_sha256"] for r in w6.values() if r["v7k17"]["result"] == "timeout"}
    evidence = read("h22-03-*/misses.json")["rows"]
    assert len(misses) == len(evidence) == 41 and misses == {r["source"] for r in evidence}
    fits = set()
    for r in evidence:
        for call in r["calls"]:
            if not call["timeout"]:
                a = call["readings"]
                if a["worker"] is not None and a["checker"] is not None:
                    if Decimal(str(a["worker"])) + Decimal(str(a["checker"])) <= 10:
                        fits.add(r["source"])
    def counts(keys):
        return Counter(all_w6[h] for h in keys)
    assert len(union) == 310 and fits <= prior.keys() and len(fits) == 12
    return dict(records=verified, unique_witnesses=len({r["witness"] for r in verified}),
                added=sorted({r["id"] for r in verified if r["source"] not in prior}),
                credited=Counter(union.values()), w6=counts(union.keys() & all_w6.keys()),
                w6_outside=counts(all_w6.keys() - union.keys()),
                x251=dict(serial_fit=counts(fits), checked_without_fit=counts((misses & union.keys()) - fits),
                          outside_selection=counts(misses - union.keys())))


def w6_status():
    cases = read("j22-06-*/changes.json")["inputs"]
    receipts = {}
    for run in ("x255", "x260"):
        first = ledger(run + "-*/w6/run.jsonl")
        for sid, case in cases.items():
            assert first[sid]["bytes_sha256"] == case["sha256"]
            for arm in ("v7k17", "v7k18a"):
                receipts[sid, run.upper(), "first", arm] = first[sid][arm]
        repeats, = R.glob(run + "-*/w6/replay.jsonl")
        for row in map(json.loads, repeats.read_text().splitlines()):
            assert row["id"] in cases
            for arm in ("v7k17", "v7k18a"):
                key = row["id"], run.upper(), "repeat " + str(row["rep"]), arm
                assert key not in receipts
                receipts[key] = row[arm]
    assert len(receipts) == 32
    for sid, case in cases.items():
        for record in case["trials"]:
            raw = receipts.pop((sid, record["ledger"], record["trial"], record["arm"]))
            assert all(record[k] == v for k, v in raw.items())
            assert not raw.keys() & {"check_cpu", "checker_cpu", "verify_cpu", "replay_cpu"}
    assert not receipts
    witnesses = read("j22-06-*/verify.json")["rows"]
    for row in witnesses:
        path, sep, member = row["witness"].partition("!")
        if sep:
            with tarfile.open(path) as t:
                assert t.getnames().count(member) == 1
                data = t.extractfile(member).read()
        else:
            data = Path(path).read_bytes()
        assert row["accepted"] and digest(data) == row["witness_sha256"]
        assert json.loads(data)["cnf_sha256"] == cases[row["input"]]["sha256"]
    return Counter(row["input"] for row in witnesses)


def history_sizes():
    """Verify the two byte counts separately, reading through the gzip trailers."""
    compressed = expanded = parts = 0
    files = read("j22-09-*/parts.json")["rows"]
    for row in files:
        base = row["split_file"]
        paths = sorted(Path(base).parent.glob(Path(base).name + ".part-*"))
        assert len(paths) == row["parts"]
        assert all(str(p) == f"{base}.part-{i:04}" for i, p in enumerate(paths))
        data = b"".join(p.read_bytes() for p in paths)
        assert len(data) == row["joined_bytes"]
        compressed += len(data)
        parts += len(paths)
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            assert stream.peek(16).startswith(b"SQLite format 3\0")
            expanded += sum(len(block) for block in iter(lambda: stream.read(1024 * 1024), b""))
    return dict(compressed=compressed, expanded=expanded, sqlite_headers=len(files), parts=parts)


def diagnostics(data):
    """Use only the concrete responses in these copies. Reject unfamiliar text."""
    copies = data["copies"]
    assert len(copies) == 16 and len({c["copy"] for c in copies}) == 16
    totals, exceptions = Counter(), Counter()
    for c in copies:
        if not c["check_completed"]:
            assert c["check_exit"] != 0 and c["controls"] is None
            totals["aborted"] += 1
            continue
        assert c["check_exit"] == 0 and c["controls_ok_flag"]
        assert len(c["positives"]) == 4 and len(c["controls"]) == 15
        full = c["copy"] == "full copy"
        assert c["all_replayed_flag"] is full
        if not full:
            assert any(r["rc"] != 0 for r in c["positives"])
            totals["incomplete_with_exit_zero"] += 1
        for r in c["controls"]:
            assert r["counted_ok"] and r["rc"] != 0
            err = r["err_tail"]
            if r["last"] in ("REJECT: cnf hash mismatch", "cnf hash mismatch"):
                assert not err and r["rc"] == 1 and r["control"] == "swapped source"
                category = "binding_rejection"
            elif "No module named" in err or "verify_certificate_v11.py'" in err:
                assert not full and not r["last"]
                category = "unavailable"
            else:
                assert "No such file or directory" in err and ".rup" in err
                assert r["control"] == "omitted proof" and not r["last"]
                category = "missing_proof"
            (totals if full else exceptions)[category] += 1
    assert exceptions == {"unavailable": 111, "binding_rejection": 24}
    assert totals == {"binding_rejection": 12, "missing_proof": 3,
                      "aborted": 6, "incomplete_with_exit_zero": 9}
    return dict(full_and_copy_counts=totals, controls_in_incomplete_copies=exceptions)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for this replay.")
    saved = diagnostics(read("j22-10-*/diagnostics.json"))
    if len(sys.argv) > 1:
        assert saved == diagnostics(json.loads(Path(sys.argv[1]).read_bytes()))
    print(json.dumps(dict(archive=coverage(), omissions=saved, w6_witnesses=w6_status(),
                          history_bytes=history_sizes()),
                     indent=2, sort_keys=True))
