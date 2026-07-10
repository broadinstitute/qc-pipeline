import argparse
import json
import os
import shutil
import subprocess
import sys

from orchestrator.manifest import resolve_pipeline
from orchestrator.report import aggregate_verdict


def run_pipeline(input_path, repo_dir, params_path, pipeline_name, out_dir):
    pipelines_dir = os.path.join(repo_dir, "pipelines")
    scripts_dir = os.path.join(repo_dir, "scripts")
    resources_dir = os.path.join(repo_dir, "resources")

    pipeline = resolve_pipeline(pipeline_name, pipelines_dir)

    os.makedirs(out_dir, exist_ok=True)
    logs_dir = os.path.join(out_dir, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    working = os.path.join(out_dir, "working.tsv")
    shutil.copyfile(input_path, working)

    step_logs = []
    verdict_logs = []
    step_logs_jsonl = os.path.join(out_dir, "step_logs.jsonl")
    blocked = False
    crashed = False

    env = dict(os.environ)
    env["PYTHONPATH"] = repo_dir + os.pathsep + env.get("PYTHONPATH", "")

    for step in pipeline.steps:
        script_path = os.path.join(scripts_dir, step.script)
        log_path = os.path.join(logs_dir, f"step_{step.id}.json")
        cmd = [
            sys.executable, script_path,
            "--input", working,
            "--resources", resources_dir,
            "--params", params_path,
            "--log", log_path,
        ]
        if os.path.basename(step.script) == "qc_report.py":
            cmd += ["--step-logs", step_logs_jsonl, "--output-dir", out_dir]

        result = subprocess.run(cmd, cwd=repo_dir, env=env)
        if result.returncode != 0:
            crashed = True
            break

        with open(log_path) as f:
            log = json.load(f)
        step_logs.append(log)
        if step.on_fail != "continue":
            verdict_logs.append(log)
        with open(step_logs_jsonl, "a") as f:
            f.write(json.dumps(log) + "\n")

        if log.get("verdict") == "fail" and step.on_fail == "block":
            blocked = True
            break

    shutil.copyfile(working, os.path.join(out_dir, "gwas_filtered.tsv"))
    failed = blocked or crashed
    report_path = os.path.join(out_dir, "qc_report.html")
    result_doc = {
        "status": "failed" if failed else "completed",
        "overall_verdict": "fail" if failed else aggregate_verdict(verdict_logs),
        "steps": step_logs,
        "outputs": {
            "gwas_filtered": "gwas_filtered.tsv",
            "qc_report": "qc_report.html" if os.path.exists(report_path) else None,
        },
    }
    with open(os.path.join(out_dir, "result.json"), "w") as f:
        json.dump(result_doc, f, indent=2)

    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--repo-dir", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--pipeline", required=True)
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()
    sys.exit(
        run_pipeline(args.input, args.repo_dir, args.params, args.pipeline, args.output_dir)
    )


if __name__ == "__main__":
    main()
