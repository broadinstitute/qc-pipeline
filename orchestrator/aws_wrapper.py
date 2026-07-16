import argparse
import os
import subprocess
import sys
import tempfile

from orchestrator.s3io import parse_s3_uri, download_object, upload_file
from orchestrator.repo_fetch import fetch_repo_at_commit
from orchestrator.resources import stage_resources
from orchestrator.manifest import resolve_pipeline

OUTPUT_FILES = ("gwas_filtered.tsv", "qc_report.html", "result.json")


def run(input_s3_uri, output_s3_prefix, pipeline, params_json,
        repo_url, repo_commit, work_dir, s3_client=None):
    os.makedirs(work_dir, exist_ok=True)
    repo_dir = os.path.join(work_dir, "repo")
    fetch_repo_at_commit(repo_url, repo_commit, repo_dir)

    in_bucket, in_key = parse_s3_uri(input_s3_uri)
    input_path = os.path.join(work_dir, "input.tsv")
    download_object(in_bucket, in_key, input_path, client=s3_client)

    pipeline_obj = resolve_pipeline(pipeline, os.path.join(repo_dir, "pipelines"))
    needed_scripts = {step.script for step in pipeline_obj.steps}

    res_manifest = os.path.join(repo_dir, "resources", "default.yaml")
    if os.path.exists(res_manifest):
        stage_resources(
            res_manifest, os.path.join(repo_dir, "resources"),
            needed_scripts, client=s3_client,
        )

    params_path = os.path.join(work_dir, "params.json")
    with open(params_path, "w") as f:
        f.write(params_json)

    out_dir = os.path.join(work_dir, "out")
    env = dict(os.environ)
    env["PYTHONPATH"] = repo_dir + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run(
        [sys.executable, "-m", "orchestrator.run_pipeline",
         "--input", input_path, "--repo-dir", repo_dir,
         "--params", params_path, "--pipeline", pipeline, "--output-dir", out_dir],
        cwd=repo_dir, env=env,
    )

    out_bucket, out_key_prefix = parse_s3_uri(output_s3_prefix)
    out_key_prefix = out_key_prefix.rstrip("/")
    for name in OUTPUT_FILES:
        local = os.path.join(out_dir, name)
        if os.path.exists(local):
            upload_file(local, out_bucket, f"{out_key_prefix}/{name}", client=s3_client)

    return proc.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-s3-uri", required=True)
    ap.add_argument("--output-s3-prefix", required=True)
    ap.add_argument("--pipeline", required=True)
    ap.add_argument("--params-json", required=True)
    ap.add_argument("--repo-url", required=True)
    ap.add_argument("--repo-commit", required=True)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as work_dir:
        code = run(
            input_s3_uri=args.input_s3_uri,
            output_s3_prefix=args.output_s3_prefix,
            pipeline=args.pipeline,
            params_json=args.params_json,
            repo_url=args.repo_url,
            repo_commit=args.repo_commit,
            work_dir=work_dir,
        )
    sys.exit(code)


if __name__ == "__main__":
    main()
