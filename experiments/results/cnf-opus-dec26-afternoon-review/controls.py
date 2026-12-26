"""Run the noon copy edits and a separate change-log review against the released reader."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import io
import json
import runpy
import shutil
import subprocess
import sys

assert __debug__
root = Path("experiments/results")
noon = root / "cnf-opus-dec26-noon-review"
with redirect_stdout(io.StringIO()) as out:
    previous = runpy.run_path(str(noon / "controls.py"))
assert out.getvalue().encode() == (noon / "controls.json").read_bytes()
source, hashes = previous["source"], previous["hashes"]
reader = "experiments.claude_j26_07_check_tables"
original = hashes(source)
assert original == previous["original"]


def check(directory):
    before = hashes(directory)
    run = subprocess.run([sys.executable, "-B", "-m", reader, "--tables", str(directory)],
                         capture_output=True, text=True)
    assert hashes(directory) == before and not run.stderr
    assert run.returncode in (0, 1)
    lines = run.stdout.splitlines()
    return dict(exit=run.returncode, result=lines[-1], notes=sum(x.startswith("note: known") for x in lines),
                failures=[x.split(":")[0] for x in lines if "failure(s)" in x])


def copy_edit(directory, case):
    path = directory / "changes.csv"
    manifest = directory / "tables.json"
    data = json.loads(manifest.read_bytes())
    with path.open(newline="") as f:
        names, *rows = csv.reader(f, strict=True)
    if case == "remove input digest":
        del data["inputs"]["h26-04-union-by-log/union.json"]
    elif case == "remove output digest":
        del data["files"]["changes.csv"]
    elif case == "change task label":
        data["task"] = "H26-08"
    elif case == "shift one count between fields":
        by_field = data["changes"]["by_field"]
        by_field["h26-08-coverage-table/coverage.csv comparison_observation"] -= 1
        by_field["h26-08-coverage-table/coverage.csv timing_missing"] += 1
    elif case == "swap two source explanations":
        assert rows[0][-1] != rows[-1][-1]
        rows[0][-1], rows[-1][-1] = rows[-1][-1], rows[0][-1]
    elif case == "stale output digest":
        data["files"]["changes.csv"] = "0" * 64
    elif case == "replace one corrected value":
        target, = [r for r in rows if r[2] == "rows.total"]
        assert target[4] == "480"
        target[4] = "481"
    elif case == "complete all six omissions":
        with (root / "j26-06-change-log/differences.csv").open(newline="") as f:
            for r in csv.DictReader(f):
                if r["logged"] == "no":
                    rows.append([r[k] for k in ("table", "key", "field", "frozen", "corrected_or_rebuilt")]
                                + ["J26-06 reconciliation of r1901 and T19-15"])
        assert len(rows) == 23
        data["changes"] = dict(total=len(rows), by_source=Counter(r[-1] for r in rows),
                               by_field=Counter(r[0] + " " + r[2] for r in rows))
    else:
        raise ValueError(case)
    if case in ("swap two source explanations", "replace one corrected value", "complete all six omissions"):
        with path.open("w", newline="") as f:
            csv.writer(f).writerows([names, *rows])
        data["files"][path.name] = sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(data, sort_keys=True, indent=1) + "\n")


noon_runs = {}
for name, filename, field, value in previous["cases"]:
    with TemporaryDirectory() as temp:
        copy = Path(temp) / "tables"
        shutil.copytree(source, copy)
        if filename:
            previous["edit"](copy, filename, field, value)
        result = check(copy)
        assert result["exit"] == int(filename is not None)
        noon_runs[name] = dict(result, prior=previous["results"][name]["exit"])

change_runs = {}
for name in ("complete all six omissions", "stale output digest", "replace one corrected value",
             "remove input digest", "remove output digest", "change task label",
             "shift one count between fields", "swap two source explanations"):
    with TemporaryDirectory() as temp:
        copy = Path(temp) / "tables"
        shutil.copytree(source, copy)
        copy_edit(copy, name)
        change_runs[name] = check(copy)
assert hashes(source) == original
print(json.dumps(dict(command=reader, noon=noon_runs, change_log=change_runs), indent=2, sort_keys=True))
