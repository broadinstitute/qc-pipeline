import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws
from unittest.mock import patch

from orchestrator.resources import stage_resources


def _write_manifest(path, files):
    lines = ["files:"]
    for f in files:
        lines.append(f"  - key: {f['key']}")
        lines.append(f"    bucket: {f['bucket']}")
        if f.get("required_by"):
            required_by = ", ".join(f["required_by"])
            lines.append(f"    required_by: [{required_by}]")
    path.write_text("\n".join(lines) + "\n")


@mock_aws
def test_stage_downloads_listed_files(tmp_path):
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="refs")
    client.put_object(Bucket="refs", Key="GRCh38.fa", Body=b">chr1\nACGT\n")
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [{"key": "GRCh38.fa", "bucket": "refs"}])
    dest = tmp_path / "res"
    staged = stage_resources(str(manifest), str(dest), set(), client=client)
    assert (dest / "GRCh38.fa").read_bytes() == b">chr1\nACGT\n"
    assert staged == [str(dest / "GRCh38.fa")]


@mock_aws
def test_stage_fails_fast_on_missing_ref(tmp_path):
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="refs")
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [{"key": "missing.vcf", "bucket": "refs"}])
    with pytest.raises(FileNotFoundError):
        stage_resources(str(manifest), str(tmp_path / "res"), set(), client=client)


@mock_aws
def test_stage_empty_manifest_is_noop(tmp_path):
    manifest = tmp_path / "resources.yaml"
    manifest.write_text("files: []\n")
    assert stage_resources(str(manifest), str(tmp_path / "res"), set()) == []


@mock_aws
def test_stage_reraises_non_missing_errors(tmp_path):
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [{"key": "x.fa", "bucket": "refs"}])
    boto3.client("s3", region_name="us-east-1").create_bucket(Bucket="refs")

    denied = ClientError({"Error": {"Code": "AccessDenied", "Message": "no"}}, "GetObject")
    with patch("orchestrator.resources.download_object", side_effect=denied):
        try:
            stage_resources(str(manifest), str(tmp_path / "res"), set())
            assert False, "should have re-raised the AccessDenied error"
        except FileNotFoundError:
            assert False, "AccessDenied must NOT be mislabeled as FileNotFoundError"
        except ClientError as e:
            assert e.response["Error"]["Code"] == "AccessDenied"


def test_needed_scripts_is_mandatory(tmp_path):
    manifest = tmp_path / "resources.yaml"
    manifest.write_text("files: []\n")
    with pytest.raises(TypeError):
        stage_resources(str(manifest), str(tmp_path / "res"))


@mock_aws
def test_stage_skips_entry_not_needed_by_running_scripts(tmp_path):
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="refs")
    # Note: no object is put for "unneeded.fa" — if the filter didn't skip it,
    # this would raise FileNotFoundError, proving it was actually skipped.
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [
        {"key": "unneeded.fa", "bucket": "refs", "required_by": ["other/script.py"]},
    ])
    staged = stage_resources(
        str(manifest), str(tmp_path / "res"), {"nick_test/script_2.py"}, client=client
    )
    assert staged == []


@mock_aws
def test_stage_downloads_entry_needed_by_running_scripts(tmp_path):
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="refs")
    client.put_object(Bucket="refs", Key="needed.fa", Body=b"content")
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [
        {"key": "needed.fa", "bucket": "refs", "required_by": ["nick_test/script_2.py"]},
    ])
    dest = tmp_path / "res"
    staged = stage_resources(
        str(manifest), str(dest), {"nick_test/script_2.py"}, client=client
    )
    assert staged == [str(dest / "needed.fa")]


@mock_aws
def test_stage_downloads_entry_with_no_required_by_regardless_of_needed_scripts(tmp_path):
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="refs")
    client.put_object(Bucket="refs", Key="shared.fa", Body=b"content")
    manifest = tmp_path / "resources.yaml"
    _write_manifest(manifest, [{"key": "shared.fa", "bucket": "refs"}])
    dest = tmp_path / "res"
    staged = stage_resources(str(manifest), str(dest), set(), client=client)
    assert staged == [str(dest / "shared.fa")]
