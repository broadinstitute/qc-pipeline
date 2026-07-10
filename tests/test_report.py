import json
import os
import subprocess
import sys

from orchestrator.report import aggregate_verdict, build_report

REPO = os.path.join(os.path.dirname(__file__), "..")
SCRIPT = os.path.join(REPO, "scripts", "default", "qc_report.py")

LOGS = [
    {"step": "row_check.py", "verdict": "warn", "metrics": {"errors_found": 2}, "messages": ["Dropped 2 rows"], "artifacts": []},
    {"step": "other.py", "verdict": "pass", "metrics": {}, "messages": [], "artifacts": []},
]


def test_aggregate_verdict_returns_worst():
    assert aggregate_verdict(LOGS) == "warn"
    assert aggregate_verdict([{"verdict": "pass"}]) == "pass"
    assert aggregate_verdict([{"verdict": "pass"}, {"verdict": "fail"}]) == "fail"


def test_build_report_contains_overall_and_steps():
    html = build_report(LOGS)
    assert "Overall verdict" in html
    assert "warn" in html
    assert "row_check.py" in html
    assert "Dropped 2 rows" in html


def test_qc_report_script_writes_html(tmp_path):
    step_logs = tmp_path / "step_logs.jsonl"
    with open(step_logs, "w") as f:
        for entry in LOGS:
            f.write(json.dumps(entry) + "\n")
    working = tmp_path / "working.tsv"
    working.write_text("CHR\tPOS\n1\t100\n")
    log = tmp_path / "report_step.json"
    out = tmp_path / "out"
    out.mkdir()

    env = dict(os.environ, PYTHONPATH=REPO)
    result = subprocess.run(
        [
            sys.executable, SCRIPT,
            "--input", str(working),
            "--resources", os.path.join(REPO, "resources"),
            "--params", os.path.join(REPO, "fixtures", "params.json"),
            "--log", str(log),
            "--step-logs", str(step_logs),
            "--output-dir", str(out),
        ],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert (out / "qc_report.html").exists()
    entry = json.loads(log.read_text())
    assert entry["step"] == "qc_report.py"
    assert entry["artifacts"][0]["path"] == "qc_report.html"
