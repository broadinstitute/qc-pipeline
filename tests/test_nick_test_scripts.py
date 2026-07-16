import json
import os
import shutil
import subprocess
import sys

import boto3
import pytest
from moto import mock_aws

from orchestrator.resources import stage_resources

REPO = os.path.join(os.path.dirname(__file__), "..")
GROUP = os.path.join(REPO, "scripts", "nick_test")
FIXTURES = os.path.join(REPO, "fixtures")

needs_plink2 = pytest.mark.skipif(
    shutil.which("plink2") is None,
    reason="plink2 not on PATH (only baked into the nick_test docker image)",
)


def _run_script(n, tmp_path, resources_dir=None):
    working = tmp_path / "working.tsv"
    shutil.copyfile(os.path.join(FIXTURES, "sample_gwas.tsv"), working)
    log = tmp_path / "step.json"

    result = subprocess.run(
        [
            sys.executable, os.path.join(GROUP, f"script_{n}.py"),
            "--input", str(working),
            "--resources", resources_dir or os.path.join(REPO, "resources"),
            "--params", os.path.join(FIXTURES, "params.json"),
            "--log", str(log),
        ],
        capture_output=True, text=True,
    )
    return working, log, result


def test_script_1_prints_and_logs(tmp_path):
    working, log, result = _run_script(1, tmp_path)
    original = os.path.join(FIXTURES, "sample_gwas.tsv")
    assert result.returncode == 0, result.stderr

    assert "Started script 1" in result.stdout
    assert "Finished script 1" in result.stdout
    assert str(working) in result.stdout
    assert os.path.join(REPO, "resources") in result.stdout
    assert os.path.join(FIXTURES, "params.json") in result.stdout
    assert str(log) in result.stdout

    # a dummy validation step must leave the working file untouched
    assert working.read_text() == open(original).read()

    entry = json.loads(log.read_text())
    assert entry["step"] == "script_1.py"
    assert entry["verdict"] == "pass"
    assert entry["messages"] == ["Started script 1", "Finished script 1"]


@mock_aws
def test_script_2_reads_staged_resource(tmp_path):
    # Simulates the platform's real staging step (orchestrator.resources.stage_resources)
    # against a fake S3, per resources/default.yaml, with no real AWS needed.
    ref_bytes = open(os.path.join(FIXTURES, "nick_test_ref.txt"), "rb").read()
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="qc-resource-files")
    client.put_object(Bucket="qc-resource-files", Key="nick_test_ref.txt", Body=ref_bytes)

    resources_dir = tmp_path / "resources"
    stage_resources(
        os.path.join(REPO, "resources", "default.yaml"), str(resources_dir),
        {"nick_test/script_2.py"}, client=client,
    )

    working, log, result = _run_script(2, tmp_path, resources_dir=str(resources_dir))
    assert result.returncode == 0, result.stderr

    assert "Started script 2" in result.stdout
    assert "Finished script 2" in result.stdout
    assert f"nick_test_ref.txt size: {len(ref_bytes)} bytes" in result.stdout

    entry = json.loads(log.read_text())
    assert entry["step"] == "script_2.py"
    assert entry["verdict"] == "pass"
    assert entry["metrics"]["nick_test_ref_bytes"] == len(ref_bytes)


@needs_plink2
def test_script_3_calls_plink2(tmp_path):
    working, log, result = _run_script(3, tmp_path)
    assert result.returncode == 0, result.stderr

    assert "Started script 3" in result.stdout
    assert "Finished script 3" in result.stdout
    assert "PLINK v2" in result.stdout

    entry = json.loads(log.read_text())
    assert entry["step"] == "script_3.py"
    assert entry["verdict"] == "pass"
    assert entry["messages"][0] == "Started script 3"
    assert entry["messages"][-1] == "Finished script 3"
    assert "PLINK v2" in entry["messages"][1]
