import json
import os
import subprocess

import boto3
from moto import mock_aws

from orchestrator.aws_wrapper import run

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


@mock_aws
def test_wrapper_round_trip(tmp_path):
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="data")
    # input GWAS file: 5 rows, 2 invalid (matches the Plan A fixture semantics)
    client.put_object(
        Bucket="data", Key="in/gwas.tsv",
        Body=(b"CHR\tPOS\tPVALUE\tEAF\n1\t1000\t0.5\t0.3\n1\t2000\t0.02\t0.6\n"
              b"2\t3000\t1.5\t0.4\n2\t4000\t0.01\t1.2\n3\t5000\t0.001\t0.5\n"),
    )
    params = json.dumps({"column_mapping": {"pvalue": "PVALUE", "effect_allele_freq": "EAF"}})

    # Clone source = the current repo HEAD (a real local git repo).
    sha = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"],
                         check=True, capture_output=True, text=True).stdout.strip()

    code = run(
        input_s3_uri="s3://data/in/gwas.tsv",
        output_s3_prefix="s3://data/out/run1",
        pipeline="default",
        params_json=params,
        repo_url=REPO,
        repo_commit=sha,
        work_dir=str(tmp_path / "work"),
        s3_client=client,
    )
    assert code == 0

    def body(key):
        return client.get_object(Bucket="data", Key=key)["Body"].read().decode()

    filtered = body("out/run1/gwas_filtered.tsv").strip().splitlines()
    assert len(filtered) == 4  # header + 3 kept
    assert "<html" in body("out/run1/qc_report.html").lower()
    result = json.loads(body("out/run1/result.json"))
    assert result["status"] == "completed"
    assert result["overall_verdict"] == "warn"
