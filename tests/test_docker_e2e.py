import json
import os
import shutil
import subprocess

import pytest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMAGE = "qc-pipeline-default:test"

docker = pytest.mark.skipif(
    shutil.which("docker") is None, reason="docker not available"
)


@docker
def test_docker_image_runs_pipeline_end_to_end(tmp_path):
    build = subprocess.run(
        ["docker", "build", "-f", "docker/default/Dockerfile", "-t", IMAGE, "."],
        cwd=REPO, capture_output=True, text=True,
    )
    assert build.returncode == 0, build.stderr

    out = tmp_path / "out"
    out.mkdir()
    run = subprocess.run(
        [
            "docker", "run", "--rm",
            "--entrypoint", "python",
            "-v", f"{REPO}:/src:ro",
            "-v", f"{out}:/out",
            IMAGE,
            "-m", "orchestrator.run_pipeline",
            "--input", "/src/fixtures/sample_gwas.tsv",
            "--repo-dir", "/src",
            "--params", "/src/fixtures/params.json",
            "--pipeline", "default",
            "--output-dir", "/out",
        ],
        capture_output=True, text=True,
    )
    assert run.returncode == 0, run.stderr

    filtered = (out / "gwas_filtered.tsv").read_text().strip().splitlines()
    assert len(filtered) == 4
    assert (out / "qc_report.html").exists()
    result = json.loads((out / "result.json").read_text())
    assert result["status"] == "completed"
    assert result["overall_verdict"] == "warn"
