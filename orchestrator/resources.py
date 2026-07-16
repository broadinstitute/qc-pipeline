import os

from botocore.exceptions import ClientError

from orchestrator.manifest import load_yaml
from orchestrator.s3io import download_object


def stage_resources(resource_manifest_path, dest_dir, needed_scripts, client=None):
    manifest = load_yaml(resource_manifest_path) or {}
    staged = []
    for entry in manifest.get("files", []) or []:
        required_by = entry.get("required_by")
        if required_by and not (set(required_by) & needed_scripts):
            continue
        key = entry["key"]
        bucket = entry["bucket"]
        dest = os.path.join(dest_dir, key)
        try:
            download_object(bucket, key, dest, client=client)
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in ("404", "NoSuchKey", "NoSuchBucket"):
                raise FileNotFoundError(
                    f"required reference file missing: s3://{bucket}/{key}"
                ) from e
            raise
        staged.append(dest)
    return staged
