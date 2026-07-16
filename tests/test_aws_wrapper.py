import json
import os
import shutil
import subprocess

import boto3
from moto import mock_aws

from orchestrator.aws_wrapper import run

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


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


@mock_aws
def test_wrapper_skips_resource_not_needed_by_requested_pipeline(tmp_path):
    # A synthetic repo with one resource entry required_by a script that ISN'T
    # part of the "default" pipeline below. If staging didn't filter by the
    # requested pipeline's actual scripts, this run would fail fast on the
    # missing S3 object, since it's never uploaded here.
    repo = tmp_path / "repo"
    (repo / "scripts" / "default").mkdir(parents=True)
    (repo / "pipelines").mkdir()
    (repo / "resources").mkdir()

    (repo / "scripts" / "default" / "noop.py").write_text(
        "import argparse, json\n"
        "ap = argparse.ArgumentParser()\n"
        "for a in ('--input','--resources','--params','--log'):\n"
        "    ap.add_argument(a, required=True)\n"
        "args = ap.parse_args()\n"
        "json.dump({'step':'noop.py','verdict':'pass','metrics':{},'messages':[],'artifacts':[]},"
        " open(args.log,'w'))\n"
    )
    shutil.copyfile(
        os.path.join(REPO, "scripts", "default", "qc_report.py"),
        repo / "scripts" / "default" / "qc_report.py",
    )
    (repo / "pipelines" / "default.yaml").write_text(
        "name: default\nenvironment: default\nsteps:\n"
        "  - id: 1\n    script: default/noop.py\n    on_fail: flag\n"
        "  - id: 2\n    script: default/qc_report.py\n    on_fail: flag\n"
    )
    (repo / "resources" / "default.yaml").write_text(
        "files:\n"
        "  - key: only_for_other_pipeline.txt\n"
        "    bucket: refs\n"
        "    required_by: [other/needs_ref.py]\n"
    )
    shutil.copytree(os.path.join(REPO, "orchestrator"), repo / "orchestrator")

    _git(repo, "init")
    _git(repo, "config", "user.email", "t@t.co")
    _git(repo, "config", "user.name", "t")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "x")
    sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                         check=True, capture_output=True, text=True).stdout.strip()

    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="data")
    client.create_bucket(Bucket="refs")
    client.put_object(Bucket="data", Key="in/gwas.tsv", Body=b"CHR\tPOS\n1\t1\n")

    code = run(
        input_s3_uri="s3://data/in/gwas.tsv",
        output_s3_prefix="s3://data/out/run1",
        pipeline="default",
        params_json="{}",
        repo_url=str(repo),
        repo_commit=sha,
        work_dir=str(tmp_path / "work"),
        s3_client=client,
    )
    assert code == 0
