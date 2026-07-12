import os

from orchestrator.manifest import load_yaml
from orchestrator.s3io import download_object


def stage_resources(resource_manifest_path, dest_dir, client=None):
    manifest = load_yaml(resource_manifest_path) or {}
    staged = []
    for entry in manifest.get("files", []) or []:
        key = entry["key"]
        bucket = entry["bucket"]
        dest = os.path.join(dest_dir, key)
        try:
            download_object(bucket, key, dest, client=client)
        except Exception as e:
            raise FileNotFoundError(
                f"required reference file missing: s3://{bucket}/{key}"
            ) from e
        staged.append(dest)
    return staged
