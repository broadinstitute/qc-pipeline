import json
import os
import shutil
import subprocess
import sys

REPO = os.path.join(os.path.dirname(__file__), "..")
SCRIPT = os.path.join(REPO, "scripts", "default", "row_check.py")
FIXTURES = os.path.join(REPO, "fixtures")


def test_row_check_filters_invalid_rows(tmp_path):
    working = tmp_path / "working.tsv"
    shutil.copyfile(os.path.join(FIXTURES, "sample_gwas.tsv"), working)
    log = tmp_path / "step.json"

    result = subprocess.run(
        [
            sys.executable, SCRIPT,
            "--input", str(working),
            "--resources", os.path.join(REPO, "resources"),
            "--params", os.path.join(FIXTURES, "params.json"),
            "--log", str(log),
        ],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr

    kept = working.read_text().strip().splitlines()
    # header + 3 valid data rows
    assert len(kept) == 4

    entry = json.loads(log.read_text())
    assert entry["step"] == "row_check.py"
    assert entry["verdict"] == "warn"
    assert entry["metrics"]["total_rows"] == 5
    assert entry["metrics"]["errors_found"] == 2
    assert entry["metrics"]["rows_kept"] == 3
