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


@docker
def test_docker_nick_test_image_runs_plink2(tmp_path):
    image = "qc-pipeline-nick_test:test"
    build = subprocess.run(
        ["docker", "build", "-f", "docker/nick_test/Dockerfile", "-t", image, "."],
        cwd=REPO, capture_output=True, text=True,
    )
    assert build.returncode == 0, build.stderr

    version = subprocess.run(
        ["docker", "run", "--rm", "--entrypoint", "plink2", image, "--version"],
        capture_output=True, text=True,
    )
    assert version.returncode == 0, version.stderr
    assert "PLINK v2" in version.stdout

    # Simulates the platform having already staged resources/default.yaml's
    # files from S3, since run_pipeline itself (unlike aws_wrapper) does no staging.
    staged_resources = tmp_path / "staged_resources"
    staged_resources.mkdir()
    shutil.copyfile(
        os.path.join(REPO, "fixtures", "nick_test_ref.txt"),
        staged_resources / "nick_test_ref.txt",
    )

    out = tmp_path / "out"
    out.mkdir()
    run = subprocess.run(
        [
            "docker", "run", "--rm",
            "--entrypoint", "python",
            "-v", f"{REPO}:/src:ro",
            "-v", f"{staged_resources}:/src/resources:ro",
            "-v", f"{out}:/out",
            image,
            "-m", "orchestrator.run_pipeline",
            "--input", "/src/fixtures/sample_gwas.tsv",
            "--repo-dir", "/src",
            "--params", "/src/fixtures/params.json",
            "--pipeline", "nick_test",
            "--output-dir", "/out",
        ],
        capture_output=True, text=True,
    )
    assert run.returncode == 0, run.stderr

    result = json.loads((out / "result.json").read_text())
    assert result["status"] == "completed"
    assert [s["step"] for s in result["steps"]] == [
        "script_1.py", "script_2.py", "script_3.py", "qc_report.py",
    ]
    script_2_log = result["steps"][1]
    assert script_2_log["metrics"]["nick_test_ref_bytes"] == len(
        open(os.path.join(REPO, "fixtures", "nick_test_ref.txt"), "rb").read()
    )
    script_3_log = result["steps"][2]
    assert "PLINK v2" in script_3_log["messages"][1]
