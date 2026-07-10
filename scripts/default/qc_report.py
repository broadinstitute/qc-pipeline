import argparse
import json
import os

from orchestrator.report import build_report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--resources", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--step-logs", required=True)
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()

    step_logs = []
    with open(args.step_logs) as f:
        for line in f:
            line = line.strip()
            if line:
                step_logs.append(json.loads(line))

    os.makedirs(args.output_dir, exist_ok=True)
    with open(os.path.join(args.output_dir, "qc_report.html"), "w") as f:
        f.write(build_report(step_logs))

    log = {
        "step": "qc_report.py",
        "verdict": "pass",
        "metrics": {"steps_reported": len(step_logs)},
        "messages": [],
        "artifacts": [{"type": "report", "path": "qc_report.html", "label": "QC Report"}],
    }
    with open(args.log, "w") as f:
        json.dump(log, f)


if __name__ == "__main__":
    main()
