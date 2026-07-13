import boto3
import pytest
from moto import mock_aws

from orchestrator.resources import stage_resources


def _write_manifest(path, files):
    lines = ["files:"]
    for f in files:
        lines.append(f"  - key: {f['key']}")
        lines.append(f"    bucket: {f['bucket']}")
    path.write_text("\n".join(lines) + "\n")


@mock_aws
def test_stage_downloads_listed_files(tmp_path):
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="refs")
    client.put_object(Bucket="refs", Key="GRCh38.fa", Body=b">chr1\nACGT\n")
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [{"key": "GRCh38.fa", "bucket": "refs"}])
    dest = tmp_path / "res"
    staged = stage_resources(str(manifest), str(dest), client=client)
    assert (dest / "GRCh38.fa").read_bytes() == b">chr1\nACGT\n"
    assert staged == [str(dest / "GRCh38.fa")]


@mock_aws
def test_stage_fails_fast_on_missing_ref(tmp_path):
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="refs")
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [{"key": "missing.vcf", "bucket": "refs"}])
    with pytest.raises(FileNotFoundError):
        stage_resources(str(manifest), str(tmp_path / "res"), client=client)


@mock_aws
def test_stage_empty_manifest_is_noop(tmp_path):
    manifest = tmp_path / "resources.yaml"
    manifest.write_text("files: []\n")
    assert stage_resources(str(manifest), str(tmp_path / "res")) == []


import boto3
from botocore.exceptions import ClientError
from unittest.mock import patch


@mock_aws
def test_stage_reraises_non_missing_errors(tmp_path):
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [{"key": "x.fa", "bucket": "refs"}])
    boto3.client("s3", region_name="us-east-1").create_bucket(Bucket="refs")

    denied = ClientError({"Error": {"Code": "AccessDenied", "Message": "no"}}, "GetObject")
    with patch("orchestrator.resources.download_object", side_effect=denied):
        try:
            stage_resources(str(manifest), str(tmp_path / "res"))
            assert False, "should have re-raised the AccessDenied error"
        except FileNotFoundError:
            assert False, "AccessDenied must NOT be mislabeled as FileNotFoundError"
        except ClientError as e:
            assert e.response["Error"]["Code"] == "AccessDenied"
