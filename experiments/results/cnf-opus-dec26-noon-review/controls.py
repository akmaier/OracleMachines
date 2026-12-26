"""Replay the released I26-08 reader on copies, with one edit per case."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import shutil
import subprocess
import sys

assert __debug__
source = Path("experiments/results/i26-07-corrected-tables")
reader = "experiments.claude_i26_08_check_tables"


def hashes(directory):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in directory.iterdir() if p.is_file()}


def check(directory):
    before = hashes(directory)
    run = subprocess.run([sys.executable, "-B", "-m", reader, "--tables", str(directory)],
                         capture_output=True, text=True)
    assert hashes(directory) == before and not run.stderr
    assert run.returncode in (0, 1)
    return dict(exit=run.returncode, result=run.stdout.splitlines()[-1])


def edit(directory, filename, field, value):
    path = directory / filename
    summary = directory / "tables.json"
    data = json.loads(summary.read_bytes())
    if filename == "tables.json":
        assert data["census"][field] != value
        data["census"][field] = value
    else:
        with path.open(newline="") as f:
            names, *rows = csv.reader(f)
        row = next(r for r in rows if r[0] == "02401") if filename == "coverage.csv" else rows[0]
        if field == "duplicate":
            rows.append(row)
        else:
            assert row[names.index(field)] != value
            row[names.index(field)] = value
        with path.open("w", newline="") as f:
            csv.writer(f).writerows([names, *rows])
        # Do not let stale file hashes alone give away a changed record.
        data["files"][filename] = sha256(path.read_bytes()).hexdigest()
    summary.write_text(json.dumps(data, sort_keys=True, indent=1) + "\n")


cases = [
    ("unchanged", None, None, None),
    ("false qualification", "coverage.csv", "comparison_qualifies", "True"),
    ("false receipt", "coverage.csv", "check_receipt", "R19-02 02401_p1_v7k23"),
    ("wrong partner", "coverage.csv", "comparison_observation",
     "r19-02-low-load/runs.jsonl line 3 $ v7k25 timeout (printed 10.0 is a placeholder, no time)"),
    ("wrong sum", "coverage.csv", "timing_clock_plus_checker", "14.902"),
    ("wrong source ID", "coverage.csv", "id", "02807"),
    ("duplicate position", "positions.csv", "duplicate", None),
    ("duplicate outside", "outside_312.csv", "duplicate", None),
    ("duplicate unresolved", "unresolved.csv", "duplicate", None),
    ("swapped population count", "tables.json", "fit_on_checked", 342),
]
original = hashes(source)
results = {}
for name, filename, field, value in cases:
    with TemporaryDirectory() as temp:
        copy = Path(temp) / "tables"
        shutil.copytree(source, copy)
        if filename:
            edit(copy, filename, field, value)
        results[name] = check(copy)
assert original == hashes(source)
assert results["unchanged"]["exit"] == 0
assert all(results[k]["exit"] == 1 for k in ("false qualification", "false receipt"))
print(json.dumps(dict(reader=reader, controls=results, original=original), indent=2, sort_keys=True))
